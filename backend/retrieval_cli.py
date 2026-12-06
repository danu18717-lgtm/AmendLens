"""Local, opt-in retrieval inspection and controlled vector rebuilding."""
import argparse
from collections import Counter
import json
import os
import sys
from pathlib import Path

from backend.app.database import DATA, default_database
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import load_corpus


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=default_database())
    parser.add_argument("--data-root", type=Path, default=DATA)
    parser.add_argument("--embedding", type=Path)
    parser.add_argument("--index", type=Path, default=DATA.parent / "artifacts" / "retrieval")
    parser.add_argument("--classifier", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inventory")
    sub.add_parser("build-index")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("query")
    inspect.add_argument("--language", choices=("en", "kn"), default="en")
    inspect.add_argument("--mode", choices=("bm25", "semantic", "hybrid", "hybrid_guided"), default="hybrid_guided")
    args = parser.parse_args()

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    corpus = load_corpus(args.database, args.data_root)
    semantic = None
    if args.embedding:
        from backend.app.retrieval_vectors import DenseEncoder, DenseIndex, build_index
        encoder = DenseEncoder(args.embedding)
        if args.command == "build-index":
            def progress(completed, total):
                print(f"Encoded {completed}/{total} evidence chunks.", file=sys.stderr, flush=True)
            bytes_written = build_index(corpus, encoder, args.index, progress)
            print(json.dumps({"bytes": bytes_written, "model": encoder.version}))
            return
        semantic = DenseIndex(corpus, encoder, args.index)
    if args.command == "build-index":
        parser.error("--embedding is required to build a vector index")
    if args.command == "inventory":
        print(json.dumps({"fingerprint": corpus.fingerprint, "references": len(corpus.references),
                          "kinds": Counter(item.kind for item in corpus.evidence),
                          "sources": Counter(item.document for item in corpus.evidence),
                          "exclusions": corpus.exclusions}, indent=2))
        return
    classifier = None
    if args.classifier:
        from backend.app.local_classifier import LocalDomainClassifier
        classifier = LocalDomainClassifier(args.classifier)
    payload = Retrieval(corpus, semantic).search(args.query, args.language, 10, classifier,
                                                 mode=args.mode, debug=True)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()