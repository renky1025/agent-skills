# Common LLM Techniques and Key Benchmarks

Load when the user asks "what technique should I use for X" or needs the evaluation
landscape (which benchmark covers incident automation, logs, or RCA).

## Common LLM Techniques Used

- **Prompting**: ICL (In-Context Learning), CoT (Chain-of-Thought), ToT (Tree-of-Thought)
- **Fine-tuning**: Instruction tuning, domain-specific adaptation (e.g., OWL for IT ops)
- **Agent-based**: Tool-augmented LLMs, multi-agent collaboration, SOP-guided agents
- **RAG**: Retrieval-Augmented Generation for incident resolution recommendations
- **Code Synthesis**: LLM generates rule code for anomaly detection (CodeAD)

## Key Benchmarks

- **ITBench** (ICML 2025) — Diverse real-world IT automation tasks
- **AIOpsLab** (MLSys 2025) — Holistic autonomous cloud agent evaluation
- **OpsEval** — Comprehensive AIOps task benchmark
- **OpenRCA** (ICLR 2025) — RCA benchmark with fault propagation awareness
- **IaC-Eval** (NeurIPS 2024) — Infrastructure-as-Code generation benchmark

## Choosing among them

- Benchmark the **agent loop** end to end -> AIOpsLab or ITBench.
- Benchmark **RCA quality** in isolation -> OpenRCA (it is the one that models fault
  propagation, so it stresses causal reasoning rather than single-fault lookup).
- Benchmark **ops-domain knowledge / QA** -> OpsEval.
- Benchmark **IaC generation** -> IaC-Eval.
