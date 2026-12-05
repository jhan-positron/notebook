---
name: report-investigation
description: Write or revise a technical investigation report using the Pyramid Principle. Lead with the conclusion or fix, explain the findings that support it, and provide an auditable evidence record.
---

# Write an investigation report

## Part 1 — Answer the question for domain experts

Fit this part within two US Letter pages (8.5 × 11 inches). Use less space when the finding is straightforward. End it with a horizontal rule labeled **End of part 1**, even if it ends on the first page. In paginated output, start part 2 on a fresh page.

### Open with the answer

Answer the investigation question in the first sentence. For a failure, name the symptom and where it occurred in that sentence. If the goal is a fix, lead with the change in behavior. State whether each fix is proposed, implemented, or verified when you introduce it. If the cause or fix is unknown, give the narrowest supported finding and identify what remains unresolved. Put uncertainty that could change the reader’s decision alongside the answer.

Briefly name the findings that explain why the answer follows. Put the most important one first unless another finding is needed to understand it. The answer itself can serve as the preview when one finding settles the question.

For each fix, explain the affected operation, the condition under which it fails, and how the change makes it behave correctly. Place a diagram of the corrected behavior directly below the opening, before the evidence sections. Show the decision, state transition, or interaction that makes the fix work.

### Explain each finding

Give each finding from the opening its own evidence heading, in the same order. State the finding in the heading so it makes sense on its own. For example, “A failed refresh discards the last valid cache entry” tells the reader what the test established.

When a finding rests on a measurement, give the decisive value and its unit in the opening or the heading. For a measured comparison, give both conditions’ values in the same units. Under the heading, show what led to the finding. Use only observations supported by the investigation. If a comparison that could change the finding is untested, identify it.

Call a fix **verified** only when a finding gives the check that tested the corrected behavior and its observed result. Use **implemented** for an applied fix awaiting that check and **proposed** for a fix awaiting implementation.

Use short phrases that name the actual action or condition in headings, prose, and diagram labels. Replace “cell G” with “retry with an empty cache” when that was the condition tested.

Use a diagram for each of the following checks present in the investigation. Place it under the finding it supports. One figure can cover several checks that share a setup.

| Check | What the diagram should show |
| --- | --- |
| Reproduce the failure | Trace the starting condition and trigger to the symptom. Mark where observed behavior first differs from expected behavior. |
| Narrow down the cause | Show the check that distinguished plausible causes. Label each branch with the observation that ruled a cause out or kept it under consideration. |
| Compare two conditions | Branch from the common setup. Name the changed condition on each branch and show both results using the same metric and units. |

### List the file edits for each fix

If the fix changes files, group the edits for that fix after the supporting findings. Give each repository-relative path, its action, and its specific edit. For example, “Update `src/cache/refresh.py` so a failed refresh keeps the last valid entry.”

### Check the overview

Read only the opening and the evidence headings. Could a domain expert who missed the original request identify the problem and where it occurred, the conclusion, why it follows, and what remains uncertain? Could they tell how large each measured effect was? If a diagram is the first place the reader learns a finding, put that finding in the heading.

## Part 2 — Provide the investigation record

Give an auditing agent enough detail to trace each part 1 finding to its source. For checks supporting a finding, identify it by its heading or a shared finding number. Record the other checks under **Other checks**, including those that ruled out an alternative or gave an inconclusive result.

For every check, record what was tried, under what conditions, and what it showed. Link to the relevant logs, test outputs, or other artifacts. Give the source for every numerical result in part 1, including the calculation for a derived value. Keep checks in time order when that helps the agent retrace the investigation. This part can run as long as the evidence requires.
