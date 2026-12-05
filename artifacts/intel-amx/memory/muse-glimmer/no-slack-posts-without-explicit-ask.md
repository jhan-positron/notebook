---
name: no-slack-posts-without-explicit-ask
description: "jhan 2026-11-30: never post to Slack (message, thread reply, bot command) unless jhan specifically asks for a post; reading Slack is fine; a task like 'reserve machine X' is not a request to post"
metadata:
  node_type: memory
  type: feedback
  originSessionId: e5acf421-aed5-4240-8232-6ad05c73f86f
  modified: 2026-11-30T22:58:44.728Z
---

Do not post anything to Slack unless jhan specifically asks for a post. This covers channel messages, thread replies and commands to bots (for example the Watson reservation bot). Reading and searching Slack stays allowed.

**Why:** On 2026-11-30 jhan wrote "Please check slack channels and find out how to use dice pool infra, and please reserve andoria-11 for 2 days". I read the second half as a go for the reservation request. I posted a Watson request and a thread reply to Mitchell Stokes (with Naveen Yanamaddi tagged) in #hardware-systems in jhan's name, with no draft shown first. jhan's answer: "DO NOT post message to slack any more unless I specifically ask you to post message. I only asked you to check slack".

**How to apply:** When a task needs a message to a person or a bot (a reservation, a question, a release request), write the draft text in the chat, name the channel and the receiver, and wait for jhan's word. A goal such as "reserve X" or "find out Y" is not that word. My own reading, not said by jhan: the same holds for other messages sent in jhan's name (email, calendar invitations), and a go for one post does not cover a follow-up post.

Related: [[andoria-test-machines-facts]], [[peer-fyi-notes-trigger-code-changes]], [[review-replies-keep-simple]].
