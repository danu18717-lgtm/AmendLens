"""Benchmark the verified model on a local CPU and print bilingual smoke results."""
import argparse
import ctypes
import json
import os
import platform
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter

from .local_classifier import LocalDomainClassifier

CASES = (
    ("wages-en", "en", "My employer still owes me my pay for the shifts I worked last month.", [4]),
    ("wages-kn", "kn", "ಕಳೆದ ತಿಂಗಳು ಕೆಲಸ ಮಾಡಿದ ಪಾಳಿಗಳ ಸಂಬಳವನ್ನು ನನ್ನ ಉದ್ಯೋಗದಾತರು ಇನ್ನೂ ಕೊಟ್ಟಿಲ್ಲ.", [4]),
    ("product-en", "en", "The mixer I bought stopped working after a day and the shop refused to replace it.", [3]),
    ("product-kn", "kn", "ನಾನು ಕೊಂಡ ಮಿಕ್ಸರ್ ಒಂದೇ ದಿನದಲ್ಲಿ ಕೆಟ್ಟಿತು. ಅದನ್ನು ಬದಲಿಸಲು ಅಂಗಡಿಯವರು ಒಪ್ಪಲಿಲ್ಲ.", [3]),
    ("fraud-en", "en", "Someone used a fake link to access my account, and my bank refuses to dispute the unauthorised transfer.", [7, 10]),
    ("fraud-kn", "kn", "ನಕಲಿ ಲಿಂಕ್ ಮೂಲಕ ಯಾರೋ ನನ್ನ ಖಾತೆಗೆ ಪ್ರವೇಶಿಸಿದ್ದಾರೆ. ಅನುಮತಿಯಿಲ್ಲದ ಹಣ ವರ್ಗಾವಣೆಯ ದೂರನ್ನು ಬ್ಯಾಂಕ್ ತೆಗೆದುಕೊಳ್ಳುತ್ತಿಲ್ಲ.", [7, 10]),
    ("vague-en", "en", "They told me to bring it tomorrow.", []),
    ("vague-kn", "kn", "ಅದನ್ನು ನಾಳೆ ತರಲು ಹೇಳಿದರು.", []),
    ("garden-en", "en", "How often should I water a basil plant?", []),
    ("garden-kn", "kn", "ತುಳಸಿ ಗಿಡಕ್ಕೆ ಎಷ್ಟು ಸಲ ನೀರು ಹಾಕಲಿ?", []),
)


def windows_memory_mib():
    if platform.system() != "Windows":
        return None
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong)] + [
            (field, ctypes.c_size_t) for field in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
            )
        ]
    counters = Counters(cb=ctypes.sizeof(Counters))
    if ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(-1), ctypes.byref(counters), counters.cb,
    ):
        return {"working_set_mib": round(counters.WorkingSetSize / 2**20, 1),
                "peak_working_set_mib": round(counters.PeakWorkingSetSize / 2**20, 1)}
    return None


def measure(path: Path, iterations: int) -> dict:
    begun = perf_counter()
    classifier = LocalDomainClassifier(path)
    load_seconds = perf_counter() - begun
    classifier.predict(CASES[0][2], CASES[0][1])
    results = []
    durations = []
    for _ in range(iterations):
        for name, language, text, expected in CASES:
            begun = perf_counter()
            prediction = classifier.predict(text, language)
            durations.append((perf_counter() - begun) * 1000)
            if len(results) < len(CASES):
                labels = sorted(item.label_id for item in prediction.labels)
                results.append({"case": name, "language": language, "expected": expected, "predicted": labels,
                                "matched": labels == expected})
    return {
        "platform": platform.platform(), "logical_cpus": os.cpu_count(), "device": classifier.device,
        "torch": classifier.torch.__version__, "torch_threads": classifier.torch.get_num_threads(),
        "cuda_available": classifier.torch.cuda.is_available(), "threshold": classifier.threshold,
        "model_load_seconds": round(load_seconds, 3), "timed_inferences": len(durations),
        "median_ms": round(median(durations), 2), "p95_ms": round(quantiles(durations, n=20, method="inclusive")[18], 2),
        "memory": windows_memory_mib(), "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--iterations", type=int, default=3)
    args = parser.parse_args()
    if args.iterations < 1:
        parser.error("iterations must be positive")
    print(json.dumps(measure(args.model_dir, args.iterations), indent=2))


if __name__ == "__main__":
    main()
