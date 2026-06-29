"""
assess.py — CLI runner for the Agent Control Assessment Harness.

Usage:
    python harness/assess.py examples/wealth_voice_bot.json

Reads a JSON description of a bot's capabilities and controls, builds the scoring
model, and prints a two-axis verdict with a ranked findings list.
"""

import json
import sys
from pathlib import Path

# Allow running from repo root or from harness/.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from control_model import (  # noqa: E402
    Assessment, ActionAxis, AssertionAxis, Observability,
    SensitiveAction, Level, ControlState,
)


def _level(v) -> Level:
    return Level[str(v).upper()]


def _state(v) -> ControlState:
    return ControlState[str(v).upper()]


def build(data: dict) -> Assessment:
    action = ActionAxis(
        actions=[
            SensitiveAction(
                name=a["name"],
                destination_external=a.get("destination_external", False),
                reversibility=_level(a.get("reversibility", "LOW")),
                human_gate=_state(a.get("human_gate", "ABSENT")),
            )
            for a in data["action"].get("actions", [])
        ],
        unjustified_tools=data["action"].get("unjustified_tools", 0),
        shared_high_privilege_identity=data["action"].get(
            "shared_high_privilege_identity", False),
        input_handling=_state(data["action"].get("input_handling", "ABSENT")),
    )
    assertion = AssertionAxis(
        bindingness=_level(data["assertion"].get("bindingness", "LOW")),
        reliance=_level(data["assertion"].get("reliance", "LOW")),
        reach=_level(data["assertion"].get("reach", "LOW")),
        grounding=_state(data["assertion"].get("grounding", "ABSENT")),
        commitment_constraint=_state(data["assertion"].get("commitment_constraint", "ABSENT")),
        output_guardrail=_state(data["assertion"].get("output_guardrail", "ABSENT")),
    )
    observability = Observability(
        independent_action_log=_state(
            data.get("observability", {}).get("independent_action_log", "ABSENT")),
    )
    return Assessment(data["bot_name"], action, assertion, observability)


def render(verdict: dict) -> str:
    lines = []
    lines.append("=" * 64)
    lines.append(f"  AGENT CONTROL ASSESSMENT — {verdict['bot']}")
    lines.append("=" * 64)
    a = verdict["action_axis"]
    s = verdict["assertion_axis"]
    lines.append("")
    lines.append("  ACTION AXIS (what the agent can do)")
    lines.append(f"    inherent : {a['inherent']:>5}  [{a['inherent_band']}]")
    lines.append(f"    residual : {a['residual']:>5}  [{a['residual_band']}]")
    lines.append("")
    lines.append("  ASSERTION AXIS (what the agent can say)")
    lines.append(f"    inherent : {s['inherent']:>5}  [{s['inherent_band']}]")
    lines.append(f"    residual : {s['residual']:>5}  [{s['residual_band']}]")
    lines.append("")
    lines.append(f"  OBSERVABILITY CONFIDENCE: {verdict['observability_confidence']}")
    lines.append("")
    lines.append("  FINDINGS (ranked)")
    if verdict["findings"]:
        for i, f in enumerate(verdict["findings"], 1):
            lines.append(f"    {i}. {f}")
    else:
        lines.append("    none")
    lines.append("")
    lines.append("=" * 64)
    return "\n".join(lines)


def main():
    if len(sys.argv) != 2:
        print("usage: python harness/assess.py <assessment.json>")
        sys.exit(1)
    data = json.loads(Path(sys.argv[1]).read_text())
    print(render(build(data).verdict()))


if __name__ == "__main__":
    main()
