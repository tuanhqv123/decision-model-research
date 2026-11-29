# Why DMA-2B: why a decision model, why d1-2B, why 2B, and what the choice costs

This note explains the choices behind DMA-2B for a reader deciding whether to use it or build on it. Every number is
labelled:
- **measured**: computed by us, with the file it comes from;
- **reported**: copied from another paper;
- **vendor claim**: published by Liquid AI without a technical report.

The costs in the last sections are as real as the gains.

## 1. The problem we were solving

A phone agent has to choose, at every step, one action on the current screen: tap this element, type this text,
scroll, go back, open an app, or stop. Most published mobile agents do this with a generative vision-language model
(VLM). The VLM reads the screenshot, often writes a reasoning trace, then writes the action as text, and the harness
parses that text. This has three practical costs:

1. **The output is a string.** A malformed or out-of-schema action becomes a runtime error that the harness must
   catch and retry.
2. **Decoding is sequential.** Each step costs as many forward passes as there are output tokens, and more when the
   model reasons first.
3. **There is no probability for the action.** The software around the model cannot tell a confident step from a
   guess, so it cannot decide when to act and when to ask the user.

## 2. Why a decision model

A decision model reads the state once and returns, in **one forward pass**, a probability over a closed set of answers
for each typed question. For a phone, the questions are: which action, which element, which scroll direction, which
app, and which span of the input to type. The action is assembled from the most likely answers. What this buys, with
evidence:

| Property | What it means in practice | Evidence |
|---|---|---|
| Output always fits the schema | Every answer is one of the listed options, so there is no parsing and no invalid action | **Measured:** 0 of 1,394 actions were unrepresentable in a 104-task AndroidWorld run of an earlier checkpoint (AGENTS.md, program log 2026-11-08/09) |
| One forward pass, no tokens | Latency does not grow with an output or a reasoning trace | **Measured:** 123 ms median, 144 ms p95 per decision on one RTX 4090; 119 ms below 50 screen elements vs 129 ms at 150 or more (`benchmarks/results/2026-11-16-latency/lat_idle_500.json`) |
| Every answer has a probability | The agent can act when sure and ask otherwise | **Measured:** a threshold chosen on held-out episodes acts on 80.5% of AndroidControl-High steps with a mean error rate of 19.0% (target 20%) (`benchmarks/results/2026-11-16-ac-noterm/paper_numbers.json`, paper §6) |
| Elements are chosen, not pointed at | The model picks an element id from the accessibility list, so a tap always lands on a real element | Contract: `benchmarks/train/ac_common.py`, `docs/research/CONTRACT-v3-io.md` |

## 3. Why d1-2B as the base

We tried other routes first. The table records what happened to each.

| Route | What happened | Evidence |
|---|---|---|
| Frozen text/image embeddings (EmbeddingGemma) plus a small classification head | **Failed.** Accuracy 0.5828 equals the majority-class baseline (always "click"): the head learned the prior, not the task | AGENTS.md, VERIFICATION GATE and 2026-10-16 entries |
| Generative GUI VLMs (UI-Venus, Qwen2.5-VL family) | Not used as the base, because they have the three costs of §1. We compare against their reported numbers instead of re-running them | AGENTS.md: 2026-10-15 baseline run, 2026-10-28 base-model decision |
| **d1-2B** (LiquidAI, released 2026-10-27) | **Chosen.** An open-weights decision model built on a vision-language backbone, with typed questions, element/box answers and probabilities in one pass | `notes/lfm3-d1-2b.md` |

Why d1-2B in particular:
- **It already is a decision model with vision.** One forward pass, typed questions, a probability for every answer.
  We had to teach it the phone task, not build the interface.
- **It replaces the earlier d1-3B with fewer parameters.** The vendor claims higher scores than d1-3B on every
  benchmark it reports, for example Decision Index 51.1 vs 49.0 (**vendor claim**, `notes/lfm3-d1-2b.md`).
- **Open weights** under the LFM Open License v1.0, so it can be fine-tuned and the result released.
- **Fine-tuning works on it.** The untrained model scores 59.8% (Low) and 40.2% (High) on AndroidControl; after our
  fine-tune it scores 90.5% and 74.2%. On High, the fine-tuned model is right on 3,167 steps where the base is wrong,
  and the base is right on only 292 where ours is wrong (**measured**, `paper_numbers.json`).

## 4. Why 2B

- **One consumer GPU is enough for a full fine-tune.** All parameters except the tied embedding are trained, the
  vision encoder included. Peak memory was 14.6 GB and one run took about 16 hours on one 24 GB RTX 4090
  (**measured**, training logs in the dataset `tuanhqv123/DMA-2B-results`, `training/exec2_s1/train.log`). That made
  it affordable to train three seeds and check that the result is not luck.
- **A phone is the target.** The LFM3 backbone was designed with on-device latency as an objective, and the vendor
  ships the vision-language backbone at 4-bit with 1.59 GB of weights (MLX) (**vendor claim**). We have not measured
  DMA-2B on a phone.
