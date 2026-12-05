---
name: report-investigation
description: Write or revise a technical investigation report using the Pyramid Principle. Lead with the conclusion or fix, explain the findings that support it, and provide an auditable evidence record.
---

# Write an investigation report

## Part 1 — Answer the question for domain experts

Fit this part within two US Letter pages (8.5 × 11 inches). Use less space when the finding is straightforward.

### Open with the answer

Answer the investigation question in the first sentence. If the goal is a fix, lead with the change in behavior and say whether the fix is proposed, implemented, or verified. If the cause or fix is unknown, state the narrowest supported finding. Put any uncertainty that could change the reader’s decision alongside the answer.

Give the few findings that explain why the answer follows. Put the most important one first unless another finding is needed to understand it. A single decisive finding is enough.

### Explain each finding

Make each evidence heading a finding the reader can understand on its own. For example, “A failed refresh discards the last valid cache entry” tells the reader what the test established. Under the heading, give the observation that supports it. If an untested comparison limits the claim, say which comparison is missing.

Use a diagram for each of the following checks present in the investigation. Place it under the finding it supports. One figure can cover several checks that share a setup. Use short labels that name the actual condition, such as “retry with an empty cache.”

| Check | What the diagram should show |
| --- | --- |
| Reproduce the failure | Trace the starting condition and trigger to the symptom. Mark where observed behavior first differs from expected behavior. |
| Narrow down the cause | Show the check that distinguished plausible causes. Label each branch with the observation that ruled a cause out or kept it under consideration. |
| Compare two conditions | Branch from the common setup. Name the changed condition on each branch and show both results using the same metric and units. |

### Describe the fix when applicable

After the supporting findings, keep the implementation details for each fix together. Name the affected operation and failure condition. Diagram the decision, state transition, or interaction that produces the corrected behavior. Give the repository-relative path of each file to add, update, or delete. Pair each path with its specific edit.

### Check the overview

Read the opening and the evidence headings on their own. A domain expert should be able to explain the conclusion, why it follows, and what remains uncertain. If a diagram is the first place the reader learns a finding, put that finding in the heading.

End part 1 with a horizontal rule labeled **End of part 1**. In paginated output, start part 2 on a fresh page.

## Part 2 — Provide the investigation record

Give an auditing agent enough detail to trace each finding to its source. Record what was tried, under what conditions, and what each check showed. Link each finding to its logs, test outputs, or other artifacts. Preserve the order of checks when it explains how the investigation narrowed the cause. This part can run as long as the evidence requires.
