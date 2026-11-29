# DMA-2B: single-pass action selection for Android

DMA-2B is a 2B **decision model** for phone control. At each step it reads the screen (screenshot plus accessibility
elements), the goal and, optionally, a step instruction, and answers typed questions in **one forward pass**: which
action, which element, which scroll direction, which app, which text span to type. It generates no tokens, so its
output cannot be malformed, every answer comes with a probability, and one decision costs one forward pass.

It is a fine-tune of [LiquidAI/d1-2B](https://huggingface.co/LiquidAI/d1-2B) on the full AndroidControl training
split. Weights: [huggingface.co/tuanhqv123/DMA-2B](https://huggingface.co/tuanhqv123/DMA-2B).
Paper: [`papers/latex/dma-2b-androidcontrol/main.pdf`](papers/latex/dma-2b-androidcontrol/main.pdf).

## Results

AndroidControl test split (8,444 steps), InfiGUI-R1 evaluation code. **Type**: the action type is right.
**Grounding**: for clicks with the right type, the click lands on the target element. **SR**: the whole step is right.
DMA-2B is scored in AndroidControl's own action space (no "done"). Other rows are the values their papers report;
"–" = not reported. The table lists every published GUI agent of up to 4B parameters, and every larger one that
scores lower than DMA-2B on AndroidControl-High.

| Model | Size | How it is trained | Low Type | Low Grounding | **Low SR** | High Type | High Grounding | **High SR** |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-VL-3B | 3B | general VLM, prompted | – | – | 59.3 | – | – | 38.9 |
| UI-R1-3B | 3B | RL | – | – | 66.4 | – | – | 45.4 |
| GUI-R1-3B | 3B | RL | – | – | 64.4 | 58.0 | 56.2 | 46.6 |
| MAI-UI-2B | 2B | SFT + online RL | – | – | – | – | – | 67.3 |
| OS-Atlas-4B (7,708 steps) | 4B | SFT | 91.9 | 83.8 | 80.6 | 84.7 | 73.8 | 67.5 |
| UI-TARS-2B | 2B | SFT | 98.1 | 87.3 | 89.3 | 81.2 | 78.4 | 68.9 |
| InfiGUI-R1-3B | 3B | SFT + RL | 96.0 | 93.2 | 92.1 | 82.7 | 74.4 | 71.1 |
| UI-Genie-3B | 3B | SFT, self-generated data | – | – | 93.8 | – | – | 72.9 |
| GUI-SAGE-3B | 3B | RL | – | – | 93.4 | – | – | 75.4 |
| *Larger models that score lower on High:* | | | | | | | | |
| Qwen2.5-VL-7B / -72B | 7B / 72B | general VLM, prompted | – | – | 62.5 / 93.7 | – | – | 47.1 / 67.4 |
| GUI-R1-7B | 7B | RL | – | – | 66.5 | 71.6 | 65.6 | 51.7 |
| Aguvis-7B / -72B (500 steps) | 7B / 72B | SFT | – | – | 80.5 / 84.4 | – | – | 61.5 / 66.4 |
| MAI-UI-8B | 8B | SFT + online RL | – | – | – | – | – | 69.1 |
| AgentCPM-GUI-8B | 8B | SFT + RL | 94.4 | – | 90.2 | 77.7 | – | 69.2 |
| OS-Atlas-7B (7,708 steps) | 7B | SFT | 93.6 | 88.0 | 85.2 | 85.2 | 78.5 | 71.2 |
| MobileRL-7B / -9B | 7B / 9B | SFT + online RL | – | – | 91.4 / 94.3 | – | – | 71.3 / 73.9 |
| UI-TARS-7B | 7B | SFT | 98.0 | 89.3 | 90.8 | 83.7 | 80.5 | 72.5 |
| GUI-Owl-7B | 7B | SFT + RL | – | – | – | – | – | 72.8 |
| d1-2B (base, not trained) | 2B | none | 80.0 | 76.9 | 59.8 | 63.6 | 63.1 | 40.2 |
| **DMA-2B** | **2B** | **SFT** | 96.8 | 91.2 | **90.5** | **87.0** | **80.4** | **74.2** |

- **High (goal only):**
  - DMA-2B is the best 2B model and scores higher than twelve larger models of 7B–72B.
  - It is second among all models of up to 4B (GUI-SAGE-3B, 75.4).
  - Its lead comes from deciding **what to do next**: Type 87.0, above every model listed and above UI-TARS-72B (85.2).
  - Its pointing (Grounding 80.4) matches the best 7B models.
- **Low (step instruction given):** InfiGUI-R1-3B, GUI-SAGE-3B and UI-Genie-3B are higher.
- **Models above DMA-2B on High:**
  - UI-Genie-7B is level (74.2).
  - UI-Venus-Navi-7B, GUI-SAGE-7B and six models of 30B or more are higher, up to 79.1.
  - Full table: appendix of the paper.
- **Three training seeds:** Low 90.7 ± 0.2, High 74.0 ± 0.4.
- **The comparison is approximate.** Other rows come from their papers, with their own prompts and scorers. They read
  the screenshot, while DMA-2B also reads the accessibility element list.

**Why this model, why 2B, how its training differs, and what a decision model cannot do:** see
[`docs/WHY-DMA-2B.md`](docs/WHY-DMA-2B.md).

On **AndroidControl-Curated** (arXiv 2510.18488: the same test steps, box-based grounding, rewritten tasks and extra
valid actions), scored with the authors' rules as we re-implemented them (`benchmarks/train/score_curated.py`). A
row-by-row comparison with the authors' own scoring functions gives the same verdict on every row:

| Model | Easy | Hard (Box) | Hard |
|---|---|---|---|
| InfiGUI-R1-3B *(reported)* | 87.2 | 67.6 | 70.7 |
| Qwen3-VL-235B *(reported)* | 74.5 | 71.7 | 76.5 |
| Magma-R1 *(reported)* | 88.0 | 69.1 | 75.3 |
| **DMA-2B** | **89.7** | **73.6** | **77.0** |

The reported models read the screenshot and a written history of step instructions; DMA-2B also reads the
accessibility element list and the previous actions of the demonstration.

- **Confidence:** on AndroidControl-High, a threshold on the action probability chosen on held-out episodes acts on
  80.5% of the steps with a mean error rate of 19.0% (target 20%).
- **Latency:** one decision is one forward pass. On 500 AndroidControl-High steps over HTTP it took 123 ms at the
  median (144 ms at the 95th percentile) on one RTX 4090.
- **Weights:** [tuanhqv123/DMA-2B](https://huggingface.co/tuanhqv123/DMA-2B). The branch `main` is the released model
  (seed 0); seeds 1 and 2 are on branches `seed1` and `seed2` (`revision="seed1"`).
- **Every prediction, score and training log:** dataset
  [tuanhqv123/DMA-2B-results](https://huggingface.co/datasets/tuanhqv123/DMA-2B-results).

## Using DMA-2B as a phone agent

[`integrations/mobile-use/`](integrations/mobile-use/) is a copy of
[MobileUse](https://github.com/MadeAgents/mobile-use) (MIT) with **DMAgent**:
- An LLM plans in ReAct style, with a reflection check before it finishes.
- DMA-2B chooses each action.
- Screen reading uses the accessibility tree, with OCR when the tree cannot be read.
- Pop-ups, errors and the notification shade are handled automatically.
- Sensitive or low-confidence actions wait for a person.
- A web dashboard shows the live screen and the timeline, and takes approvals.

Start it with [`docs/dma_quickstart.md`](integrations/mobile-use/docs/dma_quickstart.md). Architecture and results are in
[`docs/dma_agent.md`](integrations/mobile-use/docs/dma_agent.md).

On an Android 13 emulator, 20 tasks × 3 repeats, each checked on the device over ADB (settings, notes, contacts and
questions):

| Tasks | Completed | 95% CI |
|---|---|---|
| Held-out (8, never used to change the agent) | 24/24 | 86.2–100% |
| Tuned (12) | 36/36 | 90.4–100% |

A run took 6.7 steps and 41 s on average. The tasks are short, and no physical phone has been tested yet.

## Reproduce

Data (AndroidControl train split, rebuilt from the original release, test episodes excluded):

```bash
python3 benchmarks/train/build_ac_full_v2.py --raw <android_control tfrecords> --out ac_full.jsonl --split train
python3 benchmarks/train/build_exec_data.py benchmarks/train ac_full.jsonl data/compact_exec_v1.jsonl --seed 0
python3 benchmarks/train/upweight_exec.py --k 3 --extra-only data/compact_exec_v1.jsonl data/compact_execcont.jsonl
```

Training (one RTX 4090, about 16 h; base weights LiquidAI/d1-2B at revision cfe5760):

```bash
python3 benchmarks/train/train_d1.py --data data --init LiquidAI/d1-2B --contract v4 --track VA \
  --train-set exec_v1,execcont --epochs 1 --micro 1 --accum 16 --lr 1e-5 --warmup 30 \
  --freeze-embed --grad-ckpt --no-memory --seed 0 --save-every 500 --keep-ckpts --out runs/dma2b
```

Evaluation (AndroidControl-Low; drop `--instruction` for High) and scoring:

```bash
python3 benchmarks/train/eval_d1.py --ckpt runs/dma2b/ckpt_7000 --data actest --val --val-set actest_v4 \
  --track VA --instruction --exclude-actions terminate --tag low --out out
python3 benchmarks/train/score_actest.py --pred out/eval-low-VA-val.jsonl --test infigui_test.json --out out/perstep-low.jsonl
```

Paper numbers, tables and figures: `benchmarks/train/paper_ac_final.py`, then `tables/make_numbers.py`,
`tables/make_ac_table.py` and `figures/make_figures.py` in the paper folder; build with `tectonic main.tex`.
Result summaries: `benchmarks/results/2026-11-16-ac-noterm/`.

## Layout

```
benchmarks/train/   data builders, trainer, evaluation and scorers (with tests)
benchmarks/results/ result summaries
serving/            HTTP API for the model (one decision per request)
integrations/mobile-use/  MobileUse with DMAgent (LLM planner + DMA-2B), dashboard, scenario suite, tests
papers/latex/       the paper (LaTeX, figures, tables)
docs/, notes/       research notes and decision records
docs/presentations/ a short talk on the model (HTML slides)
```

## License

Code: see the repository license. Model weights: a fine-tune of LiquidAI/d1-2B under the LFM Open License v1.0
(see the model card).
