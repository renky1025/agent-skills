# LLM for Log Analysis

Load when the question is about parsing logs into templates, detecting anomalies in log
streams, or generating logging statements in source code.

| Area | Key Approaches | Notable Systems |
|------|---------------|-----------------|
| **Log Parsing** | ICL prompting, adaptive caching, entropy + CoT merging | DivLog (ICSE 2024), LILAC (FSE 2024), LogBatcher (ASE 2024), LUNAR (FSE 2025), LibreLog (ICSE 2025) |
| **Log Anomaly Detection** | Prompting, RAG, fine-tuning | LogGPT (Preprint 2023), LogPrompt (ICPC 2024), RAGLog (Preprint 2024), CodeAD (2025) |
| **Logging Statement Generation** | ICL, fine-tuning, static context analysis | UniLog (ICSE 2024), SCLogger (FSE 2024), FastLog (ISSTA 2024) |

## Notes on the log pipeline

- Parsing is the upstream step that anomaly detection depends on; the two are usually
  evaluated and deployed together.
- The known weak point of LLM parsers is unseen log formats. Adaptive caching (the LILAC
  pattern) is the mitigation; do not treat parsing as a solved problem.
- CodeAD is the outlier: instead of consuming logs it uses the LLM to synthesize rule
  code for anomaly detection. Mention it when the user wants explicit, auditable rules
  rather than a black-box detector.
