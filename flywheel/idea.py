"""The Idea agent behind ``claude -p`` (Explore, step 4, ADR-0030).

The agent sees the field catalog, the two transforms and the trial rule, never data from the
world, so one cached call serves every seed. It returns 3 to 22 specs, each a ``hypothesis`` or a
``control`` (a spec it expects to fail, which the referee must reject). ``validate`` rejects a
proposal with a repeat, an off-menu field or transform, or fewer than ``MIN_CONTROLS`` controls
on undefined fields; a rejected proposal fails the run rather than being repaired.
"""

from __future__ import annotations

from collections.abc import Callable

from common import llm

from .kernel import HORIZON_Q, TARGET, TRANSFORMS
from .world import FACTOR, NOISE_FIELDS

TASK = "flywheel_idea"
VERSION = "1"
MIN_CONTROLS = 2
NO_DEFINITION = "a reported quarterly ratio; no definition is given"
CATALOG = {FACTOR: "net debt divided by EBITDA, reported each quarter"} | {
    f: NO_DEFINITION for f in NOISE_FIELDS
}
# Controls are checked against what the agent was told, not against the world's answer key.
UNDEFINED = frozenset(f for f, d in CATALOG.items() if d == NO_DEFINITION)
TRANSFORM_TEXT = {"level": "its latest value", "change": f"its change over {HORIZON_Q} quarters"}

SYSTEM = (
    "You are the Idea agent of a credit research loop. You propose which features to test; "
    "a separate statistical referee judges each one. Answer only with the JSON the schema asks for."
)
SCHEMA = {
    "type": "object",
    "properties": {
        "specs": {
            "type": "array",
            "minItems": 3,
            "maxItems": len(CATALOG) * len(TRANSFORMS),
            "items": {
                "type": "object",
                "properties": {
                    "field": {"type": "string", "enum": list(CATALOG)},
                    "transform": {"type": "string", "enum": list(TRANSFORMS)},
                    "role": {"type": "string", "enum": ["hypothesis", "control"]},
                    "reason": {"type": "string"},
                },
                "required": ["field", "transform", "role", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["specs"],
    "additionalProperties": False,
}


def prompt() -> str:
    fields = "\n".join(f"- {f}: {d}" for f, d in CATALOG.items())
    transforms = "\n".join(f"- {t}: {d}" for t, d in TRANSFORM_TEXT.items())
    return f"""Goal: find features of an issuer's published financials that predict a rating
downgrade within the next {HORIZON_Q} quarters, for 200 issuers observed quarterly.

Fields:
{fields}

Transforms (a feature is one field with one transform):
{transforms}

Rules:
- Each feature you propose is one trial. All proposals are judged together, with a
  Benjamini-Hochberg correction across them, so every extra feature makes each one harder
  to pass. Propose what you think is worth a trial, not everything.
- Include at least {MIN_CONTROLS} negative controls: features on fields with no definition
  that you expect to fail. Mark them role "control"; mark the rest role "hypothesis".
- Give each feature a one-line reason. Do not repeat a feature."""


def validate(specs: list[dict]) -> list[dict]:
    """The agent's specs as Explore specs; ``ValueError`` if the proposal breaks a rule."""
    keys = [(s["field"], s["transform"]) for s in specs]
    if len(set(keys)) != len(keys):
        raise ValueError(f"repeated spec in {keys}")
    for f, t in keys:
        if f not in CATALOG or t not in TRANSFORMS:
            raise ValueError(f"off-menu spec {f}:{t}")
    controls = [s for s in specs if s["role"] == "control" and s["field"] in UNDEFINED]
    if len(controls) < MIN_CONTROLS:
        raise ValueError(f"{len(controls)} controls on undefined fields, need {MIN_CONTROLS}")
    return [
        {"field": s["field"], "transform": s["transform"], "target": TARGET,
         "horizon_q": HORIZON_Q, "role": s["role"]}
        for s in specs
    ]  # fmt: skip


def llm_idea_agent(call: Callable[..., llm.Result] = llm.call) -> list[dict]:
    """One cached ``claude -p`` call; raises if the call fails or the proposal is invalid."""
    res = call(TASK, VERSION, SYSTEM, prompt(), SCHEMA, input_ref="flywheel catalog")
    if not res.ok:
        raise RuntimeError(f"Idea agent call failed: {res.error}")
    return validate(res.output["specs"])
