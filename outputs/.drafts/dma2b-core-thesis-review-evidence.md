# Evidence notes: DMA-2B core thesis (2026-11-29)

All numbers are from `papers/latex/dma-2b-androidcontrol/tables/{numbers,tab_small_rows,tab_types_rows,tab_seeds_rows}.tex`
(generated from `benchmarks/results/2026-11-16-ac-noterm/` and `2026-11-12-base/`) unless marked *reported*.

## What the work set out to build (the outcome)

AGENTS.md north star: "a small, honest, fast decision model a mobile agent can be trusted to act behind." The paper
is about the **action-selection component** of a phone agent, which needs four properties:
1. it chooses the next action well;
2. its output is always executable;
3. it says how sure it is, so the agent can ask;
4. it is cheap enough to run per step on a device.

## The design choice under test

Generative GUI agents write the action as text, often after a reasoning trace. A decision model instead answers
typed questions by choosing among closed options in one forward pass: action type, element id, scroll direction, app
from the installed list, and a span of the input to type.

- Properties 2–4 follow from the design. Each is measured:
  - 0 of 1,394 actions were unrepresentable (earlier checkpoint, AGENTS.md 2026-11-08);
  - the gate acts on 80.5% of steps at a 19.0% mean error rate;
  - one decision takes 123 ms median.
- Property 1 is the open question. The common assumption (AGENTS.md 2026-10-16 caveats) is that a single-pass chooser
  is weaker than an autoregressive VLM.

## Measured evidence for property 1 (AndroidControl, 8,444 steps, InfiGUI-R1 scorer)

| Fact | Value | Source |
|---|---|---|
| High SR, released model | 74.2 (95% CI 73.1–75.3) | `numbers.tex` OURSCI* |
| High SR over 3 seeds | 74.0 ± 0.4 | `tab_seeds_rows.tex` |
| Larger generative agents below on High | 12 (7B–72B), e.g. UI-TARS-7B 72.5, OS-Atlas-7B 71.2, Qwen2.5-VL-72B 67.4 | *reported*; `tab_small_rows.tex` |
| Generative agents above on High | GUI-SAGE-3B 75.4; UI-Venus-Navi-7B 76.1; GUI-SAGE-7B 76.8; six ≥30B up to 79.1; UI-Genie-7B level 74.2 | *reported*; `tab_ac_rows.tex` |
| High action-type accuracy | 87.0, above every model in Table 2 that reports it and above UI-TARS-72B 85.2 | `tab_small_rows.tex`; UI-TARS table (*reported*) |
| High grounding | 80.4; UI-TARS-7B 80.5; UI-TARS-72B 81.5 | same |
| Low SR | 90.5; below InfiGUI-R1-3B 92.1, GUI-SAGE-3B 93.4, UI-Genie-3B 93.8 | same |
| Low action-type accuracy | 96.8; others that report it 92–98 | same |
| Same input and questions, untrained | 59.8 / 40.2 | `numbers.tex` BASE* |
| Earlier data recipe (40k rows, no local goals) | 89.3 / 69.7 | paper §8 |
| Per action type, High, base → ours | click 43.8→73.2, scroll 11.8→75.7, open app 59.0→91.8, wait 25.4→63.7, back/home 17.2→59.8, type text 73.4→80.5 | `tab_types_rows.tex` |

## Reading of the evidence

- **The decision model does not trade accuracy for its other properties on the harder, goal-only setting.**
  - Its lead is in deciding **what to do next** (type 87.0).
  - Its pointing is at the level of the best 7B agents.
  - It trails on Low, where the instruction already names the action and pixel grounding decides.
- **The input alone does not explain the result.** With the same input and no training, the model scores 40.2 on High.
- **The data design matters:** +4.5 on High over the earlier recipe. The ablation changes two things at once.

## Confounds and what would falsify the thesis

- **Inputs differ.** DMA-2B also reads the accessibility element list.
  - Falsifier not run: a generative VLM of the same size with the same input and training data that matches or beats
    it. The paper may therefore claim that generation is **not necessary**, not that choosing is **better** than
    generating.
- **Other rows are reported, not re-run.** Prompts and scorers differ.
- **Teacher-forced per-step scoring.** AndroidControl does not measure task completion.
- **One benchmark family:** AndroidControl and its curated version.

## Closest prior work (novelty boundary)

- **GUI-JEPA** (arXiv 2610.36877): decoder-free, scores candidates in one batched pass. It reports AndroidControl only
  relative to a fine-tuned Qwen2.5-VL-7B (86–92% of its accuracy, 2.8–4.0× faster). That is a chooser *below* a 7B
  generator.
- **Jev-Mobile** (arXiv 2609.30186): a decision model as executor under a VLM planner. It reports AndroidWorld only.
- **CORA** (arXiv 2604.09155): conformal risk control for mobile GUI with a **separate guardian model**.
- **What is new here:** a chooser that reaches or exceeds much larger generators on the goal-only setting, the
  analysis of where it gains, and an ask gate from the actor's own probability.

## Why 2B

2B is the size class that runs on a phone, and it is the smallest open vision decision model (d1-2B). It also makes
the test strict: if a 2B chooser matches 7–72B generators, generation is not what accuracy needs. **2B is an
experimental condition, not the contribution.** The title should not lead with it.
