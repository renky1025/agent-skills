# Common Mistakes and Field Outlook

Load when you are about to recommend a design, or when the user asks what has actually
been deployed and where the field is heading.

## Common Mistakes

- Treating log parsing as a solved problem — LLM-based parsers still struggle with unseen
  log formats; use adaptive caching (LILAC pattern)
- Applying generic LLMs to ops without domain tuning — Domain-specific models (OWL) or RAG
  significantly outperform general-purpose prompting for AIOps Q&A
- Single-agent RCA for complex microservice failures — Multi-agent systems (mABC,
  Flow-of-Action) with SOP guidance outperform single-agent approaches
- Ignoring confidence estimation in RCA — Use PACE-LM style confidence calibration before
  acting on LLM-generated RCA results

## Real-World Impact

The field has rapidly evolved from basic prompting (2023) to sophisticated multi-agent
systems with tool augmentation (2024-2025), with production-grade systems like Nissist,
STRATUS, and iKnow deployed in real cloud environments. Key trend: moving from single LLM
calls to autonomous agent loops with verification.
