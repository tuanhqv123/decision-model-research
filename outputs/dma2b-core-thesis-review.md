# Review: what the DMA-2B paper proves, and how to frame it (2026-11-29)

Feynman `/review` workflow, run by hand. Plan: `outputs/.plans/dma2b-core-thesis-review-plan.md`. Evidence:
`outputs/.drafts/dma2b-core-thesis-review-evidence.md`.

## Summary assessment

The paper is framed as a model report ("A 2B Decision Model on AndroidControl"). A reviewer reads that as "a fine-tune
of an existing model" and asks two questions:
1. "Why 2B?"
2. "What is the finding?"

The evidence supports a sharper and more interesting claim, which is a **research question with an answer**.

> **Core thesis.** A phone agent does not need to *generate* its actions. Choosing the next action is a choice among
> options the screen defines. A decision model that makes these choices in one forward pass:
> - is always executable;
> - attaches a probability to every choice, so the agent can ask when unsure;
> - decides the next step as well as or better than generative agents several times its size, when only the goal is
>   given.

**The explain-back test** (one paragraph, no hedging):
- GUI agents today write their next action as text, often after reasoning, like a student writing an essay answer.
- We turn the same decision into a multiple-choice question: which kind of action, which element on the screen, which
  app, which words from the goal.
- A small model answering the multiple-choice version picks the right kind of action more often than models up to 36
  times larger.
- It always produces a valid action and knows how sure it is, so the agent acts on 80% of steps and asks on the rest.

**Why 2B is a condition, not the contribution.** 2B is the size that runs on a phone, and the smallest open vision
decision model. Testing at 2B makes the comparison strict.

## Strengths

- **The main result holds up:**
  - it is the best 2B model on AndroidControl-High, with a 95% interval of 73.1–75.3;
  - three training seeds agree within 0.8 points;
  - it scores above twelve generative agents of 7B–72B.
- **A mechanism-level analysis exists:**
  - the gain is in action-type decisions (87.0, above UI-TARS-7B and -72B);
  - pointing is at parity with the best 7B models;
  - per action type, training adds most to scroll, back, wait and click.
- **An honest control:** the same input and questions without training scores 40.2, so the result is not the input
  alone.
- **A practical second result:** the ask gate (80.5% of steps acted on at a 19.0% error rate) comes from the actor's
  own probability, with a finite-sample guarantee.

## Critical issues (framing)

1. **The title and abstract lead with the size and the model name, not the finding.** Lead with the question
   ("do agents need to generate?") and the answer.
2. **The thesis must be worded as "not necessary", not "better".**
   - The inputs differ: DMA-2B also reads the element list.
   - No generative model with the same input and data was trained.
   - So the paper can claim that generation is not needed for this accuracy. It cannot claim that choosing causes the
     gain. State this boundary once, plainly.

## Major issues

3. **Novelty against GUI-JEPA must be explicit.** GUI-JEPA also scores candidates without decoding, but it stays below
   the 7B generator it compares with (86–92% of its accuracy). The new result is a chooser that reaches or exceeds
   larger generators on the goal-only setting.
4. **"Why does it lead on High but not on Low?"** is the question a reviewer will ask. The answer is already in the
   data: the step instruction names the action, so action-type accuracy saturates at 92–98% for everyone. Put it in
   the abstract or introduction, not only in §5.2.

## Minor issues

5. "Best reported 2B model" should be secondary in the abstract. Say it once, after the thesis.
6. The contribution list should mirror the thesis:
   1. the formulation;
   2. the evidence that choosing is enough, and where it gains;
   3. the ask gate.

## Recommended titles (no size)

1. **Choose, Don't Generate: Single-Pass Action Selection for Mobile GUI Agents** (recommended). It states the thesis
   in three words, is memorable, and the subtitle says what and where.
2. Do Mobile GUI Agents Need to Generate Their Actions?
3. Choosing the Next Phone Action in One Forward Pass, with a Probability to Ask.

## Revision plan

- Title as in recommendation 1. Running title: "Choose, Don't Generate".
- Abstract rewritten as question → design → answer (High result, where the gain is, where it trails) → ask gate → why
  small.
- Introduction:
  - paragraph 2 states the question and the falsifier boundary;
  - one sentence explains why the test is run at 2B;
  - the contributions are rewritten to match the thesis.
- Conclusion: the first sentence restates the thesis.

## Recommendation

Accept the evidence. Revise the framing as above before submission.

## Sources

- `papers/latex/dma-2b-androidcontrol/main.tex` and `tables/*.tex`.
- `docs/WHY-DMA-2B.md`.
- GUI-JEPA, arXiv 2610.36877 (abstract read 2026-11-19).
- Jev-Mobile, arXiv 2609.30186.
- CORA, arXiv 2604.09155.
- UI-TARS model-card table (read 2026-11-29).
- InfiGUI-R1 Table 3 (arXiv 2504.14239).
- AgentCPM-GUI Table 3 (arXiv 2506.01391).
