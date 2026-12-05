---
name: check-precedent-before-asking
description: "jhan 2026-11-30: before drafting questions to a colleague about a machine or a process, search the records and the earlier thread with that person for how the sister machine (delphi-3bda) handled it; ask only what is new, and state the effect on their work explicitly"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 8e1c53a7-9a50-48a0-aebb-a32868ade4b3
  modified: 2026-11-30T23:46:56.658Z
---

On 2026-11-30 I drafted four questions for Rhys about the use of andoria-b1a3. jhan cut three of them and sharpened the fourth:

- Stop time before the nightly: "This is how we were using delphi-3bda, no need to ask again".
- Stopping the engines: "How did we do it when we used delphi-3bda?" The records had the answer: Rhys's message of 2026-09-15 in the same direct message thread, and our recipe in `intel-AMX/exec/lib-guard.sh`.
- Other users: "Nobody else".
- The counter setting (`kernel.perf_event_paranoid`): "So setting it to 1 has no perf impact to CI? Please make it explicit". My draft had only said that the setting "only decides who may open counters".

**Why:** jhan did not state the reason. My reading: a question that the colleague answered before costs their time, and a request that changes their machine must say plainly what it does to their work.

**How to apply:**
- Before a draft to a colleague: search my memory, the run records and the Slack thread with that person for an earlier answer or an agreed practice on the sister machine. The practice on delphi-3bda is the default for another nightly machine.
- Keep only the points that are new on this machine.
- For a request that changes a shared machine: one explicit sentence on the effect on the owner's work, with the proof ready (source, record), and "not measured" when it is not.
- Related: [[andoria-b1a3-access-facts]], [[review-replies-keep-simple]], [[no-slack-posts-without-explicit-ask]].
