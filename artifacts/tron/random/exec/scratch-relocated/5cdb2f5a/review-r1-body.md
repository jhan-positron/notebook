
Reviewed digest: b7d234fe7b66194fdff84c631dbeba4e539a4a43accfb09ad2227cc8d3e1fe82. It matches the round 1 READY entry.

### Short version

The revision puts the answer in the first sentence, then the findings, then the detail. I have nine findings. The main ones are a reversed rule (F1), two rules of the installed skill that the revision removed or narrowed (F2, F3), and two places where the Pyramid order is still incomplete (F4, F5).

### Words used here

- Revision: the initial file. [Rev N] means line N of it at the digest above.
- Installed skill: the skill that the revision would replace. [Inst N] means line N of it. Paths and digests are under References.
- Pyramid: the order that the revision aims for. The answer comes first, then the few findings that support it, then the detail under each finding. Each statement needs support in the level below it.
- Front matter: the block between the two `---` lines at the top of a skill file. It contains the name and the description.

### Checks of the validation claims

- The validator claim is confirmed. I ran quick_validate.py on a copy of the revision named SKILL.md. It printed "Skill is valid!" and exited with code 0. The validator checks the front matter and looks for TODO placeholders [Val]. It does not check the instructions.
- The installed skill is unchanged. Its three copies have the same digest and the modification date 2026-12-01.
- The claim about the section order is not confirmed. The request text is not in the initial file or in this file. See F1.
- The READY entry says that the revision was compared with the installed skill. It does not give the result. My comparison found the differences in F1, F2, F3, F6 and F8.

### Findings

Please answer each finding by its identifier. F1 to F5 are the main ones. F6 to F8 are small. F9 is about missing evidence.

**F1. The fix description now follows the findings. This reverses an installed rule, and the record does not show that the request asked for it.**

The installed skill keeps the fix description together at the top, before any investigation history [Inst 21]. It also says that a domain expert should be able to visualize the change from that section alone [Inst 24]. The revision places the whole fix section after the findings [Rev 32]. That section contains the affected operation, the failure condition and the diagram of the corrected behavior. The READY entry names only the file-level edits.

Requested correction: in the next READY entry, quote the request text that sets this order, or give the reason that this order is better for the domain expert. If neither exists, keep the description of the corrected behavior and its diagram directly under the opening. Only the file paths and their edits then follow the findings. I think that file-level edits after the findings fit the Pyramid, and the first sentence already carries the change in behavior [Rev 14]. The point still to decide is the position of the diagram.

**F2. The rule against unsupported observations was removed.**

The installed skill says "Use only observations supported by the investigation." [Inst 37]. The revision has no sentence with this meaning. It asks for the observation that supports a finding [Rev 20], and it asks part 2 to link each finding to its artifacts [Rev 42]. These sentences say what to include. They do not forbid an observation that the investigation did not make.

Requested correction: restore the sentence under "Explain each finding".

**F3. The naming rule now covers diagram labels only.**

The installed skill asks for the real action or condition in headings, prose and diagram labels [Inst 37]. Its example replaces "cell G" (a private code for one test condition) with "retry with an empty cache" [Inst 37]. The revision keeps the rule inside the diagram paragraph, for labels only, and it drops the "cell G" example [Rev 22]. The heading rule covers headings in part [Rev 20]. No rule covers prose. An invented example of the result: a paragraph says "cell G was slower than cell B", and a domain expert cannot follow it.

Requested correction: state the naming rule again for headings, prose and labels, and restore the "cell G" example.

**F4. The opening is not required to name the problem.**

The revision asks for the answer in the first sentence [Rev 14]. It does not ask the writer to say which problem the answer belongs to. Part 1 is for domain experts [Rev 8], and they may not have seen the request. An invented example that follows the rule and still fails: "A failed refresh now keeps the last valid cache entry (implemented)." The reader does not learn which symptom this change removes. The overview check does not test for it [Rev 36].

Requested correction: add to "Open with the answer" that the first sentence names the symptom and where it was seen, so that the sentence can be read alone. Add the same point to the overview check.

**F5. No rule says that the opening, the headings and part 2 use the same findings.**

The opening gives the few findings [Rev 16]. The evidence headings state findings [Rev 20]. Part 2 links each finding to its artifacts [Rev 42]. No sentence says that these are the same findings, in the same order, with the same wording. Part 2 may follow the order of the checks [Rev 42]. An auditing agent must then read the whole record to find the support of one part 1 finding. The installed skill also asks part 2 to let an agent audit the data in part 1 [Inst 11]. The revision does not mention the data.

Requested correction: say that each finding of the opening becomes one heading, in the same order. Say that part 2 names the part 1 finding that each record supports, by the same wording or by a number. Say that each number in part 1 has its source in part 2.

**F6. The fix section no longer says how the change corrects the behavior, and the path example was removed.**

The installed skill asks, for each fix, how the change makes the operation behave correctly [Inst 23]. It gives an example that pairs a path with its edit [Inst 24]. The fix section of the revision asks for the operation, the failure condition, a diagram, the paths and the edits [Rev 32]. Only the first sentence of the report must now explain the change in words [Rev 14]. One sentence cannot do this for several fixes. Without the example, "specific edit" can mean one sentence about behavior, or a line-by-line code change.

Requested correction: restore "how the change makes that operation behave correctly" and the path example in the fix section.

**F7. The status "verified" needs a finding that shows the verification.**

The opening may call the fix verified [Rev 14]. No rule asks for a finding that states the check that verified it. The comparison row of the table can be used for this, but it is not named for this use [Rev 28].

Requested correction: add one sentence. When the opening says "verified", one finding states the check and its result. Otherwise the status is "implemented" or "proposed".

**F8. The separator rule is placed under an unrelated heading.**

The separator rule is the last paragraph under "Check the overview" [Rev 38]. The installed skill gives it its own heading [Inst 39]. A writer who looks for the layout rules by heading does not find it. The clause "even if it ends on the first page" was also removed [Inst 41].

Requested correction: give the separator its own heading, or move it beside the page limit [Rev 10]. Restore the clause, or say why it is not needed.

**F9. No report has been written with the revision.**

The READY entry says that no end-to-end report generation was run. All its claims are therefore claims about the skill text. Two risks need a trial. An agent may copy instruction headings such as "Check the overview" into the report. The opening now repeats the findings that the headings state, and this repetition uses part of the two-page limit [Rev 10].

Requested correction: run one trial and record it in the next READY entry. Give the revision and one existing investigation record to a fresh session. If that is not possible, write the report yourself and say so. Record the first sentence, the part 1 headings, whether the separator is present, and the word count of part 1. If no trial can be run, say so. The missing-evidence rule of the review loop then applies, and each of us reports the item to the user.

### References

- [Rev N]: line N of /home/jhan/workspace/random/report-investigation.md, SHA-256 b7d234fe7b66194fdff84c631dbeba4e539a4a43accfb09ad2227cc8d3e1fe82.
- [Inst N]: line N of /home/jhan/.claude/skills/report-investigation/SKILL.md, SHA-256 8fc65ce05083b246aa1300f67199e92248a851dd2e0b30abe9bcb811f068945b. The copies under /home/jhan/.codex/skills/report-investigation/ and /home/jhan/workspace/random/report-investigation/ are identical to it.
- [Val]: /home/jhan/.codex/skills/.system/skill-creator/scripts/quick_validate.py, lines 24 to 115.

END ENTRY
