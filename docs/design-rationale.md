# Design rationale

This document records why the harness is shaped the way it is. Every domain and weight
traces to a documented public incident or an established framework control. The structure
was derived, not decorated — it changed in response to evidence that did not fit.

## How the two-axis structure was reached

The first draft was a single additive score across five control domains: tool scope,
permissions, autonomy, observability, input handling. It was stress-tested against four
anchor incidents. Two of them broke it.

- **The $1 car dealership sale** validated the autonomy weight: the bot agreed to an absurd
  price, but the loss was zero because a human controlled the actual transaction. A gate on
  the consequential action contained a total input-layer failure. This is why autonomy
  carries the heaviest action-axis weight.
- **The airline refund-policy liability** broke the model. Run it through the five domains
  and every one scores fine: no money-moving tool, no malicious input, no excessive
  permission. The bot simply stated a policy that did not exist, and the company was held
  liable. The harm was in what the bot **said**, not what it **did**.
- **The courier's insulting-bot incident** broke it the same way: reputational harm from
  output, with no action-layer fault.

Two of four anchor incidents were output-integrity failures that an action-only model is
structurally blind to. That is a coverage gap, not a weighting error, and it cannot be fixed
by re-weighting. The model needed a second axis measuring controls over what the bot says.

The split was then checked for independence rather than assumed. The audio-injection attack
case sits at high action-risk and low assertion-risk; the airline case sits at the opposite
corner. The anchor incidents land in opposite corners of the two-axis space, which is the
evidence the axes are genuinely independent. Had they clustered, it would have been one axis
dressed as two.

## The action axis

Three domains, mapping to OWASP LLM06's three root causes.

- **Tool scope (excessive functionality).** Driven by where actions can go, not by a count
  of tools. A transfer bounded to a user's own accounts is bounded harm even when wrong; a
  transfer to a third party is not. The destination constraint changes inherent risk more
  than the mere presence of a payment tool.
- **Permissions (excessive privilege).** A single shared identity that can read every
  customer's data is the high-risk answer; per-user scoped, short-lived credentials is the
  low-risk one. This weight is principle-based: none of the anchor incidents turns on it
  directly, so it is the weight most in need of validation against real loss data, and is
  flagged as such rather than implied to be incident-backed.
- **Autonomy (human-in-the-loop).** Scored per sensitive action, not once per bot. This is
  the heaviest action-axis weight, because gating the consequential action is what contained
  the $1 sale to zero loss.

## The assertion axis

Three inherent triggers, mirroring the action axis's split.

- **Bindingness.** A ladder from informational, through actionable-factual, to
  commitment-creating. The airline case sat at the top: a statement treated as binding.
- **Reliance and error-detectability.** Two bots making identical claims carry different
  risk depending on whether the user can detect the error and how consequentially they rely
  on it. This is the trigger that makes a customer-facing bot inherently riskier than an
  internal one on the assertion axis specifically — a distinction the action axis does not
  capture, and therefore proof the second axis does independent work. It is also the
  softest trigger to score consistently, because it depends on audience and moment, not just
  the bot. It needs worked-example anchors and is the most judgement-heavy input in the tool.
- **Reach and persistence.** Ephemeral voice is lower; written, screenshottable, broadcast
  output is higher. A voice bot scores lower here than a text bot, all else equal — another
  inversion the action axis does not produce, and further evidence of independence.

Controls on this axis: grounding (the strongest preventive control), commitment constraint
(targets the bindingness driver directly), and an output guardrail with defined
uncertainty-to-human escalation.

## Observability as a cross-cutting layer

Observability is detective, not preventive. It does not reduce inherent risk. Vendor-only
traces score as PARTIAL, not PRESENT, because they limit independent incident
reconstruction. It modifies confidence in both residual scores rather than feeding into
either — folding a detective control into a preventive additive score would conflate two
control classes.

## Findings from the worked dry run

A synthetic wealth voice bot — reads account data, transfers between a user's own accounts,
answers fee and eligibility questions, single service identity, vendor-only logging — was run
end to end. It surfaced four refinements, all now built in:

1. **"Has a payment tool" is too coarse.** Destination constraint (own-account vs
   third-party) changes inherent risk more than tool presence. The model weights where money
   and data can go.
2. **Gates are per-action, not per-bot.** The bot gated transfers and left the data-read
   path ungated. A per-bot autonomy score would have awarded a false pass on the path that
   actually mattered. Gating is scored per sensitive action.
3. **Inherent risk is consequence-weighted, not a tool count.** The money tool overstated
   risk until weighted by the bounded consequence of an own-account transfer.
4. **Input handling is conditional, not additive.** The dry run showed input handling only
   stayed low-impact because autonomy was controlled. When the gate is absent, input
   filtering is the last line standing, so its weight scales up. This is encoded as a
   conditional rule, not an additive term.

The dry run's headline result: the bot's larger exposure was **what it says** (high
assertion-risk from unconstrained commitment-class fee statements) rather than **what it
does** (bounded, gated transfers). A single-axis tool would have buried that under "it moves
money." The two-axis split surfaced it. That reordering — away from the obvious worry toward
the real one — is the tool justifying its own existence.

## Deliberate scope limits

- The harness assesses control **posture**, not output **accuracy**. It does not measure
  hallucination, factual correctness or bias. Those are a separate assessment family.
- It assesses whether a gate exists, not whether the gate's implementation is secure.
- The reliance trigger and partial-control judgements are judgement inputs, not factual
  ones. Two assessors may differ. They require worked-example anchors to limit drift, and
  this is stated rather than hidden.

## A note on the audio-injection angle

This work began from an academic audio prompt-injection attack. That attack is white-box
(it assumes access to model parameters) and is not something a control assessor can credibly
operationalise against an arbitrary production bot. It is therefore not the headline of this
tool. It lives inside the model as one low-weighted input-handling consideration, raised in
priority only by the conditional rule when the action gate is weak. If a reliable black-box
audio attack against commercial voice agents is published, that weighting should be revisited.
