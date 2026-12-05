"""Verify and install a local AmendLens classifier archive without executing its contents."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .database import ROOT

ARCHIVE_SHA256 = "e0aa63eef85b77761c9f0906e18916deb725bdbfe5f37e9d379234ca27fa93d2"
MANIFEST = "SHA256_MANIFEST.json"
MANIFEST_SHA256 = "3b7fc464c5a94253f0e7389823788704a33e96b7a55e3bae2c329459195d2479"
REQUIRED = frozenset({
    "model/config.json", "model/model.safetensors", "model/tokenizer.json", "model/tokenizer_config.json",
    "metadata/model_metadata.json", "metadata/training_config.json", "metadata/threshold_config.json",
    "metadata/legal_domains.json",
})
SAFE_MEMBER = re.compile(r"(?:model|metadata|evaluation)/[A-Za-z0-9_.-]+", re.ASCII)
MAX_ARCHIVE_CONTENT = 2_000_000_000


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate_manifest(manifest):
    if not isinstance(manifest, dict) or not REQUIRED <= manifest.keys():
        raise ValueError("Missing required classifier artifacts")
    for name, digest in manifest.items():
        if (not SAFE_MEMBER.fullmatch(name) or PurePosixPath(name).name in {".", ".."}
                or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)):
            raise ValueError("Invalid model manifest entry")
    if len({name.casefold() for name in manifest}) != len(manifest):
        raise ValueError("Model manifest has case-insensitive path collisions")
    return manifest


def validate_installation(path: Path):
    if sha256(path / MANIFEST) != MANIFEST_SHA256:
        raise ValueError("Installed model manifest is not the approved v0.1.0 manifest")
    manifest = validate_manifest(read_json(path / MANIFEST))
    actual = {p.relative_to(path).as_posix(): p for p in path.rglob("*") if p.is_file()}
    if actual.keys() != manifest.keys() | {MANIFEST}:
        raise ValueError("Installed model files do not match the manifest")
    for name, expected in manifest.items():
        file = actual[name]
        if (file.resolve() != path.resolve() / name or file.is_symlink() or sha256(file) != expected):
            raise ValueError(f"Model artifact hash or path mismatch: {name}")
        if file.suffix == ".json":
            read_json(file)
        if file.suffix == ".png":
            with file.open("rb") as stream:
                if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                    raise ValueError(f"Invalid PNG export: {name}")
    taxonomy = read_json(ROOT / "legal_domains.json")
    exported = read_json(path / "metadata/legal_domains.json")
    labels = {str(x["id"]): x["key"] for x in taxonomy["domains"]}
    if len(labels) != 14 or list(labels) != list(map(str, range(14))):
        raise ValueError("Invalid application taxonomy label ordering")
    if exported["version"] != taxonomy["version"] or {str(x["id"]): x["key"] for x in exported["domains"]} != labels:
        raise ValueError("Model taxonomy does not match the application")
    config = read_json(path / "model/config.json")
    meta = read_json(path / "metadata/model_metadata.json")
    threshold = read_json(path / "metadata/threshold_config.json")
    training = read_json(path / "metadata/training_config.json")
    key_to_id = {key: int(i) for i, key in labels.items()}
    if (any(item["id2label"] != labels or item["label2id"] != key_to_id for item in (config, meta, training))
            or config["model_type"] != "xlm-roberta"
            or config["problem_type"] != "multi_label_classification"
            or config["architectures"] != ["XLMRobertaForSequenceClassification"]
            or meta["architecture"] != config["architectures"][0]
            or meta["taxonomy_version"] != taxonomy["version"]
            or training["taxonomy_version"] != taxonomy["version"]
            or meta["num_labels"] != len(labels)
            or training["num_labels"] != len(labels)
            or meta["supported_languages"] != ["en", "kn"]
            or meta["activation"] != "sigmoid"
            or meta["classification_threshold"] != threshold["optimal_threshold"]
            or threshold["threshold_type"] != "global"
            or not 0 < meta["classification_threshold"] < 1
            or meta["max_sequence_length"] != training["max_length"]
            or not 2 < meta["max_sequence_length"] <= 512):
        raise ValueError("Incompatible classifier configuration")
    return meta


def install_archive(archive: Path, destination: Path) -> dict:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Choose a new model installation directory")
    with archive.open("rb") as original:
        if hashlib.file_digest(original, "sha256").hexdigest() != ARCHIVE_SHA256:
            raise ValueError("Model ZIP SHA-256 does not match the approved archive")
        original.seek(0)
        with ZipFile(original) as bundle:
            files = {}
            content_size = 0
            for entry in bundle.infolist():
                name = entry.filename
                mode = stat.S_IFMT(entry.external_attr >> 16)
                if entry.is_dir() and name in {"model/", "metadata/", "evaluation/"} and mode in {0, stat.S_IFDIR}:
                    continue
                if (name != MANIFEST and not SAFE_MEMBER.fullmatch(name)
                        or mode not in {0, stat.S_IFREG} or entry.flag_bits & 1
                        or name.casefold() in files):
                    raise ValueError(f"Unsafe or duplicate ZIP member: {name}")
                files[name.casefold()] = entry
                content_size += entry.file_size
            if content_size > MAX_ARCHIVE_CONTENT or MANIFEST.casefold() not in files:
                raise ValueError("Unexpected model ZIP size or missing manifest")
            manifest_entry = files[MANIFEST.casefold()]
            if manifest_entry.file_size > 64 * 1024:
                raise ValueError("Oversized model manifest")
            manifest = validate_manifest(json.loads(bundle.read(manifest_entry)))
            if {entry.filename for entry in files.values()} != manifest.keys() | {MANIFEST}:
                raise ValueError("ZIP content does not match the model manifest")
            destination.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".amendlens-model-", dir=destination.parent) as directory:
                staged = Path(directory) / "installed"
                for entry in files.values():
                    target = staged / entry.filename
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with bundle.open(entry) as member, target.open("xb") as output:
                        shutil.copyfileobj(member, output, length=1024 * 1024)
                meta = validate_installation(staged)
                staged.rename(destination)
                return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    meta = install_archive(args.archive, args.destination)
    print(f"Verified and installed model {meta['model_version']} at {args.destination}")


if __name__ == "__main__":
    main()
