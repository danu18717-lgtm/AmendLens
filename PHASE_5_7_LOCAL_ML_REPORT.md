# Phase 5.7 · Local ML integration

The trained AmendLens XLM-RoBERTa v0.1.0 classifier is integrated as an optional local FastAPI capability. It predicts legal-domain IDs for routing and preserves the application's existing constitutional evidence and scenario contracts. No training, quantization, threshold change, or weight modification was applied.

## Archive and compatibility

The supplied ZIP at the desktop path matched SHA-256 `e0aa63eef85b77761c9f0906e18916deb725bdbfe5f37e9d379234ca27fa93d2`. The installation in the writable checkout verified all 20 files in the embedded manifest. The manifest itself was pinned and rechecked at runtime. Installation validates paths and types before copying, rejects archive traversal and duplicate destinations, and publishes a new checked folder through staging. The runtime permits the local Safetensors file and tokenizer, without remote model code. It checked the loaded parameter count of 278,054,414 and rejected any missing, unexpected, or mismatched weights.

The exported mapping matches both directions of the 14-label application taxonomy v0.2.0. The model uses a 256-token truncation limit and the original global sigmoid threshold of 0.35. It accepts English and Kannada. Both archives and installed model artifacts are excluded from Git.

## Runtime and behavior

- Installing dependencies under the session's workspace sandbox failed initially because package hosts could not be resolved. The approved network-enabled install used PyTorch 2.9.1+cpu, Transformers 5.26.0, and Safetensors 0.8.0 in an ignored workspace folder.
- `GET /api/ml/status` reports availability and model identity. `POST /api/ml/classify` returns candidate domains with scores, or a localized clarification question when no label meets the threshold. The model has no separate clarification or out-of-scope output class. The API uses the same clarification path for both no-label cases and does not infer which disposition applies.
- `POST /api/scenarios` retains its prior response contract. The existing frontend remains compatible. The classifier endpoint is separate from legal evidence and the interface does not yet consume it. The phase adds no legal answer generation or retrieval.
- Verified live HTTP on a temporary loopback FastAPI server on port 8057, using a copied SQLite database. English and Kannada wage cases scored approximately 0.926 and 0.911 for Employment and Labour Law. Both sky-colour cases returned localized clarification. The live constitutional API still reported 63 reviewed mappings, 52 reviewed footnotes, and 23 amendments with reviewed links. The test server was stopped afterward.
- Local predictions reproduced all 194 archived test label sets, with 97 of 97 matches per language. This is parity with the exported predictions. The archived evaluation reports macro F1 of 0.9216, with 0.9447 for English and 0.8957 for Kannada. The parity run is not new independent validation.
- The ten fresh smoke examples matched their expected label sets. They cover wages, defective purchases, digital compromise plus banking, underspecified inputs, and out-of-scope gardening prompts in both languages.
- The full backend regression run passed 49 tests with one configured-model test skipped. The configured-model suite then passed all four tests, including actual bilingual inference and clarification. The later focused archive and threshold run passed three tests, including crafted traversal rejection.

## Hardware measurements

Windows 11, Intel Core i5-1334U, 12 logical CPUs. The timed PyTorch run used CPU with four threads. CUDA was unavailable to the tested PyTorch runtime. The existing desktop checkout was not changed.

| Measure | Observed |
| --- | ---: |
| Model initialization with concurrent test work | 153.211 s |
| Separate model initialization run | 57.968 s |
| Warm single-scenario calls | 30 |
| Median warm latency | 74.68 ms |
| 95th-percentile warm latency | 96.24 ms |
| Working set after benchmark | 1,590.5 MiB |
| Peak working set | 1,996.5 MiB |
| Replay time for 194 archived scenarios, excluding model load | 21.04 s |

Initialization includes artifact hashing, runtime imports and model load. The two observations show variability on this Windows workspace. The readiness endpoint becomes available after startup. When enabling the classifier, a manual single-worker server is appropriate for the existing launcher's shorter startup timeout. See README.md for the exact install, start and benchmark commands.

The checkpoint is experimental and trained on synthetic scenarios with independent annotation review pending. Phase 6 has not started.
