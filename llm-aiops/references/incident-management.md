# LLM for Incident Management

Load when the question is about triaging, diagnosing, mitigating, or reporting a cloud/IT
incident, or about the survey and benchmark work that frames AIOps agents.

| Area | Key Approaches | Notable Systems |
|------|---------------|-----------------|
| **Surveys & Benchmarks** | Evaluation frameworks for AIOps agents | AIOpsLab (MLSys 2025), ITBench (ICML 2025) |
| **Incident Diagnosis** | LLM agents + diagnostic tools | D-Bot (VLDB 2024), NetAssistant (NSDI 2024), FLASH (Preprint 2024) |
| **Incident Reporting** | Fine-tuning, CoT prompting for summarization | Oasis (FSE 2023), COLA (ICSE-SEIP 2024), MonitorAssistant (FSE 2024) |
| **Root Cause Analysis** | Agents with tool augmentation, CoT, ICL, multi-agent | RCAgent (CIKM 2024), mABC (EMNLP 2024), Flow-of-Action (WWW 2025), OpenRCA (ICLR 2025), COCA (ICSE 2025), RCACopilot (EuroSys 2024) |
| **Incident Mitigation** | Agent-based with troubleshooting guides, RAG | Nissist (ECAI 2024), LLexus (SIGOPS 2024), STRATUS (NeurIPS 2025) |
| **Postmortem Analysis** | Fine-tuning for fault profiling | FaultProfIT (ICSE-SEIP 2024), FAIL (ASE 2024) |
| **AIOps Q&A** | Instruction tuning, RAG, domain-specialized LLMs | OWL (ICLR 2024), iKnow (ASE 2025), OpsEval (Preprint 2023), MSQA (EMNLP 2023) |

## Notes on the incident row set

- RCA is the densest sub-area: the trend is from single-agent, tool-augmented prompting
  (RCAgent, RCACopilot) toward multi-agent collaboration with SOP guidance (mABC,
  Flow-of-Action).
- Mitigation is where RAG dominates, because the agent needs to retrieve runbooks and
  troubleshooting guides rather than reason from first principles (Nissist, LLexus).
- AIOps Q&A splits into instruction-tuned domain models (OWL, iKnow) and general
  benchmarks (OpsEval, MSQA). Prefer the domain-tuned model for ops-specific questions.
