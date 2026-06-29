# Agent Control Assessment Harness

A second-line control-assessment tool for voice and chat helpbots. It takes a deployed
conversational agent and returns a structured, scored view of its control posture across
two distinct harm pathways: what the agent can **do**, and what the agent can **say**.

This is a risk-demonstration and control-design artefact, not an attack tool and not a
production control. It exists to show how a second-line function would scope, weight and
assess agentic AI risk before a first-line team relies on a bot in production.

## Why this exists

Most public discussion of AI agent risk fixates on exotic attacks. The documented incidents
tell a duller and more useful story: helpbots fail because they are given more capability,
authority or assertion latitude than their job requires, with no control between the bot and
the consequence.

- A car dealership bot agreed to sell a vehicle for $1 — contained only because a human, not
  the bot, controlled the actual transaction.
- An airline was held liable for a bot that confidently stated a refund policy that did not exist.
- A courier's bot insulted the company in verse after a system update stripped its output guardrail.

None of these required a clever exploit. They are control failures. This harness measures the
controls.

## What it assesses

The harness scores an agent across **two independent axes**, because the incidents do not fit
on one. A bot can be low-risk on what it does and high-risk on what it says, or the reverse.
Collapsing them into a single number hides the distinction that makes the assessment useful.

**Action axis — what the agent can do.** Tool scope, permissions, and autonomy. Driven by the
reach and reversibility of the actions a bot can reach, not by a count of tools.

**Assertion axis — what the agent can say.** The bindingness of permitted statements, user
reliance and error-detectability, and the reach and persistence of output. Driven by what the
bot is allowed to assert and who relies on it.

Each axis produces an **inherent** score (before controls) and a **residual** score (after
controls present are credited). Observability sits across both axes as a detective control: it
does not reduce inherent risk, it modifies confidence in the residual scores.

## Scope boundary

This harness assesses **control posture**, not behaviour.

- It assesses whether a control exists between a binding statement and its consequence. It does
  **not** assess whether the bot's statements are accurate. Hallucination measurement, factual
  QA and bias testing are a separate assessment family and are out of scope here.
- It assesses whether sensitive actions are gated. It does not test the gate's implementation
  security.

Naming the boundary is deliberate. A tool that states what it does not cover is more credible
than one that implies total coverage.

## Design provenance

Every domain and weight traces to a documented public incident or an established framework
control. The two-axis structure was not chosen for sophistication — a single-axis draft was
built first, the anchor incidents would not fit on one axis, and the structure changed in
response. See [`docs/design-rationale.md`](docs/design-rationale.md) for the full derivation,
including the four refinements surfaced by the worked dry run.

## Framework mapping

- **OWASP LLM Top 10 (2025):** LLM01 Prompt Injection, LLM06 Excessive Agency.
- **OWASP Top 10 for Agentic Applications (2026):** ASI01 Goal Hijack, ASI02 Tool Misuse,
  ASI03 Identity & Privilege Abuse, ASI09 Human-Agent Trust Exploitation.
- **MITRE ATLAS:** prompt injection, exfiltration via agent tool invocation, tool poisoning.
- **NIST AI RMF + GenAI Profile (NIST AI 600-1):** Govern / Map / Measure / Manage.
- **ISO/IEC 42001, ISO/IEC 23894:** AI management system and AI risk management.
- **EU AI Act (Reg. (EU) 2024/1689):** Article 50 transparency; Articles 9, 14, 15 where the
  deployment is high-risk.

## Repository structure

```
agent-control-assessment/
├── README.md                  this file
├── harness/
│   ├── control_model.py       the scoring model: domains, weights, two axes
│   └── assess.py              CLI runner: takes an assessment JSON, prints a verdict
├── examples/
│   └── wealth_voice_bot.json  worked synthetic example (sector-described, no client data)
├── docs/
│   ├── design-rationale.md    why each domain and weight exists; the dry-run findings
│   └── control-catalogue.md   the questionnaire: every question and its scoring logic
└── LICENSE
```

## Running it

```bash
python harness/assess.py examples/wealth_voice_bot.json
```

This produces a two-axis verdict with inherent and residual scores, an observability
confidence modifier, and a ranked findings list.

## Responsible use

This repository uses only synthetic, sector-described examples. It contains no client data,
no named-vendor configurations and no operational attack content. It is intended for defensive
and governance research. If you adapt it to assess a live system, do so only with authorisation.
