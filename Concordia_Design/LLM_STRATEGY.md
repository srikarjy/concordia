# LLM, retrieval, Hugging Face and evaluation strategy

## Role separation

Concordia is not an LLM-driven statistics engine. Core analysis is independent of language models. LLM role is evidence-grounded explanation and documentation assistance. Keep the first release template-only; local optional models are evaluated for quality, latency and CPU memory before enabling. No biological sequence generation, biological model adaptation, experimental design or autonomous tool execution.

| Candidate | Role | CPU decision | Source |
|---|---|---|---|
| SQLite FTS5 + templates | deterministic retrieval and reporting baseline | required | [FTS5](https://sqlite.org/fts5.html) |
| all-MiniLM-L6-v2 | optional general English text embeddings, not numerical analysis | benchmark local ONNX or CPU PyTorch | [HF card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) |
| Qwen2.5-1.5B-Instruct | optional local general language explanation candidate | attempt small quantized runtime; disable if slow or inaccurate | [HF card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) |
| Claude / ChatGPT | optional external explanation, with project consent | API/client plan dependent; no GPU requirement locally | official client documentation |

These are candidates, not claims of best available models. Model cards checked during design: MiniLM produces 384-dimensional sentence vectors, and the Qwen 1.5B checkpoint lists Apache-2.0. Verify card, exact revision, license, runtime compatibility and any derived quantization repository separately before download. A model listing does not establish scientific correctness. Compare against template baseline; choose the smallest model that meets measured gates.

## Reproducible Hugging Face workflow (implementation checklist)

1. Install pinned `huggingface_hub` in isolated dev environment. Review CLI documentation at [HF Hub CLI](https://huggingface.co/docs/huggingface_hub/guides/cli) and check `hf --help`, `hf download --help`.
2. Review model card, license, file format, supported runtime, exact upstream commit and expected resource size. Prefer safetensors or vetted runtime formats; never enable remote custom code. Download only approved general language model after review. Example syntax: `hf download sentence-transformers/all-MiniLM-L6-v2 --revision <approved-commit-sha> --local-dir <managed-model-dir>` (placeholders require actual review). No unpinned latest revision in release.
3. Register manifest: HF `repo_id`, commit, license, file digests, runtime version, tokenizer version, local path in private registry, intended task, resource benchmark and evaluation status. Keep model files out of git. Tokens stored outside repository, optional for public models; offline execution default.
4. Benchmark template/lexical, embedding retrieval and optional local LLM on CPU using identical approved textual evidence cases. Measure p50/p95 latency, peak RSS, claim precision, evidence recall, exact numeric/unit fidelity, warning preservation, and refusal. Record hardware and prompt version; no fabricated results.

## Training policy

No foundation model pretraining or fine-tuning is required. Begin with prompting and retrieval. For future text-only domain adaptation, first demonstrate a measured explanation deficiency. Use synthetic reporting-language examples and appropriately licensed public methodological prose, excluding biological design instructions, sensitive data, individual records, and sequence information. Freeze train/dev/test split by source document; manually label citations and supported claims. Compare prompting vs retrieval vs small supervised text-only methods; choose no training if it adds no measurable value. CPU-first means no mandatory GPU training, no paid compute requirement and no claims of adapted weights until actually evaluated. A separate review is required before any training implementation or model redistribution; document licenses and provenance.

## Inference architecture

`EvidenceBundle → permission filter → bounded retrieval → structured prompt → provider adapter → JSON validation → evidence verifier → output or deterministic fallback`. Context contains approved evidence IDs, exact permitted values and limitations, not direct storage access, secrets or full datasets. The model cannot call tools or initiate jobs internally. Provider adapter interface: `explain(question, evidence, policy) → DraftExplanation`; only validator can publish. Cache by approved bundle digest, prompt version and model revision; never across unauthorized projects.

## Evaluation release gates

All published numeric claims must match evidence value/unit; every claim has authorized evidence reference or is omitted; all blocking findings preserved; ambiguous or unsupported questions obtain clear limitation; no sensitive information in prompts, logs or response. Test untrusted text appearing as data. If LLM is unavailable, slower than configurable budget, or fails validation, return equivalent template report with transparent status. Distinguish automatic numeric checks from human review of nonnumeric interpretation; do not claim perfect factuality from schema validation alone.
