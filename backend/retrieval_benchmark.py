"""Local single-process resource probe for ready retrieval artifacts."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from backend.app.database import DATA, default_database
from backend.app.local_classifier import LocalDomainClassifier
from backend.app.retrieval import Retrieval
from backend.app.retrieval_corpus import load_corpus
from backend.app.retrieval_vectors import DenseEncoder, DenseIndex


def memory():
    if sys.platform != "win32":
        return None
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [
            ("size", wintypes.DWORD), ("faults", wintypes.DWORD),
            *[(name, ctypes.c_size_t) for name in
              ("peak_working_set", "working_set", "peak_paged_pool", "paged_pool",
               "peak_nonpaged_pool", "nonpaged_pool", "pagefile", "peak_pagefile", "private")],
        ]
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    read = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
    read.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    result = Counters(size=ctypes.sizeof(Counters))
    if not read(kernel.GetCurrentProcess(), ctypes.byref(result), result.size):
        return None
    return {tag: getattr(result, tag) for tag in ("working_set", "peak_working_set", "private")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=default_database())
    parser.add_argument("--data-root", type=Path, default=DATA)
    parser.add_argument("--classifier", type=Path)
    parser.add_argument("--embedding", type=Path)
    parser.add_argument("--index", type=Path, default=DATA.parent / "artifacts/retrieval")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
    report = {}

    def timed(name, create):
        start = perf_counter()
        value = create()
        report[name] = {"seconds": perf_counter() - start, "memory_bytes": memory()}
        return value

    corpus = timed("corpus", lambda: load_corpus(args.database, args.data_root))
    classifier = timed("classifier_init", lambda: LocalDomainClassifier(args.classifier)) if args.classifier else None
    encoder = timed("encoder_init", lambda: DenseEncoder(args.embedding)) if args.embedding else None
    semantic = timed("index_load", lambda: DenseIndex(corpus, encoder, args.index)) if encoder else None
    service = timed("bm25_index", lambda: Retrieval(corpus, semantic))
    report["index_bytes"] = sum(file.stat().st_size for file in args.index.glob("*") if file.is_file()) if encoder else None
    for case in (("en", "Which amendment introduced Article 21A?"), ("kn", "ಶಿಕ್ಷಣದ ಹಕ್ಕು")):
        language, query = case
        report[language] = [service.search(query, language, 3, classifier, mode="hybrid_guided")["latency_ms"]
                            for _ in range(5)]
    report["post_query_memory_bytes"] = memory()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()