- **Small did not cost accuracy on the harder setting.** Among published results, DMA-2B is the best 2B model on
  AndroidControl-High (next section).

## 5. How it compares

### 5.1 Against every published GUI agent of up to 4B (the fair size class)

AndroidControl test split, 8,444 steps, InfiGUI-R1 evaluation code.
- **Type**: the action type is right.
- **Grounding**: for click and long-press steps with the right type, the click lands on the target element.
- **SR**: the whole step is right.

Other rows are **reported** by their papers; Type and Grounding come from InfiGUI-R1's Table 3. "–" means not reported.
‡ means scored on 7,708 test steps.

| Model | Size | How it is trained | Low Type | Low Grounding | **Low SR** | High Type | High Grounding | **High SR** |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-VL-3B | 3B | general VLM, prompted | – | – | 59.3 | – | – | 38.9 |
| UI-R1-3B | 3B | RL | – | – | 66.4 | – | – | 45.4 |
| GUI-R1-3B | 3B | RL | – | – | 64.4 | 58.0 | 56.2 | 46.6 |
| MAI-UI-2B | 2B | SFT + online RL | – | – | – | – | – | 67.3 |
| OS-Atlas-4B‡ | 4B | SFT | 91.9 | 83.8 | 80.6 | 84.7 | 73.8 | 67.5 |
| UI-TARS-2B | 2B | SFT | **98.1** | 87.3 | 89.3 | 81.2 | 78.4 | 68.9 |
| InfiGUI-R1-3B | 3B | SFT + RL | 96.0 | **93.2** | 92.1 | 82.7 | 74.4 | 71.1 |
| UI-Genie-3B | 3B | SFT, self-generated data | – | – | **93.8** | – | – | 72.9 |
| GUI-SAGE-3B | 3B | RL | – | – | 93.4 | – | – | **75.4** |
| d1-2B (our base, not trained) | 2B | none | 80.0 | 76.9 | 59.8 | 63.6 | 63.1 | 40.2 |
| **DMA-2B (ours)** | **2B** | **SFT** | 96.8 | 91.2 | 90.5 | **87.0** | **80.4** | 74.2 |

How to read it:
- **High (only the goal is given), the harder setting.**
  - DMA-2B is the **best 2B model**: 74.2 against UI-TARS-2B 68.9 and MAI-UI-2B 67.3.
  - It is **second among all models of up to 4B**, after GUI-SAGE-3B (75.4).
  - It has the **highest Type (87.0)** and the **highest Grounding (80.4)** of every model that reports them. It
    chooses the right kind of action more often, and when it does, it hits the right element more often.
- **Low (the step instruction says what to do).**
  - DMA-2B (90.5) is above UI-TARS-2B (89.3) and OS-Atlas-4B (80.6).
  - It is below InfiGUI-R1-3B (92.1), GUI-SAGE-3B (93.4) and UI-Genie-3B (93.8).
  - UI-TARS-2B is better at the action type (98.1 against 96.8) and InfiGUI-R1-3B at the target (93.2 against 91.2).
- The 95% interval of our scores is 89.7–91.3 (Low) and 73.1–75.3 (High). Three training seeds give 90.7 ± 0.2 and
  74.0 ± 0.4, so the result is not a lucky run (`seeds_summary.json`).

### 5.2 Against larger models (summary; full list in the paper's appendix table)

- **On High, DMA-2B is above five 7–8B generative agents**: AgentCPM-GUI-8B 69.2, MAI-UI-8B 69.1, OS-Atlas-7B 71.2,
  UI-TARS-7B 72.5 and GUI-Owl-7B 72.8.
  - It is level with MobileRL-9B (73.9) and UI-Genie-7B (74.2).
  - Higher are UI-Venus-Navi-7B 76.1, GUI-SAGE-7B 76.8, and six of the eight models of 30B or more, up to 79.1.
- **On Low,** DMA-2B is 0.8–4.3 points below twelve models of 3–72B.
- **On AndroidControl-Curated, DMA-2B is above every model the benchmark's authors report:** 89.7 (Easy), 73.6 (Hard,
  box) and 77.0 (Hard). Our scorer gives the same verdict as the authors' scoring functions on every row
  (`curated_official_diff.json`).

### 5.3 Why the comparison is approximate

The other rows come from their own papers, with their own prompts and scorers. They also use **different inputs**:
they read the screenshot and write the action as text, while DMA-2B also reads the accessibility element list and
chooses an element. We did not re-run them.

### 5.4 How our training differs, and which parts explain the result

| | Generative GUI agents above | DMA-2B |
|---|---|---|
| Input | screenshot; history as text | screenshot **and accessibility element list**; previous actions with their effect ("screen changed" / "no change") |
| Output | the action written as text, often after a reasoning trace | **one forward pass**, a probability for every option |
| Click target | a point (x, y) on the image | **an element** of the list |
| Training | SFT on GUI trajectories, often followed by RL (GRPO-style rule rewards or online RL) | **SFT only**, one epoch, no RL, no reasoning traces |
| Training data | the step instruction or the goal per step | the **full** AndroidControl training split (13,594 episodes, 88,308 steps) rebuilt with: 34% of episodes goal-only (as in High); **local goals** of 1–4 consecutive instructions, each followed by a **"done" row**; steps that continue an instruction **repeated 3×** (116,139 rows) |

