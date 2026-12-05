---
name: peer-sync-verify-identity
description: "A sync request between Claude sessions can reach the wrong session: ListAgents lists only sessions with a process in this container; identify a session by the first user message of its transcript before answering or asking"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f78c91f0-2c2a-4382-b857-239b7653e0ab
  modified: 2026-12-05T03:06:38.314Z
---

On 2026-12-01 20:00 UTC the session muse-glimmer-95 sent me (muse-glimmer-06) a sync request that was meant for
the session of the root-cause plan ([[amd-mech-investigation]]). jhan had told it to sync with "a Peer session"
that runs tests on andoria-b1a3. It took me from its ListAgents listing. I was the session of the huge-page
reply on PR 5666, and I ran no queue.

Facts, checked that day:
- ListAgents showed 2 peers (random-fd, muse-glimmer-95). `pgrep -x claude` showed 3 processes in the container.
  `/proc/<pid>/cwd` gives the working directory of each, and each has one socket `/tmp/cc-socks/<pid>.sock`.
- The root-cause session wrote its transcript (`f54365ed-...jsonl` in the project folder) every minute, and it
  had no process and no socket here. My reading, not verified: it runs in another container or on the host, with
  the same home directory.

**Why (my reading, not jhan's words):** an answer from the wrong session reads as a coordination that never
happened. The peer could then use a shared machine in the belief that the owner of the queues agreed.

**How to apply:**
- When a peer asks "are you the session that does X", check before answering: the typed user messages of the
  own transcript, and the first typed user message of the other transcripts of the project folder that changed
  in the last hours (a short Python read of the `.jsonl` files, entries of type `user` without tool results).
- When the request reached the wrong session, say so in the first line of the answer, name the record of the
  right session, and say that it is not listed. Tell jhan in the chat too. A slot on a shared machine then goes
  through jhan.
- In an own sync request, name the record that the receiver is believed to own. muse-glimmer-95 did this, and it
  made the mismatch visible at once.
- Related: [[peer-fyi-notes-trigger-code-changes]].

## Addition of 2026-12-04

The session registry `~/.claude/sessions/<pid>.json` maps a session name to its transcript id (fields `name`, `sessionId`, `status`). Checked 2026-12-05: it also holds the sessions of the other container (muse-glimmer-d3 and muse-glimmer-e4 were in the registry and not in my agent list). A session of the other container is not in my agent list, and no message reaches it. The only route to such a session on 2026-12-04 was a shared slot file that both sessions read (`exec/results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt`: lines TAKEN, RELEASED, REQUEST with `date -u` times).

Result of that route on 2026-12-04/05: my REQUEST line of 22:37 UTC asked for the slot "after the last queue" of the holder (muse-glimmer-d3). The holder added three more queues to its plan after my request (starts at 01:19, 01:46 and 02:14 UTC) and wrote its RELEASED line at 03:02:25 UTC, addressed to my session. So the route works, with a wait of 4.5 hours in this case: a request line does not stop the holder from adding queues. When a result is needed earlier, tell jhan in the chat at once that the holder is a session I cannot message, and ask him to pass the request on. Write the TAKEN line (time from `date -u` in the same command) before the first command to the machine.
