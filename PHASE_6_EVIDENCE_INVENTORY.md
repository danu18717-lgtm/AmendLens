# Phase 6.1 evidence inventory

The accepted desktop SQLite database was opened read-only. Integrity returned ok and foreign-key checking returned zero rows. Both constitutional archive hashes matched the source registry. The writable checkout's default database lacks the legal tables despite reporting schema version 3. Use a consistent SQLite backup of the accepted desktop database for baseline evaluation.

| Material | Observed | Retrieval treatment |
| --- | ---: | --- |
| English constitutional Article records | 502, including 32 marked omitted | Bind extracted text and structural descendants to the hash-checked edition. Exclude omitted branches. |
| Constitutional footnotes | 704 | Only live reviewed mappings are eligible for amendment evidence. Preserve original note text and distinguish it from Act wording. |
| Verified provision mappings | 63 across 52 notes and 23 amendment numbers | Exclude unreviewed sibling links. |
| Candidate and unresolved notes | 620 and 32 | Exclude. |
| English–Kannada archive | 1 bilingual edition | Archive provenance is verified. Kannada extraction still requires remediation. |
| Legal catalogue editions | 15 official references | Reference-only. |
| Verified statutory/judgment provisions in legal catalogue | 0 | Statutory and judgment evidence unavailable. |

Extracted original text can contain replacement glyphs or incomplete Schedule tables. Preserve those bytes as indexed, flag extraction caveats and link to the official PDF. Do not claim typographic identity with the PDF. Edition metadata identifies the indexed source; it does not establish present-day operation of every provision.

## Semantic feasibility gate

BAAI publishes BGE-M3 under MIT. Its model repository is 4.59 GB including alternative formats. Fetch only pinned required files for a single CPU runtime, if authorized after reviewing model size and local headroom. The existing Python 3.13 environment has NumPy, Torch and Transformers; FAISS is not installed there. PyPI publishes FAISS CPU packages. Local wheel installation and combined memory, latency and Kannada relevance remain to be measured. No alternative dense model has been selected.

- [BAAI BGE-M3 model card](https://huggingface.co/BAAI/bge-m3)
- [BAAI files](https://huggingface.co/BAAI/bge-m3/tree/main)
- [FAISS CPU distributions](https://pypi.org/project/faiss-cpu/)
On the i5-1334U host, Windows reported 16.8 GB of physical memory and 3.04 GB available during verification. Free C: storage was 172.1 GB. The upstream PyTorch weight file is 2.27 GB and the ONNX directory is 2.29 GB. Upstream does not list model.safetensors. The manifest-gated adapter uses a provenance-recorded safetensors export derived from the publisher checkpoint. The optional FAISS 1.16.1 wheel passed a Python 3.13 Windows exact-index test. One publisher revision was selected for acquisition and local benchmarking.
