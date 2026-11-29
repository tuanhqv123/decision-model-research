# Review plan: DMA-2B paper, core thesis and framing (2026-11-29)

- **Artifact:** `papers/latex/dma-2b-androidcontrol/main.tex` (local LaTeX) with its generated tables
  (`tables/*.tex`) and `docs/WHY-DMA-2B.md`. Run by hand, following the Feynman `/review` workflow; the CLI was not used.
- **Question:** the operator says the current title, which leads with "2B", reads oddly, and a reviewer will ask "why 2B?".
  The review must answer three things:
  1. What is the one core claim this work proves, and why does it use a decision model?
  2. Which framing and title would let a conference reviewer accept it?
  3. What must change in the abstract and introduction?
- **Criteria:**
  - novelty against the closest prior work (GUI-JEPA, Jev-Mobile, CORA);
  - validity of each claim against the measured numbers;
  - confounds (inputs, reported vs re-run numbers, teacher forcing);
  - what would falsify the claim;
  - writing (does the title state the finding?).
- **Verification checks:**
  - every number used in the thesis is traced to the paper's generated macros or tables;
  - the novelty statements are traced to what the related papers report (read 2026-11-19 and 2026-11-29).
