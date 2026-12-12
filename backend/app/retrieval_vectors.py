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
    expected = descriptor(corpus, encoder)
    digests = {item.id: sha256(chunk.encode()).hexdigest() for item, chunk in zip(corpus.evidence, chunks, strict=True)}
    matrix = np.empty((len(chunks), DIMENSION), dtype=np.float32)
    reused = set()
    if (directory / "manifest.json").is_file():
        from .retrieval_corpus import evidence_fingerprint
        previous = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        old = previous["descriptor"]
        if all(old[key] == expected[key] for key in ("format", "model", "dimension")):
            old_matrix = load_matrix(directory, old)
            positions = {key: i for i, key in enumerate(old["ids"])}
            items = {item.id: item for item in corpus.evidence}
            old_digests = previous.get("chunk_sha256", {})
            if not old_digests and all(key in items for key in old["ids"]):
                same_rows = tuple(items[key] for key in old["ids"])
                if evidence_fingerprint(same_rows) == old["corpus"] or old == expected:
                    old_digests = {key: digests[key] for key in positions}
            if old == expected and not old_digests:
                old_digests = digests
            if not old_digests:
                raise ValueError("Legacy vector rows cannot be verified for incremental reuse")
            for index, key in enumerate(expected["ids"]):
                if key in positions and old_digests.get(key) == digests[key]:
                    matrix[index] = old_matrix[positions[key]]
                    reused.add(index)
    order = sorted((index for index in range(len(chunks)) if index not in reused), key=lambda index: len(chunks[index]))
    for offset in range(0, len(order), BATCH):
        batch = order[offset:offset + BATCH]
        matrix[batch] = encoder.encode([chunks[index] for index in batch])
        completed = len(reused) + min(offset + BATCH, len(order))
        if progress and (completed % 128 == 0 or completed == len(chunks)):
            progress(completed, len(chunks))
    if matrix.shape != (len(chunks), DIMENSION) or not np.isfinite(matrix).all():
        raise ValueError("Invalid embedding matrix")
    payload = matrix.astype("<f4").tobytes()
    manifest = {"descriptor": expected, "sha256": sha256(payload).hexdigest(), "chunk_sha256": digests}
    atomic_bytes(directory / "vectors.f32", payload)
    atomic_bytes(directory / "manifest.json", json.dumps(manifest).encode())
    return len(payload)


class DenseIndex:
    def __init__(self, corpus, encoder, directory, *, constitution_only=False):
        import faiss
        self.encoder = encoder
        self.version = encoder.version
        try:
            matrix = load_matrix(directory, descriptor(corpus, encoder))
            self.positions = range(len(corpus.evidence))
            if constitution_only:
                selected = [i for i, item in enumerate(corpus.evidence) if item.verification != "verified_provision"]
                matrix = matrix[selected]
                self.positions = range(len(selected))
        except ValueError:
            base = corpus.constitutional_snapshot()
            if base is corpus:
                raise
            # Keep the previously verified FAISS vectors when only reviewed
            # statutory rows were added. New rows are available to BM25.
            matrix = load_matrix(directory, descriptor(base, encoder))
            positions = {item.id: index for index, item in enumerate(corpus.evidence)}
            self.positions = (range(len(base.evidence)) if constitution_only else
                              tuple(positions[item.id] for item in base.evidence))
        self.index = faiss.IndexFlatIP(DIMENSION)
        self.index.add(matrix)

    def rank(self, query, limit):
        return self.rank_batch([query], limit)[0]

    def rank_batch(self, queries, limit):
        vectors = self.encoder.encode(queries)
        scores, indexes = self.index.search(vectors, min(limit, self.index.ntotal))
        return [
            [(self.positions[int(index)], float(score)) for index, score in zip(row_indexes, row_scores, strict=True)
             if index >= 0]
            for row_indexes, row_scores in zip(indexes, scores, strict=True)
        ]


class RemoteDenseEncoder:
    """Serverless BGE-M3 query encoder backed by Cloudflare Workers AI (@cf/baai/bge-m3)."""

    def __init__(self, account_id: str, api_token: str, model_fingerprint: str, *, timeout: float = 8.0):
        account = account_id.strip()
        token = api_token.strip()
        if not account or not token:
            raise ValueError("Cloudflare account ID and API token are required")
        self.url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/baai/bge-m3"
        self.headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        self.timeout = timeout
        self.version = f"{MODEL}@cloudflare-workers-ai"
        self.fingerprint = model_fingerprint
        self.lock = Lock()

    def encode(self, texts):
        import httpx
        import numpy as np
        from .pii_redaction import redact_pii

        if not texts:
            return np.empty((0, DIMENSION), dtype=np.float32)
        sanitized = [redact_pii(text) or text for text in texts]
        with self.lock:
            try:
                response = httpx.post(
                    self.url,
                    headers=self.headers,
                    json={"text": sanitized, "pooling": "cls"},
                    timeout=self.timeout,
                )
                response.raise_for_status()
                payload = response.json()
            except (httpx.HTTPError, ValueError) as error:
                raise RuntimeError("Remote dense encoding failed") from error
        data = (payload.get("result") or {}).get("data") if isinstance(payload, dict) else None
        if not payload.get("success", False) or not isinstance(data, list) or len(data) != len(texts):
            raise RuntimeError("Invalid remote dense embedding payload")
        vectors = np.asarray(data, dtype=np.float32)
        if vectors.shape != (len(texts), DIMENSION) or not np.isfinite(vectors).all():
            raise RuntimeError("Unexpected remote embedding vector shape")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms = np.where(norms > 0, norms, 1.0)
        return (vectors / norms).astype(np.float32)


class NumpyDenseIndex:
    """Pure-NumPy exact cosine-similarity index over the verified flat float32 matrix."""

    def __init__(self, corpus, encoder, directory, *, constitution_only=False):
        import numpy as np

        self.encoder = encoder
        self.version = encoder.version
        try:
            matrix = load_matrix(directory, descriptor(corpus, encoder))
            self.positions = range(len(corpus.evidence))
            if constitution_only:
                selected = [i for i, item in enumerate(corpus.evidence) if item.verification != "verified_provision"]
                matrix = matrix[selected]
                self.positions = range(len(selected))
        except ValueError:
            base = corpus.constitutional_snapshot()
            if base is corpus:
                raise
            matrix = load_matrix(directory, descriptor(base, encoder))
            positions = {item.id: index for index, item in enumerate(corpus.evidence)}
            self.positions = (range(len(base.evidence)) if constitution_only else
                              tuple(positions[item.id] for item in base.evidence))
        self.matrix = np.ascontiguousarray(matrix, dtype=np.float32)

    def rank(self, query, limit):
        return self.rank_batch([query], limit)[0]

    def rank_batch(self, queries, limit):
        import numpy as np

        vectors = self.encoder.encode(queries)
        if self.matrix.shape[0] == 0:
            return [[] for _ in queries]
        k = min(limit, self.matrix.shape[0])
        all_scores = vectors @ self.matrix.T
        results = []
        for row_scores in all_scores:
            top_unsorted = np.argpartition(row_scores, -k)[-k:]
            top_sorted = top_unsorted[np.argsort(-row_scores[top_unsorted], kind="stable")]
            results.append([(self.positions[int(idx)], float(row_scores[idx])) for idx in top_sorted])
        return results