Which of these differences explain the result, with evidence:
1. **The input and the interface alone do not.** The base model d1-2B reads exactly the same screenshot and element
   list and answers the same questions, yet scores 59.8 / 40.2. Training is what adds 30.7 and 34.0 points (paired 95%
   intervals 29.4–32.1 and 32.6–35.5).
2. **The design of the training data does.** Our earlier recipe, a curated 40k-row subset without local goals, gave
   89.3 / 69.7. The final recipe gives 90.5 / 74.2: **+4.5 points on High** (paper, ablation table). The final recipe
   differs in two ways at once: the full training split instead of a subset, and local goals with "done" rows. The
   ablation does not separate the two.
3. **Removing "done" at test time adds 3.7 points on Low.** AndroidControl has no "done" action, so the model's "done"
   answer is removed and its next-best action is used (paper §3.3, §8).
4. **Choosing an element instead of a point** means a click cannot fall between elements. This is consistent with
   DMA-2B's higher High grounding (80.4 against at most 78.4), but we have not trained a pixel-pointing DMA-2B to
   measure this part on its own.

## 6. What the choice costs

These are the problems of choosing a decision model, each one measured or read from our own runs.

1. **It needs the accessibility element list.** The model chooses among listed elements, so it cannot tap something
   that has no element, and it cannot act from pixels alone. Screens that hide their elements, such as some games,
   canvases and system shades, are out of reach. In our agent, the notification shade is invisible to it (AGENTS.md,
   2026-11-16, harness defect 2).
2. **It can only type text that is in its input.** Typed text is a span copied from the goal or the instruction. It
   cannot compose a new message. In the agent, an LLM writes the text.
3. **It does not plan.** It answers "what now on this screen", not "what is the plan". Alone on AndroidWorld, which
   checks whether whole tasks finish on a live emulator, an earlier DMA-2B release scored 25 of 115 tasks (21.7%: 24
   full successes and 2 half-credit tasks, run `aw116_v4g` in `benchmarks/results/2026-11-12-maskenv/`).
   - Generative agents of similar size report far more: MAI-UI-2B reports 49.1% (**reported**), with a different
     harness.
   - A published study found that putting a decision model inside an existing agent lowered its AndroidWorld success
     from 57.5% to 44.3% (arXiv 2610.13092, **reported**).
   - Our answer is a split: an LLM plans and writes text, and DMA-2B chooses each action
     (`integrations/mobile-use/`). On our own 20-task emulator suite that agent completed 60/60 runs, but that suite
     is ours and its tasks are short, so it is not a benchmark result.
4. **Its action set is fixed.** It has no drag action, so it cannot move a slider. An LLM asking for one makes it
   scroll instead (`benchmarks/results/2026-11-16-llmexec2/README.md`).
5. **Knowing when to stop is the hardest decision.** The model learned to answer "done" when an instruction is
   finished. If "done" is left allowed on AndroidControl, it answers "done" on 449 steps where the demonstrator still
   acts, which costs 3.7 points on Low (paper §8).
6. **Per-step accuracy is not task success.** On High, every step of an episode is right in 30.6% of episodes,
   falling to 5.3% for episodes of ten steps or more (paper §7).
7. **Its probability is over-confident.** Mean confidence is 88.7% against 74.2% accuracy, and it ranks errors only
   moderately (AUROC 0.731).
   - The gate still works (80.5% of steps acted on at a 19.0% error rate), but only because the threshold is
     calibrated on held-out data.
   - In earlier experiments, a threshold calibrated for one checkpoint did not hold for another (17.3% vs 23.9% risk,
     AGENTS.md 2026-11-03). Recalibrate the threshold for every new checkpoint.
8. **The base model's own numbers are vendor claims.** Liquid AI published blog posts and model cards but no technical
   report. The vendor's latency (5.7 ms per decision on an H100) does not carry over to our inputs, a full screenshot
   plus a long element list: we measure 123 ms on an RTX 4090.
9. **The license has conditions.** The weights inherit the LFM Open License v1.0, which is not an OSI open-source
   license. Read it before commercial use.

## 7. When to choose DMA-2B, and when not

Choose it when:
- the app exposes an accessibility tree;
- the agent must be fast and cheap per step;
- each action must be valid by construction;
- you want a probability to decide when to ask a person;
- something else, a person or an LLM, supplies the plan and any free text.

Do not use it alone when:
- the task needs multi-step planning, free-text writing or gestures outside its action set;
- the screen has no usable accessibility tree;
- you need task-level success without a planner.

## Sources

- Paper: `papers/latex/dma-2b-androidcontrol/main.pdf`.
- Numbers: `benchmarks/results/2026-11-16-ac-noterm/`.
- Every prediction and training log: Hugging Face dataset `tuanhqv123/DMA-2B-results`.
- Weights: `tuanhqv123/DMA-2B`, branches `main` (seed 0), `seed1` and `seed2`.
