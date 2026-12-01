---
name: receipt-imitation-review
description: Guide user review of a new or revised ReceiptGen imitation. Ask how the user wants to iterate, show matched crops, and record which receipt components stay fixed or vary before visual approval.
---

# Receipt imitation review

Use this skill when creating or revising a receipt imitation. Read the
[receipt-layouts skill](../receipt-layouts/SKILL.md) for measurement, rendering,
and exact replay.

## Ask first

Before editing the renderer, ask whether the user wants to review and iterate
together until they approve a specific render, or wants the agent to prepare
a draft independently for review. If they already chose, use their choice.
Inspect the source and collect baseline evidence while waiting.

## Review and iterate

1. Show the supplied reference with a full candidate. Ask the user which parts
   should stay fixed, vary subtly, or vary broadly. Record their decisions
   in the review notes. Mark undecided details as open.
2. When evaluating a local change, keep the order and unrelated components
   fixed. Show matched crops at the same paper width, label the seed and
   changed settings, and include enough context to locate each crop on the
   full receipt. To review variation across orders, also show a mixed seed
   batch.
3. Share each meaningful revision with the user. Say what changed and ask
   about the next visual decision. Apply their feedback, regenerate the
   comparison, and repeat until they approve a specific candidate. If the
   user chose an independent draft, resolve routine choices and present one
   review packet with the major assumptions and the candidate.
4. Record decisions in the receipt PR, including the degree, bounds, frequency,
   and dependencies of each variation. Capture the approved candidate's
   replay inputs using the implementation skill. Keep draft and approved
   outputs distinct throughout the review.

Read the [fast-food examples](references/fast-food.md) for crop framing and
examples of fixed, subtle, and broad variation.
