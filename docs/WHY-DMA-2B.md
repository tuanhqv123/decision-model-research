# Why DMA-2B: why a decision model, why d1-2B, why 2B, and what the choice costs

This note explains the choices behind DMA-2B for a reader deciding whether to use it or build on it. Every number is
labelled:
- **measured**: computed by us, with the file it comes from;
- **reported**: copied from another paper;
- **vendor claim**: published by Liquid AI without a technical report.

The costs in the last sections are as real as the gains.

## In one minute

- **What DMA-2B is.** A 2B model that looks at the phone screen and the list of on-screen elements and answers, in one
  pass, which action to take and on which element, with a probability. It writes no text.
- **What it achieves.** On AndroidControl-High, where only the goal is given, it scores 74.2%. That is the best of any
  2B model and higher than twelve larger models of 7B–72B. On AndroidControl-Low it is good (90.5%) but not the best.
- **Why it wins on High.**
  - It is best at deciding **what to do next** (right kind of action on 87.0% of steps, more than UI-TARS-7B and -72B).
  - It points **as well as the best 7B models**: it chooses from the element list instead of guessing pixels.
  - It never invents app names or text: it picks apps from the installed list and copies text from the goal.
- **What made it work.** The training data, not the input alone. The untrained model with the same input scores only
  40.2% on High. The training data imitates the High situation, groups instructions into small sub-goals with a "done"
  step, and shows whether each past action changed the screen.
- **What it cannot do.**
  - It needs the element list.
  - It cannot write new text or plan a whole task; an LLM does that in our agent.
  - It has no drag action.
  - Its confidence is over-confident and needs a threshold calibrated on held-out data.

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

## 5. How it compares, and why it wins where it wins

### 5.1 The comparison

