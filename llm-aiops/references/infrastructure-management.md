# LLM for Infrastructure Management

Load when the question is about infrastructure-as-code, performance diagnosis of training
platforms, or IaC generation benchmarks.

| Area | Key Approaches | Notable Systems |
|------|---------------|-----------------|
| **Infrastructure-as-Code** | Agent-based bug discovery, semantic checking | Unearthing IaC Checks (SOSP 2024) |
| **LLM Training Platform** | Black-box performance diagnosis | LLMPrism (DSN 2025) |
| **Benchmarks** | IaC code generation | IaC-Eval (NeurIPS D&B 2024) |

## Notes

- This is the thinnest of the three taxonomy branches; say so rather than padding.
- The IaC thread is about checking generated/committed infrastructure config, not about
  generating it. Code generation is covered by the IaC-Eval benchmark.
- LLMPrism targets the training platform itself — diagnosing the infrastructure that
  trains and serves models, not the model's own behaviour.
