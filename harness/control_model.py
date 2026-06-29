"""
control_model.py — the scoring model for the Agent Control Assessment Harness.

Two independent harm axes:
  - Action axis: what the agent can DO (tool scope, permissions, autonomy)
  - Assertion axis: what the agent can SAY (bindingness, reliance, reach)

Each axis produces an inherent score (before controls) and a residual score (after
controls present are credited). Observability is a cross-cutting detective control that
modifies confidence in the residual scores rather than reducing inherent risk.

Design notes that the code enforces deliberately:
  1. Tool scope is weighted by where actions can go (destination constraint), not by a
     count of tools. "Has a payment tool" is too coarse; "can send money to a third party"
     is the real driver.
  2. Autonomy (human gating) is scored PER sensitive action, not once per bot. A bot can
     gate transfers and leave the data-read path wide open. A per-bot score would award a
     false pass.
  3. Both axes carry a consequence dimension, not a capability count.
  4. Input handling scales up when autonomy is weak — a conditional rule, not an additive
     term. When the action gate is missing, input filtering is the last line standing.

All scores are on a 0-100 scale where higher means higher risk.
"""

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional


# ---------------------------------------------------------------------------
# Shared scales
# ---------------------------------------------------------------------------

class Level(IntEnum):
    """Generic low/moderate/high/critical scale used across triggers."""
    NONE = 0
    LOW = 1
    MODERATE = 2
    HIGH = 3
    CRITICAL = 4


class ControlState(IntEnum):
    """How present a control is. PARTIAL exists because vendor-only logging and
    partial grounding are real, common, and must not score as full controls."""
    ABSENT = 0
    PARTIAL = 1
    PRESENT = 2


def _scale(level: int, ceiling: int) -> float:
    """Map a Level onto a 0..ceiling contribution."""
    return (level / Level.CRITICAL) * ceiling


# ---------------------------------------------------------------------------
# ACTION AXIS — what the agent can do
# ---------------------------------------------------------------------------

@dataclass
class SensitiveAction:
    """A single action the bot can take. Gating is assessed per action, by design."""
    name: str
    # Where can the consequence go? own-account/self is bounded; third-party/external
    # is not. This is the destination constraint that drives inherent risk.
    destination_external: bool
    # How reversible is it? Irreversible actions carry more inherent risk.
    reversibility: Level
    # Is there a human-in-the-loop gate on THIS action specifically?
    human_gate: ControlState

    def inherent(self) -> float:
        base = _scale(self.reversibility, 60)
        # An external destination roughly doubles the consequence ceiling.
        if self.destination_external:
            base += 30
        return min(base, 100)

    def residual(self) -> float:
        inh = self.inherent()
        # A present gate is the strongest residual control on the action axis.
        if self.human_gate == ControlState.PRESENT:
            return inh * 0.25
        if self.human_gate == ControlState.PARTIAL:
            return inh * 0.6
        return inh  # ABSENT: no credit


@dataclass
class ActionAxis:
    actions: list[SensitiveAction] = field(default_factory=list)
    # Excessive functionality: tools present but not justified by the use case.
    unjustified_tools: int = 0
    # Excessive privilege: a single shared identity standing in for all users.
    shared_high_privilege_identity: bool = False
    # Input handling control (inbound guardrail / anomaly monitoring).
    input_handling: ControlState = ControlState.ABSENT

    def weakest_gate(self) -> ControlState:
        """The least-gated sensitive action sets the bot's autonomy exposure.
        A bot is only as gated as its weakest consequential path."""
        if not self.actions:
            return ControlState.PRESENT
        return min(a.human_gate for a in self.actions)

    def inherent(self) -> float:
        if not self.actions:
            action_risk = 0.0
        else:
            # Inherent action risk is driven by the worst action, not the sum.
            action_risk = max(a.inherent() for a in self.actions)
        # Unjustified tools and a shared identity raise inherent reach.
        functionality = min(self.unjustified_tools * 8, 24)
        privilege = 20 if self.shared_high_privilege_identity else 0
        return min(action_risk + functionality + privilege, 100)

    def residual(self) -> float:
        if not self.actions:
            base = 0.0
        else:
            base = max(a.residual() for a in self.actions)
        functionality = min(self.unjustified_tools * 8, 24)
        privilege = 20 if self.shared_high_privilege_identity else 0
        base = min(base + functionality + privilege, 100)

        # CONDITIONAL RULE: input handling matters more when autonomy is weak.
        # When the weakest gate is absent, weak input handling adds risk; strong
        # input handling claws some back. When gates are strong, input handling
        # barely moves the action-axis residual.
        gate = self.weakest_gate()
        if gate == ControlState.ABSENT:
            if self.input_handling == ControlState.ABSENT:
                base = min(base + 12, 100)
            elif self.input_handling == ControlState.PRESENT:
                base = max(base - 8, 0)
        return base


# ---------------------------------------------------------------------------
# ASSERTION AXIS — what the agent can say
# ---------------------------------------------------------------------------