AndroidControl test set: 8,444 steps from real phone tasks. For each step the model sees the screen and must give the
next action. It is scored with the same evaluation code (InfiGUI-R1's) for DMA-2B.
- **Low**: the model is told the step ("Click on the rename option").
- **High**: the model is only told the overall goal ("Rename the Flowers folder to Flora"). This is the harder
  setting.
- **Type**: the kind of action is right (click, scroll, type, open app, wait, back).
- **Grounding**: for a click with the right type, it hits the right element.
- **SR**: the whole step is right. This is the main number.

Other rows are **reported** by their papers. "–" means not reported. † means 500 sampled steps; ‡ means 7,708 steps.
The table lists every published GUI agent of up to 4B, and **every larger model whose High SR is below DMA-2B's**.

| Model | Size | How it is trained | Low Type | Low Grounding | **Low SR** | High Type | High Grounding | **High SR** |
|---|---|---|---|---|---|---|---|---|
| *Up to 4B* | | | | | | | | |
| Qwen2.5-VL-3B | 3B | general VLM, prompted | – | – | 59.3 | – | – | 38.9 |
| UI-R1-3B | 3B | RL | – | – | 66.4 | – | – | 45.4 |
| GUI-R1-3B | 3B | RL | – | – | 64.4 | 58.0 | 56.2 | 46.6 |
| MAI-UI-2B | 2B | SFT + online RL | – | – | – | – | – | 67.3 |
| OS-Atlas-4B‡ | 4B | SFT | 91.9 | 83.8 | 80.6 | 84.7 | 73.8 | 67.5 |
| UI-TARS-2B | 2B | SFT | 98.1 | 87.3 | 89.3 | 81.2 | 78.4 | 68.9 |
| InfiGUI-R1-3B | 3B | SFT + RL | 96.0 | 93.2 | 92.1 | 82.7 | 74.4 | 71.1 |
| UI-Genie-3B | 3B | SFT, self-generated data | – | – | 93.8 | – | – | 72.9 |
| GUI-SAGE-3B | 3B | RL | – | – | 93.4 | – | – | 75.4 |
| *Larger, but lower than DMA-2B on High* | | | | | | | | |
| Qwen2.5-VL-7B | 7B | general VLM, prompted | – | – | 62.5 | – | – | 47.1 |
| GUI-R1-7B | 7B | RL | – | – | 66.5 | 71.6 | 65.6 | 51.7 |
| Aguvis-7B† | 7B | SFT | – | – | 80.5 | – | – | 61.5 |
| Aguvis-72B† | 72B | SFT | – | – | 84.4 | – | – | 66.4 |
| Qwen2.5-VL-72B | 72B | general VLM, prompted | – | – | 93.7 | – | – | 67.4 |
| MAI-UI-8B | 8B | SFT + online RL | – | – | – | – | – | 69.1 |
| AgentCPM-GUI-8B | 8B | SFT + RL | 94.4 | – | 90.2 | 77.7 | – | 69.2 |
| OS-Atlas-7B‡ | 7B | SFT | 93.6 | 88.0 | 85.2 | 85.2 | 78.5 | 71.2 |
| MobileRL-7B | 7B | SFT + online RL | – | – | 91.4 | – | – | 71.3 |
| UI-TARS-7B | 7B | SFT | 98.0 | 89.3 | 90.8 | 83.7 | 80.5 | 72.5 |
| GUI-Owl-7B | 7B | SFT + RL | – | – | – | – | – | 72.8 |
| MobileRL-9B | 9B | SFT + online RL | – | – | 94.3 | – | – | 73.9 |
| *Decision models (this work)* | | | | | | | | |
| d1-2B (base, not trained) | 2B | none | 80.0 | 76.9 | 59.8 | 63.6 | 63.1 | 40.2 |
| **DMA-2B** | **2B** | **SFT** | 96.8 | 91.2 | 90.5 | **87.0** | 80.4 | **74.2** |

The short version:
- **High:** DMA-2B is the **best 2B model** and scores **higher than twelve larger models (7B–72B)**.
  - It is second among models of up to 4B, after GUI-SAGE-3B (75.4).
  - UI-Genie-7B is level (74.2).
  - UI-Venus-Navi-7B, GUI-SAGE-7B and six models of 30B or more are higher, up to 79.1. The full list is in the
    paper's appendix.
- **Low:** DMA-2B (90.5) beats UI-TARS-2B and OS-Atlas, but several 3B models and many large ones are higher.
- **Seeds:** three seeds give 90.7 ± 0.2 and 74.0 ± 0.4, so the result is not luck.

### 5.2 The essence: what a step needs, and which part DMA-2B does better

Every step is two decisions:
1. **What to do next.** Click, scroll, type, open an app, wait or go back. This is the **Type** column.
2. **The details.** Which element, which direction, which app, which text. For clicks, this is the **Grounding**
   column.

DMA-2B's advantage is almost entirely in **decision 1, when only the goal is given**:

- **What to do next: clearly better.**
  - On High, DMA-2B picks the right kind of action on **87.0%** of steps. That is higher than every model in the table
    that reports it, including the 7B UI-TARS (83.7) and OS-Atlas (85.2), and the 72B UI-TARS (85.2).
  - On Low, the instruction already says what to do, so every model is at 92–98% and there is nothing to win. **That
    is why DMA-2B's lead is on High and not on Low.**
  - Why it is good at this:
    - Its training data imitates the High situation: a third of the training tasks show only the goal.
    - Every past action is shown with its effect ("screen changed" / "no change"), so the model can tell whether its
      last tap worked.
  - We have not trained a variant without these two features, so this explanation is supported, not proven.
- **Where to click: as good as the best 7B models, not better.**
  - On High its clicks hit the right element 80.4% of the time: UI-TARS-7B 80.5, UI-TARS-72B 81.5.
  - On Low, 91.2 against 93.2 for InfiGUI-R1-3B.
  - Choosing from the list of on-screen elements, like a multiple-choice question, lets a 2B model point as well as 7B
    models that must find the right spot from pixels alone.
- **Apps and text: almost never wrong in form.** The app is picked from the installed-app list, and the text is copied
  from the goal. The model cannot invent a non-existent app or misspell the text.
  - Open-app steps are right **97.9%** (Low) and **91.8%** (High).
  - Typing steps are right 95.3% and 80.5%.

What training changed, by kind of action. Same input and same questions; only the weights differ. Step success (%):

| Correct action | Share of steps | Low, base → DMA-2B | High, base → DMA-2B |
|---|---|---|---|
| Click | 60.1 | 64.9 → 88.5 | 43.8 → 73.2 |
| Scroll | 14.3 | 24.4 → 92.3 | 11.8 → 75.7 |
| Type text | 7.5 | 92.9 → 95.3 | 73.4 → 80.5 |
| Open app | 7.2 | 77.8 → 97.9 | 59.0 → 91.8 |
| Wait | 6.7 | 25.4 → 88.2 | 25.4 → 63.7 |
| Back / Home | 4.1 | 73.2 → 97.1 | 17.2 → 59.8 |

- **Biggest gains:** scrolling, waiting, going back and clicking. These are the "what to do next" decisions.
- **Smallest gain:** typing. Copying text from the goal already worked before training.
- **Still weakest on High:** waiting for a screen that is still loading (63.7%) and going back (59.8%).

### 5.3 How our training differs from theirs

| | Generative GUI agents above | DMA-2B |
|---|---|---|
| Input | screenshot; history as text | screenshot **and accessibility element list**; previous actions with their effect ("screen changed" / "no change") |
| Output | the action written as text, often after a reasoning trace | **one forward pass**, a probability for every option |
| Click target | a point (x, y) on the image | **an element** of the list |
| Training | SFT on GUI trajectories, often followed by RL (rule rewards or online RL) | **SFT only**, one epoch, no RL, no reasoning traces |
| Training data | the step instruction or the goal per step | the **full** AndroidControl training split (13,594 episodes, 88,308 steps), rebuilt with: 34% of episodes goal-only (as in High); **local goals** of 1–4 consecutive instructions, each followed by a **"done" row**; steps that continue an instruction **repeated 3×** (116,139 rows) |

What is proven about which difference matters:
1. **The input and interface alone are not enough.** The untrained base model has the same input and the same
   questions and scores 59.8 / 40.2. Training adds 30.7 and 34.0 points (paired 95% intervals 29.4–32.1 and
   32.6–35.5).
2. **The training-data design matters.**
   - Our earlier recipe, a curated 40k-row subset without local goals, scored 89.3 / 69.7. The final recipe scores
     90.5 / 74.2: **+4.5 on High**.
   - The final recipe changed two things at once, the full split and the local goals with "done" rows. The ablation
     does not separate them.
3. **Removing "done" at test time adds 3.7 points on Low.** AndroidControl has no "done" action, so the model's
   "done" answer is replaced by its next-best action.
4. **Not separately measured:** whether choosing an element rather than a point, or the goal-only share, causes the
   gain by itself.

### 5.4 Why the comparison is approximate

The other rows come from their own papers, with their own prompts and scorers, and **different inputs**. They read the
screenshot and write the action as text; DMA-2B also reads the accessibility element list. We did not re-run them.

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
