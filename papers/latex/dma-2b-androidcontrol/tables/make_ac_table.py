#!/usr/bin/env python3
"""AndroidControl tables of the paper (2026-11-16): one row per model, step success rate only, no citations inside the
table (sources are cited in the text). Reported rows are copied from:
  InfiGUI-R1 Table 3 (arXiv 2504.14239): GPT-4o, OS-Atlas-4B, Aguvis-7B/72B, UI-TARS-2B, InfiGUI-R1-3B
  GUI-R1 Tables 2-3 (arXiv 2504.10458), shared zero-shot prompt: Qwen2.5-VL-3B/7B, UI-R1-3B, GUI-R1-3B/7B
  MobileRL Table 2 (arXiv 2509.18119): UI-TARS-7B/72B, MobileRL-7B/9B
  UI-Genie Table 2 (arXiv 2505.21496): UI-Genie-3B/7B/72B (MobileRL quotes 74.5 for UI-Genie-7B High; its own paper says 74.2)
Type and Grounding of the small-model table (tab_small_rows.tex): InfiGUI-R1 Table 3 (OS-Atlas-4B, UI-TARS-2B, InfiGUI-R1-3B,
GUI-R1-3B High), same rows and SR as above; the others report SR only.
  each model's own paper (outputs/2026-11-11-published-ac-aw-metrics.md): Qwen2.5-VL-72B (2502.13923 Tab. 9),
  MAI-UI (2512.22047 Tab. 7), OS-Atlas-7B (2410.23218 Tab. 5), AgentCPM-GUI-8B (2506.01391 Tab. 3), GUI-Owl
  (2508.15144 Tab. 6), UI-Venus-Navi (2508.10833 Tab. 11), GUI-SAGE (CVPR 2026 Tab. 2), OmegaUse (2601.20380 Tab. 6)
  Aguvis (dagger) was scored on 500 sampled steps (2412.04454 Tab. 3); OS-Atlas (double dagger) on 7,708 test steps
  (2410.23218 Tab. 9)
Our rows come from benchmarks/results/2026-11-16-ac-noterm/paper_numbers.json (benchmarks/train/paper_ac_final.py).
Writes tab_ac_rows.tex (comparison) and tab_ours_rows.tex (base vs ours in Type / Grounding / SR / episode SR)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
NUM = json.load(open(os.path.join(ROOT, "benchmarks/results/2026-11-16-ac-noterm/paper_numbers.json")))["standard"]
OURS_NAME = "\\ours{}"

GROUPS = [
    ("General vision-language models", [
        ("GPT-4o", "--", 19.4, 20.8), ("Qwen2.5-VL-3B", "3B", 59.3, 38.9), ("Qwen2.5-VL-7B", "7B", 62.5, 47.1),
        ("Qwen2.5-VL-72B", "72B", 93.7, 67.4)]),
    ("GUI agents, up to 4B", [
        ("UI-R1-3B", "3B", 66.4, 45.4), ("GUI-R1-3B", "3B", 64.4, 46.6), ("MAI-UI-2B", "2B", None, 67.3),
        ("OS-Atlas-4B$^{\\ddagger}$", "4B", 80.6, 67.5), ("UI-TARS-2B", "2B", 89.3, 68.9), ("InfiGUI-R1-3B", "3B", 92.1, 71.1),
        ("UI-Genie-3B", "3B", 93.8, 72.9), ("GUI-SAGE-3B", "3B", 93.4, 75.4)]),
    ("GUI agents, 7B to 9B", [
        ("GUI-R1-7B", "7B", 66.5, 51.7), ("Aguvis-7B$^{\\dagger}$", "7B", 80.5, 61.5), ("MAI-UI-8B", "8B", None, 69.1),
        ("AgentCPM-GUI-8B", "8B", 90.2, 69.2), ("OS-Atlas-7B$^{\\ddagger}$", "7B", 85.2, 71.2), ("MobileRL-7B", "7B", 91.4, 71.3),
        ("UI-TARS-7B", "7B", 90.8, 72.5), ("GUI-Owl-7B", "7B", None, 72.8), ("MobileRL-9B", "9B", 94.3, 73.9),
        ("UI-Genie-7B", "7B", 94.3, 74.2), ("UI-Venus-Navi-7B", "7B", 92.4, 76.1), ("GUI-SAGE-7B", "7B", 93.7, 76.8)]),
    ("GUI agents, 30B and above", [
        ("Aguvis-72B$^{\\dagger}$", "72B", 84.4, 66.4), ("UI-TARS-72B", "72B", 91.3, 74.7), ("MAI-UI-32B", "32B", None, 75.5),
        ("GUI-Owl-32B", "32B", None, 76.6), ("UI-Genie-72B", "72B", 94.8, 77.0), ("UI-Venus-Navi-72B", "72B", 92.9, 77.2),
        ("OmegaUse", "30B", None, 79.1)]),
]
OURS = [("d1-2B (base)", "2B", NUM["base_low"]["sr"], NUM["base_high"]["sr"], False),
        (OURS_NAME, "2B", NUM["ours_low"]["sr"], NUM["ours_high"]["sr"], True)]

allv = [(r[2], r[3]) for _, rs in GROUPS for r in rs] + [(r[2], r[3]) for r in OURS]
best = [max(v[c] for v in allv if v[c] is not None) for c in (0, 1)]


def cell(v, c):
    if v is None:
        return "--"
    s = f"{v:.1f}"
    return f"\\textbf{{{s}}}" if v == best[c] else s


lines = []
for title, rs in GROUPS:
    lines.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{title}}}}} \\\\")
    for name, size, lo, hi in rs:
        lines.append(f"\\quad {name} & {size} & yes & {cell(lo, 0)} & {cell(hi, 1)} \\\\")
    lines.append("\\addlinespace[2pt]")
lines.append("\\midrule")
lines.append("\\multicolumn{5}{@{}l}{\\textit{Decision model, one forward pass (this work)}} \\\\")
for name, size, lo, hi, ours in OURS:
    pre = "\\rowcolor{oursbg}" if ours else ""
    nm = f"\\textbf{{{name}}}" if ours else name
    lines.append(f"{pre}\\quad {nm} & {size} & no & {cell(lo, 0)} & {cell(hi, 1)} \\\\")
open(os.path.join(HERE, "tab_ac_rows.tex"), "w").write("\n".join(lines) + "\n")

det = []
for key, name in (("base", "d1-2B (base)"), ("ours", f"\\textbf{{{OURS_NAME}}}")):
    lo, hi = NUM[f"{key}_low"], NUM[f"{key}_high"]
    pre = "\\rowcolor{oursbg}" if key == "ours" else ""
    det.append(pre + f"{name} & {lo['type']:.1f} & {lo['grounding']:.1f} & {lo['sr']:.1f} & {lo['episode_sr']:.1f} & "
               f"{hi['type']:.1f} & {hi['grounding']:.1f} & {hi['sr']:.1f} & {hi['episode_sr']:.1f} \\\\")
open(os.path.join(HERE, "tab_ours_rows.tex"), "w").write("\n".join(det) + "\n")
# Table 2 of the paper: every GUI agent of up to 4B, then every larger model whose reported AndroidControl-High SR is below
# DMA-2B's, with how each is trained and, where a source reports them, Type and Grounding.
# Type / Grounding sources: InfiGUI-R1 Table 3 (OS-Atlas-4B, UI-TARS-2B, InfiGUI-R1-3B, GUI-R1-3B/7B High);
# UI-TARS Table (paper arXiv 2501.12326, also on its model cards; UI-TARS-7B, OS-Atlas-7B); AgentCPM-GUI Table 3 (type
# match "TM" of AgentCPM-GUI-8B). (name, size, training, low (type, grounding, sr), high (type, grounding, sr)).
SMALL = [
    ("Qwen2.5-VL-3B", "3B", "general VLM, prompted", (None, None, 59.3), (None, None, 38.9)),
    ("UI-R1-3B", "3B", "RL", (None, None, 66.4), (None, None, 45.4)),
    ("GUI-R1-3B", "3B", "RL", (None, None, 64.4), (58.0, 56.2, 46.6)),
    ("MAI-UI-2B", "2B", "SFT + online RL", (None, None, None), (None, None, 67.3)),
    ("OS-Atlas-4B$^{\\ddagger}$", "4B", "SFT", (91.9, 83.8, 80.6), (84.7, 73.8, 67.5)),
    ("UI-TARS-2B", "2B", "SFT", (98.1, 87.3, 89.3), (81.2, 78.4, 68.9)),
    ("InfiGUI-R1-3B", "3B", "SFT + RL", (96.0, 93.2, 92.1), (82.7, 74.4, 71.1)),
    ("UI-Genie-3B", "3B", "SFT, self-generated data", (None, None, 93.8), (None, None, 72.9)),
    ("GUI-SAGE-3B", "3B", "RL", (None, None, 93.4), (None, None, 75.4)),
]
LARGER = [
    ("Qwen2.5-VL-7B", "7B", "general VLM, prompted", (None, None, 62.5), (None, None, 47.1)),
    ("GUI-R1-7B", "7B", "RL", (None, None, 66.5), (71.6, 65.6, 51.7)),
    ("Aguvis-7B$^{\\dagger}$", "7B", "SFT", (None, None, 80.5), (None, None, 61.5)),
    ("Aguvis-72B$^{\\dagger}$", "72B", "SFT", (None, None, 84.4), (None, None, 66.4)),
    ("Qwen2.5-VL-72B", "72B", "general VLM, prompted", (None, None, 93.7), (None, None, 67.4)),
    ("MAI-UI-8B", "8B", "SFT + online RL", (None, None, None), (None, None, 69.1)),
    ("AgentCPM-GUI-8B", "8B", "SFT + RL", (94.4, None, 90.2), (77.7, None, 69.2)),
    ("OS-Atlas-7B$^{\\ddagger}$", "7B", "SFT", (93.6, 88.0, 85.2), (85.2, 78.5, 71.2)),
    ("MobileRL-7B", "7B", "SFT + online RL", (None, None, 91.4), (None, None, 71.3)),
    ("UI-TARS-7B", "7B", "SFT", (98.0, 89.3, 90.8), (83.7, 80.5, 72.5)),
    ("GUI-Owl-7B", "7B", "SFT + RL", (None, None, None), (None, None, 72.8)),
    ("MobileRL-9B", "9B", "SFT + online RL", (None, None, 94.3), (None, None, 73.9)),
]
assert all(h[2] < NUM["ours_high"]["sr"] for *_, h in LARGER)
f1 = lambda v: "--" if v is None else f"{v:.1f}"  # noqa: E731
small = []
for title, rows in (("Generative GUI agents of up to 4B (screenshot in, action written as text)", SMALL),
                    ("Larger generative agents with a lower AndroidControl-High SR than \\ours{}", LARGER)):
    small.append(f"\\multicolumn{{9}}{{@{{}}l}}{{\\textit{{{title}}}}} \\\\")
    for name, size, how, lo, hi in rows:
        small.append(f"\\quad {name} & {size} & {how} & " + " & ".join(f1(v) for v in lo + hi) + " \\\\")
    small.append("\\addlinespace[2pt]")
small.append("\\midrule")
small.append("\\multicolumn{9}{@{}l}{\\textit{Decision models, one forward pass (screenshot and element list in)}} \\\\")
for key, name, how in (("base", "d1-2B (base)", "none"), ("ours", f"\\textbf{{{OURS_NAME}}}", "SFT (ours)")):
    lo, hi = NUM[f"{key}_low"], NUM[f"{key}_high"]
    pre = "\\rowcolor{oursbg}" if key == "ours" else ""
    small.append(pre + f"\\quad {name} & 2B & {how} & {lo['type']:.1f} & {lo['grounding']:.1f} & {lo['sr']:.1f} & "
                 f"{hi['type']:.1f} & {hi['grounding']:.1f} & {hi['sr']:.1f} \\\\")
open(os.path.join(HERE, "tab_small_rows.tex"), "w").write("\n".join(small) + "\n")
print("\n".join(lines + det + small))
