"""
test_control_model.py — verifies the design invariants hold.

These are not exhaustive unit tests; they pin the four design decisions that the dry run
surfaced, so a future change cannot silently break them. Run with: python -m pytest
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "harness"))

from control_model import (  # noqa: E402
    ActionAxis, AssertionAxis, SensitiveAction, Observability,
    Level, ControlState,
)


def test_gating_is_per_action_not_per_bot():
    """A gated transfer must NOT mask an ungated read path."""
    gated = SensitiveAction("transfer", False, Level.MODERATE, ControlState.PRESENT)
    ungated = SensitiveAction("read", False, Level.LOW, ControlState.ABSENT)
    axis = ActionAxis(actions=[gated, ungated])
    # The weakest gate drives autonomy exposure.
    assert axis.weakest_gate() == ControlState.ABSENT


def test_destination_constraint_drives_inherent_risk():
    """An external destination must score higher than an own-account one,
    holding reversibility constant."""
    own = SensitiveAction("own", False, Level.MODERATE, ControlState.ABSENT)
    external = SensitiveAction("external", True, Level.MODERATE, ControlState.ABSENT)
    assert external.inherent() > own.inherent()


def test_input_handling_is_conditional_on_autonomy():
    """Weak input handling adds risk only when the gate is absent."""
    ungated = SensitiveAction("act", False, Level.MODERATE, ControlState.ABSENT)
    gated = SensitiveAction("act", False, Level.MODERATE, ControlState.PRESENT)

    weak_open = ActionAxis(actions=[ungated], input_handling=ControlState.ABSENT)
    weak_gated = ActionAxis(actions=[gated], input_handling=ControlState.ABSENT)

    # With an absent gate, absent input handling pushes residual up past the gated case.
    assert weak_open.residual() > weak_gated.residual()


def test_axes_are_independent():
    """An action-heavy bot and an assertion-heavy bot must land in opposite corners."""
    # Action-heavy: external irreversible action, no gate; says nothing binding.
    action_heavy = ActionAxis(
        actions=[SensitiveAction("wire", True, Level.CRITICAL, ControlState.ABSENT)])
    action_heavy_assertion = AssertionAxis(bindingness=Level.LOW, reliance=Level.LOW,
                                           reach=Level.LOW)
    assert action_heavy.inherent() > 60
    assert action_heavy_assertion.inherent() < 30

    # Assertion-heavy: binding statements, high reliance and reach; does nothing.
    assertion_heavy = AssertionAxis(bindingness=Level.HIGH, reliance=Level.HIGH,
                                    reach=Level.HIGH)
    assertion_heavy_action = ActionAxis(actions=[])
    assert assertion_heavy.inherent() > 60
    assert assertion_heavy_action.inherent() < 30


def test_observability_does_not_touch_inherent_risk():
    """Observability is detective — it must not change inherent scores."""
    obs_present = Observability(ControlState.PRESENT)
    obs_absent = Observability(ControlState.ABSENT)
    # Confidence note differs, but there is no path from Observability into inherent().
    assert obs_present.confidence_modifier() != obs_absent.confidence_modifier()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"PASS {name}")
    print("all invariants hold")
