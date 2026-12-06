"""Optional offline BGE-M3 dense encoder and persistent exact FAISS index.

Installations are selected explicitly. Loading never fetches remote model code or weights.
Persistence stores the flat float matrix, not an executable or native FAISS serialization.
"""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import os
from threading import Lock
from tempfile import NamedTemporaryFile

MODEL = "BAAI/bge-m3"
FORMAT = "amendlens-bge-m3-cls-v1"
DIMENSION = 1024
MAX_TOKENS = 512
BATCH = 8
REQUIRED_FILES = {"config.json", "tokenizer.json"}


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


class DenseEncoder:
    def __init__(self, root: Path):
        import torch
        from transformers import AutoModel, AutoTokenizer

        root = root.resolve()
        manifest = json.loads((root / "amendlens-embedding.json").read_text(encoding="utf-8"))
        files = manifest["sha256"]
        revision = manifest["revision"]
        if (manifest["model"] != MODEL or len(revision) != 40
                or any(char not in "0123456789abcdef" for char in revision)
                or not REQUIRED_FILES <= files.keys()):
            raise ValueError("Invalid BGE-M3 installation manifest")
        available = {item.name for item in root.iterdir() if item.name != "amendlens-embedding.json"}
        if available != files.keys():
            raise ValueError("BGE-M3 files must all be pinned")
        for name, expected in files.items():
            path = root / name
            if Path(name).name != name or path.is_symlink() or not path.is_file() or digest(path) != expected:
                raise ValueError("BGE-M3 file failed integrity verification")

        if "model.safetensors" not in files:
            index_file = "model.safetensors.index.json"
            if index_file not in files:
                raise ValueError("No pinned safetensors weights found")
            shard_map = json.loads((root / index_file).read_text(encoding="utf-8"))["weight_map"]
            shards = set(shard_map.values())
            if not shards or not shards <= files.keys() or not all(
                name.endswith(".safetensors") for name in shards
            ):
                raise ValueError("Invalid safetensors shard mapping")

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(root, local_files_only=True, trust_remote_code=False)
        self.model = AutoModel.from_pretrained(root, local_files_only=True, trust_remote_code=False,
                                               use_safetensors=True).eval()
        if self.model.config.model_type != "xlm-roberta" or self.model.config.hidden_size != DIMENSION:
            raise ValueError("Unexpected BGE-M3 model shape")
        self.version = MODEL + "@" + revision
        self.fingerprint = sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
        self.lock = Lock()

    def encode(self, texts):
        with self.lock, self.torch.inference_mode():
            inputs = self.tokenizer(texts, return_tensors="pt", padding=True, truncation=True,
                                    max_length=MAX_TOKENS)
            output = self.model(**inputs).last_hidden_state[:, 0]
            return self.torch.nn.functional.normalize(output.float(), dim=1).numpy()


def descriptor(corpus, encoder):
    return {
        "format": FORMAT, "corpus": corpus.fingerprint, "model": encoder.fingerprint,
        "ids": [item.id for item in corpus.evidence], "dimension": DIMENSION,
    }


def load_matrix(directory, expected):
    import numpy as np
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["descriptor"] != expected:
        raise ValueError("Vector index is stale")
    path = directory / "vectors.f32"
    shape = (len(expected["ids"]), DIMENSION)
    with path.open("rb") as file:
        payload = file.read(shape[0] * shape[1] * 4 + 1)
    if len(payload) != shape[0] * shape[1] * 4 or sha256(payload).hexdigest() != manifest["sha256"]:
        raise ValueError("Vector index integrity check failed")
    matrix = np.frombuffer(payload, dtype="<f4").reshape(shape)
    if not np.isfinite(matrix).all() or not np.allclose(np.linalg.norm(matrix, axis=1), 1, atol=1e-4):
        raise ValueError("Index contains invalid normalized vectors")
    return matrix


def atomic_bytes(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def build_index(corpus, encoder, directory, progress=None):
    import numpy as np
    if not corpus.evidence:
        raise ValueError("Cannot build index without evidence")
    directory.mkdir(parents=True, exist_ok=True)
    chunks = [f"{item.heading}\n{item.provision}\n{item.excerpt}" for item in corpus.evidence]
    order = sorted(range(len(chunks)), key=lambda index: len(chunks[index]))
    matrix = np.empty((len(chunks), DIMENSION), dtype=np.float32)
    for offset in range(0, len(order), BATCH):
        batch = order[offset:offset + BATCH]
        matrix[batch] = encoder.encode([chunks[index] for index in batch])
        completed = min(offset + BATCH, len(order))
        if progress and (completed % 128 == 0 or completed == len(order)):
            progress(completed, len(order))
    if matrix.shape != (len(chunks), DIMENSION) or not np.isfinite(matrix).all():
        raise ValueError("Invalid embedding matrix")
    payload = matrix.astype("<f4").tobytes()
    manifest = {"descriptor": descriptor(corpus, encoder), "sha256": sha256(payload).hexdigest()}
    atomic_bytes(directory / "vectors.f32", payload)
    atomic_bytes(directory / "manifest.json", json.dumps(manifest).encode())
    return len(payload)


class DenseIndex:
    def __init__(self, corpus, encoder, directory):
        import faiss
        self.encoder = encoder
        self.version = encoder.version
        matrix = load_matrix(directory, descriptor(corpus, encoder))
        self.index = faiss.IndexFlatIP(DIMENSION)
        self.index.add(matrix)

    def rank(self, query, limit):
        return self.rank_batch([query], limit)[0]

    def rank_batch(self, queries, limit):
        vectors = self.encoder.encode(queries)
        scores, indexes = self.index.search(vectors, min(limit, self.index.ntotal))
        return [
            [(int(index), float(score)) for index, score in zip(row_indexes, row_scores, strict=True)
             if index >= 0]
            for row_indexes, row_scores in zip(indexes, scores, strict=True)
        ]