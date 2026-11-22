# 0030 — Flywheel step 4: the Idea agent moves to `claude -p`

Status: accepted    Date: 20261122T0620

## Context
System v1.0.0 passed acceptance (ADR-0029) with a scripted Idea agent that proposes every
field × transform (22 specs). ADR-0028 names the Idea agent as the first and only agent to move
to an LLM after the skeleton passes. The step should show one concept: an agent proposes
hypotheses from its prior, and the one referee, not the agent, decides what passes. It should
not become a study of LLM discovery ability.

What the agent sees decides what the step can show. The mock world names its cause
`net_leverage` and its decoys `field_01` to `field_10` (Design 08), so any agent with a credit
prior will propose leverage first.

## Options
1. Rename every field to a meaningless name: the agent has no prior, proposes everything or at
   random, and the step adds nothing over the scripted agent.
2. Attach plausible but false descriptions to the decoys (for example "interest coverage") so the
   agent proposes believable wrong ideas: closer to real research, but it adds invented content
   to the world that no stage reads.
3. Show the field names as they are, with one line each (`net_leverage`: net debt over EBITDA;
   `field_k`: a reported ratio with no definition), and require at least two negative controls:
   specs the agent expects to fail, which the referee must reject.

## Decision
Option 3. Negative controls are standard practice for a hypothesis generator. They keep the
false-discovery side of acceptance exercised when the agent's own choice would skip every decoy.
- Prompt: the task (downgrade within 4 quarters), the 11 fields, the 2 transforms, and the rule
  that every spec is one trial in a Benjamini-Hochberg family, so a wider family costs power. No
  data from the world goes into the prompt, so the proposal is the same for every seed and the
  run makes one model call (cached on disk, `common.llm`). Using the per-issuer `Context` is left
  for a later step.
- Output schema: 3 to 22 specs, each with a field, a transform, a role (`hypothesis` or
  `control`) and a one-line reason. After parsing, the agent's proposal is rejected (the run fails,
  and that failure is reported) if any spec repeats, any field or transform is not on the menu,
  or fewer than 2 specs are controls on decoy fields.
- Acceptance: the ADR-0029 bar, unchanged in level, on seeds 0-19 for both worlds, run once. The
  noise rate is now counted over the decoy specs the agent proposed (hypotheses and controls), no
  longer over a fixed 20 per seed. Nothing is tuned on the result. If the run fails, it is
  reported as failed and the scripted agent stays the default.

## Consequences
- `Explore` takes the agent as a parameter; the scripted agent stays the default and stays tested.
  `uv run python -m flywheel.run --seeds 20 --accept --agent llm` runs this step.
- Explore minor version (0.2.1 → 0.3.0); system 1.0.0 → 1.1.0 if the run passes.
- The step does not test whether an LLM can find an unnamed cause: the name gives the cause away
  by design. A harder world, with options 1 or 2, is the revisit if discovery itself has to be shown.
- We will know this was wrong if the controls the agent picks are not decoys in practice (the
  validation rejects that), or if the agent's family is so small that BH no longer protects
  anything a reader can see.
