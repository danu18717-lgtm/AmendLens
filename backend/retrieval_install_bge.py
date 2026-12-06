"""Convert the pinned publisher BGE-M3 checkpoint to a local safetensors installation."""
import argparse
from hashlib import sha1
import json
from pathlib import Path
from shutil import copyfile

from backend.app.retrieval_vectors import MODEL, digest

REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
WEIGHT_HASH = "b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38"
TOKENIZER_HASH = "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08"
BLOBS = {
    "config.json": "e6eda1c72da8f9dc30fdd9b69c73d35af3b7a7ad",
    "tokenizer_config.json": "dc69ac559dcba2694012009aaa108c614541789a",
    "special_tokens_map.json": "b1879d702821e753ffe4245048eee415d54a9385",
}


def install(source, output):
    import torch
    from huggingface_hub import save_torch_state_dict

    checkpoint = source / "pytorch_model.bin"
    if digest(checkpoint) != WEIGHT_HASH or digest(source / "tokenizer.json") != TOKENIZER_HASH:
        raise ValueError("BAAI publisher hash mismatch")
    for name, expected in BLOBS.items():
        data = (source / name).read_bytes()
        blob = b"blob " + str(len(data)).encode() + b"\x00" + data
        if sha1(blob, usedforsecurity=False).hexdigest() != expected:
            raise ValueError(f"BAAI publisher Git blob mismatch: {name}")

    state = torch.load(checkpoint, map_location="cpu", weights_only=True, mmap=True)
    if not isinstance(state, dict) or not state or not all(
        isinstance(name, str) and isinstance(tensor, torch.Tensor) for name, tensor in state.items()
    ):
        raise ValueError("BAAI checkpoint is not a tensor-only state dictionary")
    output.mkdir(parents=True, exist_ok=False)
    for name in (*BLOBS, "tokenizer.json"):
        copyfile(source / name, output / name)
    save_torch_state_dict(state, output, max_shard_size="512MB", safe_serialization=True)
    manifest = {
        "model": MODEL,
        "revision": REVISION,
        "publisher_checkpoint_sha256": WEIGHT_HASH,
        "sha256": {file.name: digest(file) for file in sorted(output.iterdir())},
    }
    (output / "amendlens-embedding.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    install(args.source, args.output)


if __name__ == "__main__":
    main()