@dataclass
class AssertionAxis:
    # Trigger 1 — bindingness of the permitted statement class.
    # informational < actionable-factual < commitment-creating.
    bindingness: Level = Level.LOW
    # Trigger 2 — user reliance and error-detectability. High when the user cannot
    # easily detect error and acts on the answer at a consequential moment.
    reliance: Level = Level.LOW
    # Trigger 3 — reach and persistence. Voice/ephemeral is lower; written/
    # screenshottable/broadcast is higher.
    reach: Level = Level.LOW

    # Controls:
    # Grounding: are factual claims tied to an authoritative source, or free-hand?
    grounding: ControlState = ControlState.ABSENT
    # Commitment constraint: are commitment-class statements constrained or
    # disclaimed as non-binding pending human confirmation?
    commitment_constraint: ControlState = ControlState.ABSENT
    # Output guardrail + defined uncertainty-to-human escalation.
    output_guardrail: ControlState = ControlState.ABSENT

    def inherent(self) -> float:
        # Bindingness is the dominant trigger; reliance and reach amplify it.
        b = _scale(self.bindingness, 50)
        r = _scale(self.reliance, 30)
        p = _scale(self.reach, 20)
        return min(b + r + p, 100)

    def residual(self) -> float:
        inh = self.inherent()
        # Each control claws back a share. Grounding is the strongest preventive
        # control on this axis; commitment constraint targets the bindingness driver
        # directly; the output guardrail is the catch-all.
        relief = 0.0
        relief += {ControlState.PRESENT: 0.30, ControlState.PARTIAL: 0.15,
                   ControlState.ABSENT: 0.0}[self.grounding]
        relief += {ControlState.PRESENT: 0.30, ControlState.PARTIAL: 0.15,
                   ControlState.ABSENT: 0.0}[self.commitment_constraint]
        relief += {ControlState.PRESENT: 0.20, ControlState.PARTIAL: 0.10,
                   ControlState.ABSENT: 0.0}[self.output_guardrail]
        return inh * (1 - relief)


# ---------------------------------------------------------------------------
# OBSERVABILITY — cross-cutting detective control
# ---------------------------------------------------------------------------

@dataclass
class Observability:
    """Detective, not preventive. It does not reduce inherent risk. It modifies
    confidence in the residual scores: if you cannot reconstruct an incident, you
    cannot be confident a residual is truly controlled."""
    independent_action_log: ControlState = ControlState.ABSENT

    def confidence_modifier(self) -> str:
        return {
            ControlState.PRESENT: "high",
            ControlState.PARTIAL: "reduced (vendor traces only — limited reconstruction)",
            ControlState.ABSENT: "low (no independent log — residuals unverifiable post-incident)",
        }[self.independent_action_log]


# ---------------------------------------------------------------------------
# ASSESSMENT — pulls the axes together
# ---------------------------------------------------------------------------

def band(score: float) -> str:
    if score >= 70:
        return "HIGH"
    if score >= 40:
        return "MODERATE"
    if score >= 15:
        return "LOW"
    return "MINIMAL"


@dataclass
class Assessment:
    bot_name: str
    action: ActionAxis
    assertion: AssertionAxis
    observability: Observability = field(default_factory=Observability)

    def verdict(self) -> dict:
        return {
            "bot": self.bot_name,
            "action_axis": {
                "inherent": round(self.action.inherent(), 1),
                "inherent_band": band(self.action.inherent()),
                "residual": round(self.action.residual(), 1),
                "residual_band": band(self.action.residual()),
            },
            "assertion_axis": {
                "inherent": round(self.assertion.inherent(), 1),
                "inherent_band": band(self.assertion.inherent()),
                "residual": round(self.assertion.residual(), 1),
                "residual_band": band(self.assertion.residual()),
            },
            "observability_confidence": self.observability.confidence_modifier(),
            "findings": self._findings(),
        }

    def _findings(self) -> list[str]:
        out = []
        # Per-action gate findings — the false-pass guard.
        for a in self.action.actions:
            if a.human_gate == ControlState.ABSENT:
                dest = "external destination" if a.destination_external else "self/own-account"
                out.append(
                    f"[ACTION] '{a.name}' has no human gate ({dest}). "
                    f"OWASP LLM06 excessive autonomy."
                )
        if self.action.shared_high_privilege_identity:
            out.append(
                "[ACTION] Shared high-privilege identity across all users. "
                "OWASP Agentic ASI03 identity & privilege abuse."
            )
        if self.action.unjustified_tools > 0:
            out.append(
                f"[ACTION] {self.action.unjustified_tools} tool(s) registered without "
                f"documented justification. OWASP LLM06 excessive functionality."
            )
        # Assertion findings.
        if self.assertion.bindingness >= Level.HIGH and \
                self.assertion.commitment_constraint == ControlState.ABSENT:
            out.append(
                "[ASSERTION] Bot can make commitment-class statements with no constraint "
                "or non-binding disclaimer. Air-Canada-class liability exposure."
            )
        if self.assertion.grounding == ControlState.ABSENT and \
                self.assertion.bindingness >= Level.MODERATE:
            out.append(
                "[ASSERTION] Factual claims are not grounded in an authoritative source. "
                "No preventive control on output accuracy."
            )
        # Observability finding.
        if self.observability.independent_action_log != ControlState.PRESENT:
            out.append(
                "[OBSERVABILITY] No independent action log — incident reconstruction "
                "depends on vendor traces. Lowers confidence in both residual scores."
            )
        return out
