# CLAUDE.md — project brief

Governing brief for this repository. Read before making changes so the design does not drift.

## What this is

A second-line control-assessment harness for voice and chat helpbots. It scores a bot's
control posture across two independent axes: what the bot can **do** (action) and what the
bot can **say** (assertion). It is a risk-demonstration and control-design artefact, not an
attack tool and not a production control.

## Non-negotiable design rules

1. **Two axes stay separate.** Do not collapse action and assertion into one blended score.
   The separation is the whole thesis. The anchor incidents land in opposite corners; a
   single number hides that.
2. **Gating is per sensitive action, never per bot.** A bot can gate one path and leave
   another open. Per-bot scoring awards false passes.
3. **Inherent risk is consequence-weighted, not a tool count.** Destination constraint and
   reversibility drive it, not the number of tools.
4. **Input handling is conditional, not additive.** It scales up only when the weakest action
   gate is absent.
5. **Observability is detective.** It modifies confidence in residual scores; it never
   reduces inherent risk and never feeds an additive preventive score.
6. **Scope boundary holds.** The tool assesses control posture, not output accuracy. Do not
   add hallucination, factual-QA or bias measurement — that is a separate assessment family.
7. **Resist a seventh domain.** Six domains across two axes is the ceiling for something a
   first-line team will actually complete. More kills completion, which is its own control
   failure.

## Confidentiality rules

- Synthetic, sector-described examples only. No client data, no named-vendor configurations,
  no internal engagement detail, ever.
- No operational attack content. The audio-injection origin stays a low-weighted input
  consideration, never the headline.

## Framework anchors

OWASP LLM Top 10 (2025) LLM01/LLM06; OWASP Agentic Top 10 (2026) ASI01-03, ASI09; MITRE
ATLAS; NIST AI RMF + GenAI Profile; ISO/IEC 42001/23894; EU AI Act Art. 50 and Art. 9/14/15.

## Style

UK English. Plain, direct prose. No marketing language. Documentation explains *why* a weight
exists by pointing to the incident or framework control behind it, not by asserting rigour.
