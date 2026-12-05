---
name: report-investigation
description: Write or revise a technical investigation report when readers need the conclusion first, a concrete fix when applicable, and compact diagrams of the evidence.
---

# Present an investigation report

The report has two parts.

- The first part gives domain experts a quick overview of the conclusion, the key evidence, and how the investigation narrowed down the cause.
- The second part provides the records, evidence, and detailed steps that AI agents can audit the findings and data in the first part.

## First part

Fit the first part within two US Letter pages (8.5 × 11 inches). Use less space when the finding is straightforward.

### Lead with the conclusion

Answer the investigation question in the beginning. If the goal is to fix a problem, lead with the change. Say whether the fix is proposed, implemented, or verified. If the fix is still unknown, open with the narrowest supported finding and identify what remains unresolved.

Keep the fix description together at the top, before any investigation history.

- For each fix, identify the affected operation, the condition under which it fails, and how the change makes that operation behave correctly.
- Give the repository-relative path of each file to add, update, or delete. Pair each path with its action and specific edit. For example, “Update `src/cache/refresh.py` so a failed refresh keeps the last valid entry.” A domain expert should be able to visualize the change from this section alone.
- Include one or more diagrams of the corrected behavior. Show the decision, state transition, or interaction that makes the fix work. Reserve experiments and observations for the evidence section.

### Show the evidence

Choose the observations that explain how the investigation reached its conclusion. Use a diagram for each of the following parts present in the investigation. A single figure can cover several parts when they share a setup.

| Part | What the diagram should show |
| --- | --- |
| Reproduce the problem | Trace the starting condition and triggering action to the observed symptom. Mark where the result diverges from the expected behavior. |
| Narrow down the cause | Show the check that distinguished plausible causes. Label its branches with the observations that ruled a cause out or kept it under consideration. |
| Compare two conditions (A/B test) | Branch from the common setup. Name the changed condition on each branch and place its observed result beside it. Use the same metric and units for both results. |

Use short phrases that name the action or condition in headings, prose, and diagram labels. Replace “cell G” with “retry with an empty cache.” Label comparison branches “reuse cached entry” and “reload entry” when those are the actual conditions. Use only observations supported by the investigation. Identify a missing comparison as untested if it limits the conclusion.

### Separator between the two parts

End the first part with a horizontal rule labeled **End of part 1**, even if it ends on the first page. In paginated output, start part 2 on a fresh page.

## Second part

Write the investigation record for AI agents auditing the work. Record what was tried, under what conditions, and what each check showed. Link to the relevant logs, test outputs, or other artifacts so an agent can trace each finding to its source. The record can run as long as the evidence requires.
