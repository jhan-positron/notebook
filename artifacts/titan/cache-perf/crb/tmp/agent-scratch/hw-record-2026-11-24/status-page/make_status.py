#!/usr/bin/env python3
"""Build status/status.html for the hardware-record session of 2026-11-24 to 2026-11-26.

usage: python3 -I make_status.py [--out FILE] [--now "YYYY-MM-DD HH:MM"]

What it does:
- It reads the record of the Claude Code session (a jsonl file, one entry per line).
- It takes the user's prompts and the final replies by line number. It stops with an
  error when a line does not hold the expected text.
- It converts each reply from Markdown to HTML with pandoc.
- It adds the state of each point of a reply. These notes (EXCHANGES below) are written
  by hand from the files that the references of the page name.
- It writes one HTML page with a light background.

The page is rebuilt from scratch at each run. Edit the notes here, not the HTML.
"""
import argparse
import datetime
import html
import json
import pathlib
import re
import subprocess
import sys

REC = pathlib.Path(
    "/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb-new-test-kernel/"
    "9b54dcc5-d417-461d-9dcc-1710acea784e.jsonl"
)
OUT = pathlib.Path("/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/status.html")
HERE = pathlib.Path(__file__).resolve()
UTC = datetime.timezone.utc
PST = datetime.timezone(datetime.timedelta(hours=-8), "PST")

esc = html.escape


def die(msg):
    sys.exit(f"make_status.py: {msg}")


# ---------------------------------------------------------------- the session record

def load_entries(wanted):
    """Return {line number: (type, time, text)} for the wanted 1-based lines."""
    got = {}
    with REC.open(encoding="utf-8") as fh:
        for n, raw in enumerate(fh, 1):
            if n not in wanted:
                continue
            e = json.loads(raw)
            content = (e.get("message") or {}).get("content")
            if isinstance(content, str):
                texts = [content]
            else:
                texts = [b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]
            when = datetime.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))
            got[n] = (e.get("type"), when, "\n\n".join(texts))
    missing = sorted(set(wanted) - set(got))
    if missing:
        die(f"lines {missing} are not in {REC}")
    return got


def stamp(when, seconds=False):
    fmt = "%Y-%m-%d %H:%M:%S" if seconds else "%Y-%m-%d %H:%M"
    return f"{when.astimezone(UTC).strftime(fmt)} UTC ({when.astimezone(PST).strftime(fmt)} PST)"


def span(a, b):
    """Length of the time from a to b in plain words."""
    s = int(round((b - a).total_seconds()))
    h, rest = divmod(s, 3600)
    m, sec = divmod(rest, 60)
    parts = []
    if h:
        parts.append(f"{h} h")
    if m:
        parts.append(f"{m} min")
    if sec or not parts:
        parts.append(f"{sec} s")
    return " ".join(parts)


PASTE = re.compile(r'```\s*<pasted_content id="[^"]*">\n(.*?)\n</pasted_content id="[^"]*">\s*```\n?', re.S)


def prompt_html(text):
    """The prompt as the user wrote it. Pasted text gets its own box."""
    out, pos = [], 0
    for m in PASTE.finditer(text):
        before = text[pos:m.start()].strip("\n")
        if before:
            out.append(f'<pre class="pt">{esc(before)}</pre>')
        out.append(f'<div class="paste"><div class="pcap">Text that you pasted</div><pre>{esc(m.group(1))}</pre></div>')
        pos = m.end()
    rest = text[pos:].strip("\n")
    if rest:
        out.append(f'<pre class="pt">{esc(rest)}</pre>')
    joined = "\n".join(out)
    if "pasted_content" in joined:
        die("a paste wrapper is left in a prompt")
    return joined


def reply_html(text):
    """Markdown of a reply to an HTML fragment. Headings move 3 levels down."""
    p = subprocess.run(
        ["pandoc", "-f", "gfm-raw_html", "-t", "html5", "--shift-heading-level-by=3"],
        input=text, capture_output=True, text=True, check=False,
    )
    if p.returncode != 0:
        die(f"pandoc failed: {p.stderr.strip()}")
    frag = re.sub(r'<(h[1-6]) id="[^"]*">', r"<\1>", p.stdout)
    frag = frag.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
    return frag


# ---------------------------------------------------------------- labels and references

LABELS = [
    ("you_did", "You did", "You gave the answer or the approval that the reply asked for, or you did the thing in another session."),
    ("you_cleared", "You cleared", "You decided that it is not needed."),
    ("done", "Done", "The session did it later."),
    ("replaced", "Replaced", "A later finding replaced this statement."),
    ("open", "Open", "Nothing settled it yet. No decision of yours is needed now."),
    ("waits", "Waits for you", "Open, and the next step is your word."),
]
LABEL_TEXT = {k: t for k, t, _ in LABELS}


def lb(*keys):
    return " ".join(f'<span class="lb {k}">{LABEL_TEXT[k]}</span>' for k in keys)


def ref(n):
    return f'<a class="ref" href="#ref{n}">[Ref{n}]</a>'


R1, R2, R3, R4, R5, R6, R7, R8, R9 = (ref(i) for i in range(1, 10))

# ---------------------------------------------------------------- the exchanges
# rows: (point of the reply, labels, state today)

EXCHANGES = [
    dict(
        n=3, pline=324, rline=1108,
        phead="Let's make changes at code repo workspace/ai-proj/arm-crb/code:",
        rhead="**Short version:** The boot-id check is removed",
        context=True,
        pgist="The task: remove the boot-id check, record clock rate and power, write a handoff note.",
        rgist="The code is written and checked on the agent server. Nothing ran on CRB. Four decisions for you.",
        intro="This exchange is before the prompt that you named. It is here because your prompt 4 answers its list "
              "<q>Decisions for you</q>.",
        rows=[
            ("Decision 1: the root step on CRB needs your approval and a note to Jeremy.",
             ["you_did", "you_cleared", "done"],
             f"You approved it in prompt 5. You decided against the note in prompt 8. "
             f"The step ran on 2026-11-26 at 00:58:26 UTC {R3}."),
            ("Decision 1 said that the root step <q>loads a kernel module</q>.",
             ["replaced"],
             f"Corrected in reply 4. Read on CRB on 2026-11-26: the step loaded no module {R3}."),
            ("Decision 2: power is required by default. <code>go.sh</code> does not start when atx cannot record power.",
             ["you_did"],
             "You kept it in prompt 5 (<q>yes</q>)."),
            ("Decision 3: confirm that the boot-id check of <code>go2.sh</code> was to be removed too.",
             ["you_did"],
             "Prompt 4: <q>yes, remove boot-id check, it is not needed</q>."),
            ("Decision 4: is the mesh frequency acceptable in place of mesh power?",
             ["you_did", "replaced"],
             f"Prompt 4: <q>sure</q>. Found on 2026-11-26: the firmware of CRB gives no mesh frequency value {R3}. "
             f"So the mesh has neither value."),
            ("<q>The handoff lists seven things the first use on CRB must confirm.</q>",
             ["open"],
             f"The list has nine items now {R2}. The first session settled item 9, rejected item 8 and settled "
             f"item 4 in part. Items 1 to 3 and 5 to 7 are open."),
            ("<q>All changes are uncommitted in <code>~/workspace/ai-proj</code> on <code>main</code>.</q>",
             ["waits"],
             f"Still so today {R6}. No review record was found {R8}."),
            ("The handoff note was written to <code>ai-proj/arm-crb/status/</code>.",
             ["waits"],
             f"Your prompt said <q>write handoff md to status/</q>. The folder <code>new-test-kernel/status/</code> "
             f"was last changed 61 s before that prompt, and it was empty until today {R7}. "
             f"My reading today: you made it for the note. I did not see it then."),
        ],
    ),
    dict(
        n=4, pline=1141, rline=1513,
        phead="As of `Decisions for you`:",
        rhead="**Short version:** No new kernel module is needed",
        named=True,
        pgist="Do we install a kernel module? Is it a one-time change? What is atx? How to measure mesh power?",
        rgist="No new module. The root step is one <code>chmod</code> per boot. No source gives mesh power. "
              "Three decisions go back to you.",
        rows=[
            ("<q>No new kernel module is needed</q>, by two records. Limit named in the reply: nothing was checked on CRB since 2026-11-11.",
             ["done"],
             f"Checked on CRB on 2026-11-26. Both device files existed before the root step. "
             f"After it, no SCMI module is loaded {R3}."),
            ("The root step is needed once after each boot, not one time.",
             ["done"],
             f"Done for the boot of 2026-11-23. It lasts until the next reboot of CRB. "
             f"After a reboot I ask you before I run it again."),
            ("<q>Each collection switches the firmware's telemetry on. Insufficient data: whether it stays on afterwards, and whether Jeremy's measurements see it.</q>",
             ["replaced"],
             f"The firmware has the telemetry on from boot. The kernel log of this boot says so at 5.6 s. "
             f"The state after our tools was byte-equal to the state before {R3}."),
            ("atx <q>runs from its own folder. Nothing is installed into the system.</q>",
             ["done"],
             f"Copied on 2026-11-26. It runs with the C library of CRB (GLIBC 2.39). No package was installed {R3}."),
            ("<code>go2.sh</code>: <q>Recorded as confirmed.</q>",
             ["you_did"],
             "Your answer in this prompt."),
            ("Mesh power: no source gives it. Hypothesis of the reply: the mesh is fed by the rail <code>VSYS</code> or <code>VSOC</code>.",
             ["open"],
             "No new source since. Arm's power documentation of the chip, or a question to Arm, would settle it."),
            ("Mesh frequency: <q>One candidate way, an undocumented &quot;expert mode&quot; of atx, needs a trial on CRB.</q>",
             ["done"],
             f"Tried on 2026-11-26, and rejected. The expert help of atx lists 140 frequency values, and all belong to cores {R3}."),
            ("Hot signals: <q>Insufficient data: whether CRB's firmware 0.7.2 offers these values. One call of the script per chip would resolve it, and it needs root.</q>",
             ["done", "open"],
             f"The firmware offers them. Both were 0 ms on both chips, on an idle machine. The reading needed no root {R3}. "
             f"Open: the run scripts do not record them."),
            ("Decisions that remain yours: 1. approve the root step, and who tells Jeremy? 2. keep <q>power required by default</q>? 3. may Arm's script run once per chip as root?",
             ["you_did", "you_cleared"],
             "You answered all three in prompt 5: approve, yes, yes. In prompt 8 you decided that nobody tells Jeremy. "
             "The approval of point 3 was not used: the reading works without root."),
        ],
    ),
    dict(
        n=5, pline=1549, rline=1908,
        phead="`1. Approve the root step, and who tells Jeremy?`: approve.",
        rhead="**Short version:** The message for Jeremy is below (28 words).",
        pgist="Approve. I will tell Jeremy: draft a message below 30 words. Power by default: yes. Arm's script: yes. "
              "Suggest a changelog for CRB.",
        rgist="A message of 28 words. What the power record does and does not do. A proposal for the changelog.",
        rows=[
            ("The message for Jeremy, 28 words.",
             ["you_cleared"],
             f"Replaced by the longer text of reply 6. Then you decided against any message in prompt 8. "
             f"I posted nothing, and the channel holds no such message {R5}."),
            ("<q>Power required by default</q>: yes, with three limits. The record is read after the test. "
             "It compares no power or temperature value with a limit. It does not record the hot signals.",
             ["waits"],
             f"Your question was whether we <q>measure and monitor power and power events by default</q>. "
             f"The answer was: measure yes, monitor no. You did not reply to it. The three limits still hold. "
             f"New since 2026-11-26: the names of the power values on CRB are known, and the hot signals can be read without root {R3}."),
            ("<q>Nothing is confirmed on CRB. For example, it is not known whether CRB's firmware fills the throttle flag.</q>",
             ["open"],
             f"Confirmed since: atx collects, and the report code reads its summary file {R3}. "
             f"Not confirmed: the throttle flag, the two counters of the clock rate, the sampler."),
            ("<q>The session waits for your message to Jeremy and for a time outside a block. I start it when you tell me that Jeremy knows.</q>",
             ["you_cleared", "done"],
             f"You removed the condition in prompt 8. The session ran on 2026-11-26 from 00:57:52 to 01:00:43 UTC, outside any block {R3}."),
            ("<q>It runs three root commands</q>: the root step, Arm's script once per chip, and <code>dmidecode</code>.",
             ["done"],
             f"Two ran: <code>dmidecode</code>, which only reads, and the root step. Arm's script was not needed as root {R3}."),
            ("Changelog proposal: one notice per change in <code>#phoenix-crb</code>, one canvas as the list, one state check per session.",
             ["waits"],
             "You have not answered the proposal. No canvas exists, and nothing was posted."),
            ("First entries of the changelog (8 rows). Last row: <q>not done yet</q>, the root step per boot and the firmware telemetry.",
             ["done"],
             "The root step ran, and reply 8 holds its entry text. The firmware telemetry is no entry of ours: it is on from boot."),
            ("<q>Three gaps show already</q>: the timers after 2026-11-06, who rebooted on 2026-11-19, the card state after 2026-11-23.",
             ["open"],
             f"A fourth gap since: who started the present boot on 2026-11-23 at 20:04:08 {R3}."),
            ("<q>Hypothesis: this Slack workspace allows a canvas.</q>",
             ["open"],
             "Not tried. It waits for your choice of the place."),
        ],
    ),
    dict(
        n=6, pline=1944, rline=2124,
        phead="As of message to Jeremy, we also plan to install telemetry tool, right?",
        rhead="**Short version:** Yes, the plan also puts two of Arm's telemetry tools on CRB",
        pgist="Do we also install a telemetry tool? Does the <code>chmod</code> switch the telemetry on? Add 30 words to the message.",
        rgist="The tools are only copied to your home folder. The <code>chmod</code> only gives access. A message of 58 words.",
        rows=[
            ("The message for Jeremy, 58 words.",
             ["you_cleared"],
             "You decided against it in prompt 8."),
            ("Step 1 of the table: copy atx, Arm's script and <code>stlm</code> into your home folder. No root.",
             ["done"],
             f"2026-11-26, 00:58 UTC. The checksums of five files on CRB equal the ones of Arm's kit {R3}."),
            ("<q>atx is one folder of 14 MB</q>.",
             ["replaced"],
             f"A wrong number of mine. On CRB the folder has 22 MB {R3}. "
             f"The 14 MB was the size on the agent server, whose file system compresses."),
            ("Steps 3 and 4 of the table: Arm's script and atx switch the firmware telemetry on.",
             ["replaced"],
             f"Step 3 did not run. The firmware already had the telemetry on, with every value on and one update each 400 ms. "
             f"atx changed nothing {R3}."),
            ("<q>Not read on CRB: the GLIBC version.</q>",
             ["done"],
             f"GLIBC 2.39. atx needs 2.38 or newer {R3}."),
            ("<q>So if atx does not start on CRB, I stop and ask.</q>",
             ["done"],
             f"atx started. One collection of 5 s ended with status 0 {R3}."),
            ("<q>Insufficient data</q>: whether atx switches the telemetry off at its end.",
             ["done"],
             f"It leaves the state as it was {R3}."),
            ("<q>Insufficient data</q>: whether a reboot switches it off.",
             ["done"],
             f"In the present boot the telemetry was on 5.6 s after the start of the kernel {R3}. One boot was read."),
            ("<q>Insufficient data</q>: whether the running telemetry changes what Jeremy measures.",
             ["open"],
             f"Not measured. It is not a change of ours: the telemetry was on at the boot, and on at our first read 52.9 h later {R3}."),
            ("<q>&quot;No kernel module&quot; rests on two records, not on a reading of today.</q>",
             ["done"],
             f"Read on CRB on 2026-11-26 {R3}."),
            ("<q>The session on CRB still waits for your word that Jeremy knows.</q>",
             ["you_cleared"],
             "Prompt 8."),
        ],
    ),
    dict(
        n=7, pline=2133, rline=2269,
        phead="```", pmust="so we installed telemetry tool at my home folder",
        rhead="**Short version:** One point is missing: the firmware telemetry does not stop",
        pgist="The tools are only in my home folder, and the <code>chmod</code> only gives access. So I see no need to inform Jeremy. Do I miss anything?",
        rgist="One point: the telemetry is a state of the firmware, and it stays on. Three added steps per session can take the place of the message.",
        rows=[
            ("The missing point: <q>the firmware telemetry does not stop when our tool stops</q>. It would stay on during Jeremy's blocks.",
             ["replaced"],
             f"The first session showed more: the firmware has the telemetry on from boot, with or without our tools {R3}. "
             f"So your reasoning of prompt 7 holds."),
            ("The <code>chmod</code> <q>is a small system-level change: both device files stay open to every account until the next reboot</q>.",
             ["done"],
             f"This state exists since 2026-11-26, 00:58:26 UTC. A block of Jeremy was announced for 04:00 to 06:17 UTC on that day. "
             f"Unless CRB rebooted in between, it ran in this state. The channel holds no message about it {R5}."),
            ("<q>Insufficient data: whether the firmware sends interrupts to Linux for some values.</q>",
             ["done"],
             f"It sends none per update. The two interrupt lines of the firmware channel had 45 and 44 counts after 52.9 h {R3}."),
            ("<q>Insufficient data: whether the sampling changes anything on the cores of Jeremy's latency test.</q>",
             ["open"],
             "Not measured."),
            ("<q>Not known: the state after a boot.</q>",
             ["done"],
             f"On {R3}."),
            ("Three added steps for each session: read the state, run the tools, set the state back.",
             ["you_did", "done"],
             f"You chose them in prompt 8. The first session ran them {R3}. Step 3 is now a check: the state after must equal the state before. "
             f"Nothing is switched off, because <q>on</q> is the state that was found."),
            ("<q>The program was never run.</q> Expected: <code>stlm</code> needs no root after the <code>chmod</code>.",
             ["done"],
             f"It runs without root {R3}."),
            ("<q>A long test ends without a login. Then the run scripts must do step 3 themselves. That is a code change, and I did not make it.</q>",
             ["replaced", "open"],
             "Nothing has to be set back, so this change is not needed as written. "
             "Open: the run scripts do not record the telemetry state before and after a test."),
            ("<q>Both root steps are changes to CRB by the changelog rule</q>. They need an entry.",
             ["done", "waits"],
             "One root step ran, and reply 8 holds its entry text. The entry has no place yet."),
            ("<q>Your decision: send the message, or drop it and add the three steps.</q>",
             ["you_did"],
             "Prompt 8."),
            ("<q><code>arm-crb/manual-run.sh</code> is new and untracked</q>, and not mine.",
             ["you_did"],
             f"It comes from your other session on this project {R4}. It is staged in git now {R6}."),
        ],
    ),
    dict(
        n=8, pline=2277, rline=2501,
        phead="Add the 3 steps. So no need to ping Jeremy.",
        rhead="**Short version:** The three steps are added, and no message goes to Jeremy.",
        pgist="<q>Add the 3 steps. So no need to ping Jeremy.</q>",
        rgist="The steps are in the handoff note. The session on CRB ran. The telemetry was on from boot, and our tools changed nothing in the firmware.",
        rows=[
            ("The session on CRB, 00:57:52 to 01:00:43 UTC on 2026-11-26.",
             ["done"],
             f"2 min 51 s. Results: atx collects 345 values, the idle machine drew 93.90 W as the sum of 11 rails, "
             f"and both hot signals were at 0 ms {R3}. Arm says that these values are not validated."),
            ("<q>Arm's script did not run as root.</q>",
             ["done"],
             "Your approval of prompt 5 was not used. Root ran two commands: <code>dmidecode</code> and the root step."),
            ("<q>One correction to step 3</q>: a session must not switch the telemetry off.",
             ["done"],
             f"Recorded in the handoff note, section 15. Today I added one sentence to section 9, where step 3 still named the switch-off command {R2}."),
            ("<q>New problem: atx writes a large log.</q> 32.5 MB for a collection of 5 s. "
             "Needed before any long test with atx: one collection of 10 s, one of 20 s, and the free disk space.",
             ["open"],
             "Not done. It needs a login to CRB."),
            ("<q>Not checked on CRB yet: <code>hw.sh</code> and the rest of <code>hwwatch.py</code>.</q>",
             ["open"],
             f"Still so. The test that your other session ran on 2026-11-26 at 01:09:58 UTC used the scripts that were on CRB before. "
             f"Its 12 result folders hold no hardware record {R4}."),
            ("The changelog entry for the root step. <q>I posted it nowhere. The place of the changelog is still your decision.</q>",
             ["waits"],
             "Unchanged."),
            ("<q>The present boot started on 2026-11-23 at 20:04:08</q>, 4 minutes after the start of Jeremy's block of that day.",
             ["open"],
             "Who started it is not on record."),
            ("<q>No code file changed, and nothing is committed.</q>",
             ["waits"],
             f"Still so. The nine code files have the checksums of the test run of 2026-11-25 {R6}."),
            ("<q>On CRB the tools stay in <code>~/cache-perf/arm-telemetrix</code> and <code>~/cache-perf/arm-power-20261124</code>.</q>",
             ["done"],
             f"22 MB and 34 MB. The second folder holds the 32.5 MB log {R3}. Not read again since 01:00:43 UTC."),
        ],
    ),
]

LAST = dict(n=9, pline=2531, phead="I lost track of this session since the following prompt,")

# ---------------------------------------------------------------- hand-written blocks

WAITS = [
    ("The place of the changelog",
     "Your request in prompt 5. Proposal in reply 5.",
     "Where the entries go: Slack notice plus canvas, or another place. One entry is ready (reply 8). "
     "Nothing was created or posted."),
    ("Review and commit of the code changes",
     "Your plan in prompt 3: <q>another agent will review</q>.",
     f"6 changed files and 2 new folders are uncommitted on <code>main</code> of <code>~/workspace/ai-proj</code> {R6}. "
     f"No review record was found {R8}."),
    ("The next session on CRB",
     "Reply 8.",
     "Each login needs your go. The next one would measure how the log of atx grows (collections of 10 s and 20 s), "
     "and run the first checks of the hardware record. Until then the size of that log in a long test is not known."),
    ("Checks of power values",
     "Your question in prompt 5.",
     "The record measures power, temperature and clock rate. It compares no power or temperature value with a limit, "
     "it does not record the hot signals, and nothing watches during a test. None of this is built."),
    ("The folder of the handoff note",
     "Prompt 3: <q>write handoff md to status/</q>.",
     f"The note is in <code>/home/jhan/workspace/ai-proj/arm-crb/status/</code>. "
     f"Your folder <code>new-test-kernel/status/</code> was empty until this page {R7}. Say if the note belongs there."),
]

OPEN_FACTS = [
    f"<b>The log of atx.</b> A collection of 5 s wrote a log of 32.5 MB. How it grows with the duration is not known {R3}.",
    f"<b>The hardware record has not run on CRB.</b> Only the vendor tools ran. Six of the nine checks of the handoff note are open {R2}.",
    f"<b>The mesh.</b> No source gives its power. The firmware of CRB (release 0.7.2) gives no mesh frequency either {R3}.",
    "<b>The telemetry state around a test.</b> The run scripts do not record it before and after a test.",
    f"<b>The boot-id check.</b> It is removed in the repository only. The scripts on CRB still have it. "
    f"By the text of <code>manual-run.sh</code>, your other session wrote two copies without that line on CRB {R4}.",
    f"<b>Gaps of the changelog.</b> Not on record: the timers after 2026-11-06, who rebooted on 2026-11-19, "
    f"the state of the network card after 2026-11-23, and who started the present boot {R3}.",
    "<b>Effect on Jeremy's test.</b> Not measured: whether the firmware telemetry changes what he measures. "
    "It is on from boot, so it is no change of ours.",
]

SETTLED = [
    ("you_did", [
        "You approved the root step (prompt 5).",
        "You kept <q>power required by default</q> (prompt 5).",
        "You approved one root call of Arm's script per chip (prompt 5). The session did not need it.",
        "You confirmed the change of <code>go2.sh</code> (prompt 4).",
        "You accepted the mesh frequency in place of mesh power (prompt 4). The firmware has no such value.",
        "You chose the three added steps (prompt 8).",
    ]),
    ("you_cleared", [
        "The message to Jeremy: the draft of 28 words and the draft of 58 words (prompt 8).",
        "The condition <q>the session waits until Jeremy knows</q> (prompt 8).",
    ]),
    ("done", [
        "One session on CRB: 2026-11-26, 00:57:52 to 01:00:43 UTC, outside any block.",
        "Arm's tools are in your home folder on CRB. No package, no kernel module, no reboot.",
        "The root step ran at 00:58:26 UTC: <code>chmod 666</code> on the two telemetry device files.",
        "The three added steps ran: state before, tools, state after. The two states are byte-equal.",
        "First values on an idle machine: 93.90 W as the sum of 11 rails, both hot signals at 0 ms, 12.74 W for the 12 memory modules.",
    ]),
    ("replaced", [
        "<q>The root step loads a kernel module.</q> It loads none.",
        "<q>Our tools switch the telemetry on, and it stays on.</q> The firmware has it on from boot.",
        "<q>Switch the telemetry off at the end of a session.</q> No: on is the state that was found.",
        "<q>Arm's script must run as root.</q> The reading works without root.",
        "<q>The expert mode of atx may give the mesh frequency.</q> It does not.",
        "<q>The atx folder has 14 MB.</q> It has 22 MB on CRB.",
    ]),
]

RULES = [
    "No login to CRB during a block. Each login needs your go, and I read the channel right before it.",
    "No reboot of CRB without your word. If atx shows one of Arm's two setup errors, I stop and ask.",
    "No package is installed on CRB.",
    "Each session that uses the telemetry records the state before and after its tools. The two must be equal. The telemetry is not switched off.",
    "After a reboot of CRB the root step is gone. I ask you before I run it again.",
    "Each change that I make on CRB goes into my report as a changelog entry.",
    "No commit, no push and no post in Slack without your word.",
]

CRB_STATE = [
    ("<code>/dev/scmi/tlm_0</code> and <code>/dev/scmi/tlm_1</code>",
     "Open to every account (<code>crw-rw-rw-</code>). Before: root only.",
     "Until the next reboot. Undo: <code>sudo chmod 600 /dev/scmi/tlm_0 /dev/scmi/tlm_1</code>"),
    ("Firmware telemetry",
     "On, one update each 400 ms, every value on. As found.",
     "Not changed by us."),
    ("<code>~/cache-perf/arm-telemetrix</code>",
     "22 MB: Arm's tool folder with atx.",
     "A folder in your home folder."),
    ("<code>~/cache-perf/arm-power-20261124</code>",
     "34 MB: Arm's script, <code>stlm</code>, the outputs of the session and the 32.5 MB log of atx.",
     "A folder in your home folder."),
    ("Packages, kernel modules, boot settings",
     "Unchanged.",
     ""),
    ("Reboots",
     "None. The boot id at the end equals the one at the start.",
     ""),
]

WORDS = [
    ("CRB", "The Arm reference server that the tests run on. It has 128 CPUs on two chips. You share it with Jeremy."),
    ("Agent server", "The Linux server on which this session runs. It is not CRB."),
    ("Session", "One conversation with Claude Code. Its record is a file on the agent server."),
    ("Prompt N, reply N", "Your N-th message in this session, and my final answer to it. Prompt 1 is the first message of the session."),
    ("Block", "A time window that Jeremy announces in the Slack channel <code>#phoenix-crb</code>. Nobody else logs in to CRB during a block."),
    ("Root", "The administrator account of Linux. <code>sudo</code> runs one command as root."),
    ("Firmware", "The control software inside the chip. It runs below Linux."),
    ("Telemetry", "A service of the firmware. It measures power, temperature and frequency, and Linux can read the values."),
    ("Device file", "A file under <code>/dev</code> through which a program reaches a driver. Here: <code>/dev/scmi/tlm_0</code> and <code>/dev/scmi/tlm_1</code>, one per chip."),
    ("Root step", "Arm's script <code>setup_arm_agi_cpu_telemetry.sh</code>, run as root. On CRB its one effect is <code>chmod 666</code> on the two device files. Every account may then open them. A reboot undoes it."),
    ("atx", "Arm Telemetrix. Arm's program that collects telemetry values into CSV files."),
    ("<code>stlm</code>", "Arm's helper program that reads and configures the telemetry."),
    ("Arm's script", "<code>scmi_telemetry.sh</code>. It prints every telemetry value once, and it asks for root."),
    ("Kit", "The Arm welcome kit: a folder of tools and documents from Arm on the agent server."),
    ("Hardware record", "The new files that the changed run scripts write beside each test: clock rate per core, throttle flags, and the power values of atx."),
    ("<code>hw.sh</code>, <code>hwwatch.py</code>", "The two new code files of the hardware record."),
    ("<code>go.sh</code>, <code>go2.sh</code>", "The two driver scripts of the whole-chip test, which runs 120 threads on CPUs 0 to 119."),
    ("Boot id", "A random identifier that Linux creates once per boot. The old drivers stopped when it differed from a fixed value."),
    ("Throttle flag", "The Linux file <code>perf_limited</code>. The firmware reports in it that it limited the speed of a core."),
    ("Hot signals", "<code>SOCHOT</code> and <code>PLATHOT</code>, two signals of the chip. The firmware counts the time in ms for which each was active. My reading of the names: they tell that the chip or the board is too hot."),
    ("Rail", "One power supply line of a chip."),
    ("Mesh (CMN)", "The network inside the chip that connects cores, cache and memory controllers."),
    ("Handoff note", "The Markdown file that describes the code change for a reviewing agent."),
    ("Changelog", "The shared list of all changes to CRB that you asked for in prompt 5."),
    ("Canvas", "A shared page inside Slack."),
    ("GLIBC", "The base C library of Linux."),
    ("<code>dmidecode</code>", "A Linux tool that lists the memory modules. It needs root, and it changes nothing."),
    ("Byte-equal", "Two files that hold the same bytes."),
    ("<code>manual-run.sh</code>", "A script from your other session. One command runs the whole-chip test on CRB and copies the results."),
    ("Tracker", "Your page <code>jibin-tracker.html</code>, which lists your projects and their open items."),
]

FILES = [
    ("This page", "/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status/status.html"),
    ("The script that builds this page", str(HERE)),
    ("Handoff note (423 lines). Sections 9, 10 and 15 hold the state after prompt 8.",
     "/home/jhan/workspace/ai-proj/arm-crb/status/2026-11-24-hw-record-handoff.md"),
    ("Outputs of the local checks (117 checks, 7 defect trials)",
     "/home/jhan/workspace/ai-proj/arm-crb/status/2026-11-24-hw-record-evidence/"),
    ("New code: <code>hwwatch.py</code>, <code>hw.sh</code>, <code>clock_from_counts.py</code>, <code>test_hwwatch.py</code>",
     "/home/jhan/workspace/ai-proj/arm-crb/code/hwwatch-2026-11-24/"),
    ("Changed scripts: <code>go.sh</code>, <code>go2.sh</code>, <code>ra.sh</code>",
     "/home/jhan/workspace/ai-proj/arm-crb/code/w120-7200-2026-11-17/"),
    ("Changed script: <code>rx.sh</code>", "/home/jhan/workspace/ai-proj/arm-crb/code/w120-2026-11-15/rx.sh"),
    ("Changed script: <code>run_kernels.sh</code>", "/home/jhan/workspace/ai-proj/arm-crb/code/kernels-2026-11-13/run_kernels.sh"),
    ("Results of the session on CRB. Start with <code>session-log.txt</code>.",
     "/home/jhan/workspace/titan/cache-perf/crb/results/tlm-first-20261126T005826Z/"),
    ("On CRB, in your home folder", "~/cache-perf/arm-telemetrix and ~/cache-perf/arm-power-20261124"),
    ("My notes on this work", "/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/crb-hw-record-2026-11-24.md"),
    ("My notes on the changelog request", "/home/jhan/.claude/projects/-home-jhan-workspace-titan-cache-perf-crb/memory/crb-changelog-request-2026-11-24.md"),
]

# times of the two uses of CRB on 2026-11-26 (UTC), from Ref3 and Ref4
T = lambda s: datetime.datetime.strptime("2026-11-26 " + s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
S_START, S_ROOT, S_END = T("00:57:52"), T("00:58:26"), T("01:00:43")
M_START, M_GO_END, M_GO2_START, M_END = T("01:09:58"), T("01:20:06"), T("01:20:07"), T("01:31:20")
AX0, AX1 = T("00:55:00"), T("01:35:00")
BLOCK_START, BLOCK_END, BLOCK_POSTED = T("04:00:00"), T("06:17:00"), T("02:45:34")


def lanes_svg():
    """CRB use on 2026-11-26, to scale."""
    x0, x1 = 170.0, 750.0
    total = (AX1 - AX0).total_seconds()

    def x(t):
        return round(x0 + (t - AX0).total_seconds() / total * (x1 - x0), 1)

    parts = ['<svg class="lanes" viewBox="0 0 770 214" role="img" '
             'aria-label="Two uses of CRB on 2026-11-26, to scale: this session for 2 min 51 s, then a gap, then the test of the other session.">']
    # axis
    parts.append(f'<line x1="{x0}" y1="158" x2="{x1}" y2="158" stroke="#5b6472" stroke-width="1"/>')
    tick = AX0
    while tick <= AX1:
        parts.append(f'<line x1="{x(tick)}" y1="154" x2="{x(tick)}" y2="162" stroke="#5b6472" stroke-width="1"/>')
        parts.append(f'<line x1="{x(tick)}" y1="28" x2="{x(tick)}" y2="154" stroke="#e3e6eb" stroke-width="1"/>')
        parts.append(f'<text x="{x(tick)}" y="176" text-anchor="middle" class="ax">{tick.strftime("%H:%M")}</text>')
        tick += datetime.timedelta(minutes=5)
    parts.append(f'<text x="{x1}" y="194" text-anchor="end" class="ax">UTC, 2026-11-26</text>')
    # lane 1: this session
    parts.append('<text x="8" y="60" class="ln">This session</text>')
    parts.append('<text x="8" y="76" class="ls">telemetry check</text>')
    parts.append(f'<rect x="{x(S_START)}" y="46" width="{round(x(S_END) - x(S_START), 1)}" height="26" rx="3" fill="#1f4e79"/>')
    parts.append(f'<text x="{x(S_START)}" y="40" class="lv">{span(S_START, S_END)}</text>')
    parts.append(f'<line x1="{x(S_ROOT)}" y1="46" x2="{x(S_ROOT)}" y2="86" stroke="#b23b00" stroke-width="2"/>')
    parts.append(f'<text x="{x(S_ROOT) + 5}" y="92" class="lr">root step, {S_ROOT.strftime("%H:%M:%S")}</text>')
    # lane 2: the other session
    parts.append('<text x="8" y="122" class="ln">Other session</text>')
    parts.append('<text x="8" y="138" class="ls">manual-run.sh</text>')
    parts.append(f'<rect x="{x(M_START)}" y="108" width="{round(x(M_GO_END) - x(M_START), 1)}" height="26" rx="3" fill="#5b6f8c"/>')
    parts.append(f'<rect x="{x(M_GO2_START)}" y="108" width="{round(x(M_END) - x(M_GO2_START), 1)}" height="26" rx="3" fill="#8094b0"/>')
    parts.append(f'<text x="{x(M_START) + 8}" y="126" class="lw">go.sh, {span(M_START, M_GO_END)}</text>')
    parts.append(f'<text x="{x(M_GO2_START) + 8}" y="126" class="lw">go2.sh, {span(M_GO2_START, M_END)}</text>')
    # the gap
    gy = 59
    parts.append(f'<line x1="{x(S_END) + 3}" y1="{gy}" x2="{x(M_START) - 3}" y2="{gy}" stroke="#b23b00" stroke-width="1.5" stroke-dasharray="5 4"/>')
    parts.append(f'<line x1="{x(M_START)}" y1="46" x2="{x(M_START)}" y2="108" stroke="#b23b00" stroke-width="1" stroke-dasharray="2 3"/>')
    mid = (x(S_END) + x(M_START)) / 2
    parts.append(f'<text x="{round(mid, 1)}" y="{gy + 17}" text-anchor="middle" class="lg">gap: {span(S_END, M_START)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


CSS = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
html { background: #ffffff; }
body { margin: 0; background: #ffffff; color: #1c1e21; font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
main { max-width: 1000px; margin: 0 auto; padding: 24px 16px 64px; }
h1 { font-size: 1.7rem; line-height: 1.25; margin: 0 0 4px; }
h2 { font-size: 1.3rem; margin: 44px 0 10px; padding-top: 14px; border-top: 2px solid #1f4e79; }
h3 { font-size: 1.08rem; margin: 26px 0 8px; }
h4 { font-size: 1rem; margin: 18px 0 6px; }
p { margin: 8px 0; }
a { color: #1a4f8a; }
code { font: 0.88em/1.4 ui-monospace, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace; background: #f1f3f6; padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
pre { font: 0.86rem/1.45 ui-monospace, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace; }
.meta { color: #4a5261; font-size: 0.92rem; margin: 0 0 14px; }
nav.jump { font-size: 0.92rem; margin: 10px 0 18px; display: flex; flex-wrap: wrap; gap: 6px 14px; }
.short { background: #eef4fb; border: 1px solid #bcd2ea; border-left: 5px solid #1f4e79; border-radius: 6px; padding: 12px 16px; margin: 14px 0; }
.short h2 { border: 0; margin: 0 0 4px; padding: 0; font-size: 1.05rem; }
details.words { border: 1px solid #d5dae2; border-radius: 6px; padding: 8px 14px; margin: 12px 0; background: #fafbfc; }
details.words summary, details.full summary { cursor: pointer; font-weight: 600; }
details.words dl { margin: 10px 0 4px; display: grid; grid-template-columns: minmax(120px, 210px) 1fr; gap: 6px 14px; }
details.words dt { font-weight: 600; }
details.words dd { margin: 0; }
.lb { display: inline-block; font-size: 0.74rem; font-weight: 700; letter-spacing: 0.02em; padding: 1px 8px; border-radius: 10px; border: 1px solid; white-space: nowrap; margin: 1px 2px 1px 0; }
.lb.you_did { color: #0b5c33; background: #e2f4e9; border-color: #8fcfa9; }
.lb.you_cleared { color: #1a4f8a; background: #e5eefa; border-color: #9fbfe6; }
.lb.done { color: #2f3b52; background: #eceff4; border-color: #b4bccb; }
.lb.replaced { color: #5b2a86; background: #f1e8f9; border-color: #c9a9e3; }
.lb.open { color: #7a4b00; background: #fdf1d6; border-color: #e6c373; }
.lb.waits { color: #8a2a0a; background: #fde5dc; border-color: #eda58c; }
.legend { display: grid; grid-template-columns: max-content 1fr; gap: 6px 12px; margin: 10px 0; align-items: baseline; font-size: 0.94rem; }
table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 0.94rem; }
th, td { border: 1px solid #d5dae2; padding: 7px 10px; text-align: left; vertical-align: top; }
th { background: #f1f3f6; font-weight: 600; }
table.pts { table-layout: fixed; }
table.pts th:nth-child(1) { width: 38px; }
table.pts th:nth-child(2) { width: 37%; }
table.pts th:nth-child(3) { width: 142px; }
table.wt th:nth-child(2) { width: 22%; }
table.wt th:nth-child(3) { width: 22%; }
td.num { text-align: right; color: #4a5261; }
.tw { overflow-x: auto; }
ul.tight, ol.tight { margin: 6px 0; padding-left: 22px; }
ul.tight li, ol.tight li { margin: 4px 0; }
.cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 12px; margin: 10px 0; }
.cols.two { grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); }
.card { border: 1px solid #d5dae2; border-radius: 6px; padding: 10px 14px; background: #fafbfc; }
.card h4 { margin: 0 0 6px; }
ol.strip { list-style: none; padding: 0; margin: 12px 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }
ol.strip li { border: 1px solid #d5dae2; border-top: 4px solid #1f4e79; border-radius: 6px; padding: 8px 12px 10px; background: #fff; font-size: 0.9rem; }
ol.strip li.ctx { border-top-color: #9aa3b2; }
ol.strip li.now { border-top-color: #b23b00; }
ol.strip .sn { font-weight: 700; font-size: 0.98rem; }
ol.strip .st { color: #4a5261; font-size: 0.82rem; display: block; margin-bottom: 4px; }
ol.strip .sy { display: block; margin: 3px 0; }
ol.strip .sy b { color: #1a4f8a; }
ol.strip .sc { display: block; margin: 3px 0; }
ol.strip .sk { display: block; margin-top: 6px; }
.figcap { color: #4a5261; font-size: 0.88rem; margin: 4px 0 12px; }
section.x { border: 1px solid #d5dae2; border-radius: 8px; margin: 22px 0; padding: 4px 16px 14px; }
section.x.named { border-color: #1f4e79; box-shadow: 0 0 0 2px #dbe7f5; }
section.x > h3 { margin-top: 14px; }
.when { font-weight: 400; color: #4a5261; font-size: 0.9rem; margin-left: 6px; }
.tag { display: inline-block; font-size: 0.75rem; font-weight: 700; color: #fff; background: #1f4e79; border-radius: 3px; padding: 1px 7px; margin-left: 8px; vertical-align: 2px; }
.you { border-left: 5px solid #1a4f8a; background: #f2f7fd; border-radius: 4px; padding: 8px 12px; margin: 8px 0; }
.who { font-size: 0.78rem; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; color: #4a5261; margin-bottom: 2px; }
pre.pt { white-space: pre-wrap; overflow-wrap: anywhere; margin: 4px 0; font-family: inherit; font-size: 0.97rem; line-height: 1.5; }
.paste { border: 1px dashed #9fb4cf; border-radius: 4px; background: #fff; padding: 6px 10px; margin: 6px 0; }
.paste pre { white-space: pre-wrap; overflow-wrap: anywhere; margin: 2px 0; }
.pcap { font-size: 0.76rem; color: #4a5261; font-weight: 600; }
.me { border-left: 5px solid #7d8796; background: #f7f8fa; border-radius: 4px; padding: 8px 12px; margin: 8px 0; }
.gist { margin: 2px 0 6px; }
details.full { border: 1px solid #d5dae2; border-radius: 6px; padding: 8px 14px; margin: 10px 0 0; background: #fff; }
details.full[open] { padding-bottom: 12px; }
.fulltext { border-top: 1px solid #e3e6eb; margin-top: 8px; padding-top: 4px; font-size: 0.94rem; }
.fulltext h4, .fulltext h5, .fulltext h6 { font-size: 1rem; margin: 16px 0 6px; }
.fulltext pre { background: #f6f7f9; border: 1px solid #e3e6eb; border-radius: 4px; padding: 8px 10px; overflow-x: auto; }
.fulltext pre code { background: none; padding: 0; overflow-wrap: normal; }
.fulltext ul { padding-left: 22px; }
.ref { font-size: 0.86em; white-space: nowrap; }
ol.refs { padding-left: 0; list-style: none; font-size: 0.93rem; }
ol.refs > li { margin: 10px 0; display: grid; grid-template-columns: 4.2em 1fr; overflow-wrap: anywhere; }
ol.refs > li > div { min-width: 0; }
.figwrap { overflow-x: auto; }
svg.lanes { width: 100%; min-width: 640px; max-width: 770px; height: auto; display: block; margin: 8px 0 0; }
svg.lanes text { font-family: system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif; fill: #1c1e21; }
svg.lanes .ax { font-size: 11px; fill: #4a5261; }
svg.lanes .ln { font-size: 13px; font-weight: 700; }
svg.lanes .ls { font-size: 11.5px; fill: #4a5261; }
svg.lanes .lv { font-size: 12px; font-weight: 700; fill: #1f4e79; }
svg.lanes .lr { font-size: 11.5px; fill: #b23b00; }
svg.lanes .lw { font-size: 12px; fill: #ffffff; font-weight: 600; }
svg.lanes .lg { font-size: 12.5px; font-weight: 700; fill: #b23b00; }
.note { color: #4a5261; font-size: 0.9rem; }
@media (max-width: 680px) {
  body { font-size: 15px; }
  table.pts, table.pts tbody, table.pts tr, table.pts td { display: block; width: auto; }
  table.pts thead { display: none; }
  table.pts tr { border: 1px solid #d5dae2; border-radius: 6px; margin: 8px 0; padding: 6px 10px; }
  table.pts td { border: 0; padding: 3px 0; }
  table.pts td.num { display: none; }
  table.pts { table-layout: auto; }
  details.words dl { grid-template-columns: 1fr; gap: 2px; }
  details.words dd { margin-bottom: 8px; }
}
@media print {
  nav.jump { display: none; }
  section.x, .card, ol.strip li { break-inside: avoid; }
}
"""


def points_table(rows):
    out = ['<div class="tw"><table class="pts"><thead><tr><th></th><th>Point of the reply</th><th>State today</th><th>Note</th></tr></thead><tbody>']
    for i, (point, labels, note) in enumerate(rows, 1):
        out.append(f'<tr><td class="num">{i}</td><td>{point}</td><td class="st">{lb(*labels)}</td><td>{note}</td></tr>')
    out.append("</tbody></table></div>")
    return "\n".join(out)


def count(rows, key):
    return sum(1 for _, labels, _ in rows if key in labels)


def build(now):
    wanted = set()
    for x in EXCHANGES:
        wanted |= {x["pline"], x["rline"]}
    wanted.add(LAST["pline"])
    ent = load_entries(wanted)

    def take(line, kind, head, must=None):
        typ, when, text = ent[line]
        if typ != kind or not text.lstrip().startswith(head) or (must and must not in text):
            die(f"line {line} of the record is not the expected {kind} text ({head!r})")
        return when, text

    for x in EXCHANGES:
        take(x["pline"], "user", x["phead"], x.get("pmust"))

    H = []
    add = H.append
    n_waits = len(WAITS)
    first_named = next(x for x in EXCHANGES if x.get("named"))
    p_named_when, _ = take(first_named["pline"], "user", first_named["phead"])
    last_reply_when, _ = take(EXCHANGES[-1]["rline"], "assistant", EXCHANGES[-1]["rhead"])
    numbered = {4: "Four", 5: "Five", 6: "Six"}

    add("<!doctype html>")
    add('<html lang="en"><head><meta charset="utf-8">')
    add('<meta name="viewport" content="width=device-width, initial-scale=1">')
    add('<meta name="color-scheme" content="light">')
    add("<title>CRB hardware record: session status</title>")
    add(f"<style>{CSS}</style></head><body><main>")
    add("<h1>Session status: hardware record for the CRB tests</h1>")
    add(f'<p class="meta">Written on {stamp(now)}. This page lists your prompts 4 to 8 of this session with my replies, in order. '
        f'It marks each point of a reply with its state today. Prompt 4 is the one that you named. Its time: {stamp(p_named_when)}. '
        f'The time of my last reply before today: {stamp(last_reply_when)}.</p>')
    add('<nav class="jump"><a href="#now">1. State now</a><a href="#timeline">2. Timeline</a>'
        '<a href="#list">3. Prompts and replies</a><a href="#outside">4. Outside this session</a>'
        '<a href="#files">5. Files</a><a href="#made">6. What I read and changed</a><a href="#refs">References</a></nav>')

    add('<div class="short"><h2>Short version</h2>')
    add("<p>Since the prompt that you named, you approved the root step on CRB (the Arm reference server), and you decided against a message to Jeremy. "
        "One session on CRB then showed that the power telemetry of the chips is on from boot, and that our tools do not change it. "
        f"{numbered.get(n_waits, str(n_waits))} things wait for your word, and section 1 lists them.</p></div>")

    add('<details class="words"><summary>Words used here</summary><dl>')
    for term, meaning in WORDS:
        add(f"<dt>{term}</dt><dd>{meaning}</dd>")
    add("</dl></details>")

    # ---- 1
    add('<h2 id="now">1. Where things stand now</h2>')
    add(f"<h3>Waits for your word ({n_waits})</h3>")
    add('<div class="tw"><table class="pts wt"><thead><tr><th></th><th>What</th><th>Where it comes from</th><th>State, and what your word decides</th></tr></thead><tbody>')
    for i, (what, src, state) in enumerate(WAITS, 1):
        add(f'<tr><td class="num">{i}</td><td><b>{what}</b></td><td>{src}</td><td>{state}</td></tr>')
    add("</tbody></table></div>")

    add("<h3>Open, and no decision is needed now</h3>")
    add('<ul class="tight">' + "".join(f"<li>{t}</li>" for t in OPEN_FACTS) + "</ul>")

    add("<h3>Settled since the prompt that you named</h3>")
    add('<div class="cols two">')
    for key, items in SETTLED:
        add(f'<div class="card"><h4>{lb(key)}</h4><ul class="tight">' + "".join(f"<li>{t}</li>" for t in items) + "</ul></div>")
    add("</div>")

    add("<h3>State of CRB as this session left it</h3>")
    add(f"<p>Read on 2026-11-26 at 01:00:43 UTC, the end of the session {R3}. I did not log in again. "
        f"Your other session used CRB after that time (section 4).</p>")
    add('<div class="tw"><table><thead><tr><th>Thing on CRB</th><th>State</th><th>How long, and undo</th></tr></thead><tbody>')
    for thing, state, until in CRB_STATE:
        add(f"<tr><td>{thing}</td><td>{state}</td><td>{until}</td></tr>")
    add("</tbody></table></div>")

    add("<h3>Rules that still apply</h3>")
    add('<ul class="tight">' + "".join(f"<li>{t}</li>" for t in RULES) + "</ul>")

    # ---- 2
    add('<h2 id="timeline">2. Timeline</h2>')
    add("<p>One card per prompt. The order is real. The distances are not to scale.</p>")
    add('<ol class="strip">')
    for x in EXCHANGES:
        pw, _ = take(x["pline"], "user", x["phead"])
        rw, _ = take(x["rline"], "assistant", x["rhead"])
        cls = ' class="ctx"' if x.get("context") else ""
        w, o = count(x["rows"], "waits"), count(x["rows"], "open")
        chips = []
        if w:
            chips.append(f'<span class="lb waits">{w} wait for you</span>' if w > 1 else '<span class="lb waits">1 waits for you</span>')
        if o:
            chips.append(f'<span class="lb open">{o} open</span>')
        if not chips:
            chips.append('<span class="lb done">all points settled</span>')
        tag = " (the prompt that you named)" if x.get("named") else (" (before it)" if x.get("context") else "")
        add(f'<li{cls}><a class="sn" href="#x{x["n"]}">Prompt {x["n"]}</a>{tag}'
            f'<span class="st">{pw.astimezone(UTC).strftime("%m-%d %H:%M")} UTC, reply after {span(pw, rw)}</span>'
            f'<span class="sy"><b>You:</b> {x["pgist"]}</span>'
            f'<span class="sc"><b>Reply:</b> {x["rgist"]}</span>'
            f'<span class="sk">{" ".join(chips)}</span></li>')
    lw, ltext = take(LAST["pline"], "user", LAST["phead"])
    add(f'<li class="now"><a class="sn" href="#x9">Prompt 9</a> (today)'
        f'<span class="st">{lw.astimezone(UTC).strftime("%m-%d %H:%M")} UTC, {span(last_reply_when, lw)} after reply 8</span>'
        f'<span class="sy"><b>You:</b> I lost track of this session. Generate <code>status/status.html</code>.</span>'
        f'<span class="sc"><b>Reply:</b> this page.</span></li>')
    add("</ol>")
    add('<p class="note">A thing that waits for you can show under more than one prompt. Section 1 lists each one once.</p>')

    # ---- 3
    add('<h2 id="list">3. Your prompts and my replies, in order</h2>')
    add("<p>Each box holds your prompt as you wrote it, the reply in one line, and a table of the points of the reply. "
        "The table lists the points that asked you for something, promised something or named an unknown. "
        "The full text of each reply is under the table, folded.</p>")
    add('<div class="legend">')
    for key, text, meaning in LABELS:
        add(f"<div>{lb(key)}</div><div>{meaning}</div>")
    add("</div>")
    add(f'<p class="note">The labels <q>You did</q> and <q>You cleared</q> come from your words in this session and from the files of your other session {R4}. '
        f"A thing that you did elsewhere is not marked.</p>")

    add('<p class="note">Not listed: prompts 1 and 2. They were about the page <code>go.sh.md</code>, a line-by-line explanation of '
        '<code>go.sh</code>, and about its change to plain Markdown. Both are done.</p>')

    for x in EXCHANGES:
        pw, ptext = take(x["pline"], "user", x["phead"])
        rw, rtext = take(x["rline"], "assistant", x["rhead"])
        cls = "x named" if x.get("named") else "x"
        add(f'<section class="{cls}" id="x{x["n"]}">')
        tag = '<span class="tag">the prompt that you named</span>' if x.get("named") else ""
        add(f'<h3>Prompt {x["n"]}<span class="when">{stamp(pw)}</span>{tag}</h3>')
        if x.get("intro"):
            add(f'<p class="note">{x["intro"]}</p>')
        add(f'<div class="you"><div class="who">You</div>{prompt_html(ptext)}</div>')
        add(f'<h3>Reply {x["n"]}<span class="when">{stamp(rw)}, {span(pw, rw)} after the prompt</span></h3>')
        add(f'<div class="me"><div class="who">Reply in one line</div><p class="gist">{x["rgist"]}</p></div>')
        add(points_table(x["rows"]))
        add(f'<details class="full"><summary>Full text of reply {x["n"]} ({len(rtext):,} characters)</summary>'
            f'<div class="fulltext"><p class="note">The marks [RefN] inside this text point to the list at the end of this reply, not to the list at the end of the page.</p>{reply_html(rtext)}</div></details>')
        add("</section>")

    add('<section class="x" id="x9">')
    add(f'<h3>Prompt 9<span class="when">{stamp(lw)}</span></h3>')
    add(f'<div class="you"><div class="who">You</div>{prompt_html(ltext)}</div>')
    add("<h3>Reply 9</h3>")
    add('<div class="me"><div class="who">Reply in one line</div><p class="gist">This page. Section 6 lists what I read and what I changed for it.</p></div>')
    add("</section>")

    # ---- 4
    add('<h2 id="outside">4. Outside this session</h2>')
    add("<p>These facts are not in my replies. I found them today in the files, in the records of your other sessions and in the Slack channel.</p>")

    add("<h3>Your other session ran the whole-chip test on CRB</h3>")
    add('<ul class="tight">')
    add(f"<li>You started that session on 2026-11-25 at 22:45 UTC in <code>~/workspace/ai-proj/arm-crb</code>, with the prompt <q>write manual-run.sh at ./</q> {R4}.</li>")
    add(f"<li>Its test ran on 2026-11-26 from {M_START.strftime('%H:%M:%S')} to {M_END.strftime('%H:%M:%S')} UTC ({span(M_START, M_END)}). "
        f"Both driver logs end with <code>ALLDONE</code>. It copied 12 result folders with 45 files {R4}.</li>")
    add(f"<li>State at its start: the same boot as in the session of this page, load 0.00, 12 memory modules at 7200 MT/s {R4}.</li>")
    add(f"<li>It ran the scripts that were on CRB since 2026-11-17. So no result folder holds a hardware record {R4}.</li>")
    add(f"<li>The gap between the two uses of CRB was {span(S_END, M_START)}. They did not overlap.</li>")
    add("<li>Both sessions belong to your account. The marker file and the block notices only cover Jeremy's runs.</li>")
    add("</ul>")
    add('<div class="figwrap">' + lanes_svg() + "</div>")
    add(f'<p class="figcap">Use of CRB by your two sessions on 2026-11-26. Durations are to scale. '
        f"Jeremy's next block ({BLOCK_START.strftime('%H:%M')} to {BLOCK_END.strftime('%H:%M')} UTC) is not on this axis: "
        f"it started {span(M_END, BLOCK_START)} after the end of the test {R3} {R4} {R5}.</p>")

    add("<h3>Jeremy's block after the change</h3>")
    add('<ul class="tight">')
    add(f"<li>A notice of 2026-11-26, {BLOCK_POSTED.strftime('%H:%M')} UTC, announced a block from {BLOCK_START.strftime('%H:%M')} to {BLOCK_END.strftime('%H:%M')} UTC on that day {R5}.</li>")
    add("<li>Unless CRB rebooted in between, the two telemetry device files were open to every account during that block. "
        "I did not log in to check. Our tools had left the firmware telemetry as it was.</li>")
    add(f"<li>The channel holds no message after that notice, and no later block is announced (read on 2026-11-26 at 22:04 UTC) {R5}.</li>")
    add("</ul>")

    add("<h3>The repository <code>~/workspace/ai-proj</code></h3>")
    add('<ul class="tight">')
    add(f"<li>Of this session: 6 changed files and 2 new folders (<code>arm-crb/code/hwwatch-2026-11-24</code>, <code>arm-crb/status</code>). None is staged {R6}.</li>")
    add(f"<li>Of your other session: <code>arm-crb/manual-run.sh</code> (staged) and the new test folder <code>arm-crb/tests/2026-11-26-whole-chip-7200-manual-010958Z</code> {R6}. "
        f"<code>arm-crb/README.md</code> holds changes of both sessions.</li>")
    add(f"<li>New at the top of the repository: the folder <code>status/</code> with your tracker {R9}.</li>")
    add(f"<li>The last commit is still <code>a8eca79</code>. Nothing of this work is committed or pushed {R6}.</li>")
    add(f"<li>The nine code files under test have the checksums of the test run of 2026-11-25, 01:49 UTC (117 of 117 checks passed) {R6}.</li>")
    add("</ul>")

    add("<h3>The review, and the tracker</h3>")
    add('<ul class="tight">')
    add(f"<li>No review of the handoff note is on record. Three other sessions name the note, and none of them reviews it {R8}.</li>")
    add(f"<li>Your tracker has no entry for this project {R9}. I added none: its rule is that an entry is added only when you ask.</li>")
    add("</ul>")

    # ---- 5
    add('<h2 id="files">5. Files</h2>')
    add('<div class="tw"><table><thead><tr><th>What</th><th>Path</th></tr></thead><tbody>')
    for what, path in FILES:
        add(f"<tr><td>{what}</td><td><code>{esc(path)}</code></td></tr>")
    add("</tbody></table></div>")

    # ---- 6
    add('<h2 id="made">6. What I read and changed for this page</h2>')
    add('<div class="cols">')
    add('<div class="card"><h4>Read</h4><ul class="tight">'
        f"<li>The record of this session {R1}.</li>"
        f"<li>The handoff note and the result files of the session on CRB {R2} {R3}.</li>"
        f"<li>The state of the repository {R6}.</li>"
        f"<li>The prompts of your two other sessions on this project, and the files of the test run {R4}.</li>"
        f"<li>The Slack channel <code>#phoenix-crb</code>, messages since 2026-11-25 {R5}.</li>"
        f"<li>The data file of your tracker {R9}.</li>"
        "</ul></div>")
    add('<div class="card"><h4>Changed</h4><ul class="tight">'
        "<li>New: this page, and the script that builds it (section 5).</li>"
        f"<li>One sentence added to the handoff note, in section 9 at step 3 of the three added steps. It says that on CRB nothing is switched off {R2}.</li>"
        "<li>Removed: <code>arm-crb/code/hwwatch-2026-11-24/__pycache__</code>. It held one cache file that my check of 2026-11-26, 01:02 UTC had left.</li>"
        "</ul></div>")
    add('<div class="card"><h4>Not touched</h4><ul class="tight">'
        "<li>CRB: no login.</li>"
        "<li>Slack: nothing posted.</li>"
        "<li>Git: nothing staged, committed or pushed.</li>"
        "<li>Your tracker, and the files of your other sessions.</li>"
        "</ul></div>")
    add("</div>")

    # ---- references
    def refitem(n, lead, bullets=()):
        body = lead
        if bullets:
            body += '<ul class="tight">' + "".join(f"<li>{t}</li>" for t in bullets) + "</ul>"
        add(f'<li id="ref{n}"><b>[Ref{n}]</b><div>{body}</div></li>')

    add('<h2 id="refs">References</h2>')
    add('<ol class="refs">')
    refitem(1, f"The record of this session: <code>{esc(str(REC))}</code>. It holds one entry per line.",
            [f'Prompt {x["n"]}: line {x["pline"]}. Reply {x["n"]}: line {x["rline"]}.' for x in EXCHANGES]
            + [f'Prompt 9: line {LAST["pline"]}.'])
    refitem(2, "The handoff note: <code>/home/jhan/workspace/ai-proj/arm-crb/status/2026-11-24-hw-record-handoff.md</code>.", [
        "Section 8: the nine checks that need CRB.",
        "Section 9: the order of the steps, and the three added steps.",
        "Section 10: your answers.",
        "Section 15: the first session on CRB.",
    ])
    refitem(3, "The results of the session on CRB: <code>/home/jhan/workspace/titan/cache-perf/crb/results/tlm-first-20261126T005826Z/</code>.", [
        "<code>session-log.txt</code>: the times, the two listings of <code>/dev/scmi</code>, the output of the root step, and the count of loaded SCMI modules (0).",
        "The same file: the four lines of the kernel log, GLIBC 2.39, the boot time, the boot id, the status of atx, the sizes of its files, and the sizes of the two folders on CRB.",
        "<code>session-20261126/cfgde-before-N.txt</code> and <code>cfgde-after-atx-N.txt</code>: the state of each value before and after the tools.",
        "<code>first-look.txt</code>: 345 rows, and the 11 power rows with their sum of 93.90 W.",
        "The same file: the two interrupt lines. They had 252 and 239 counts at the end, and 207 and 195 of them came from our reads.",
        "<code>decoded-bulk-0.txt</code> and <code>decoded-bulk-1.txt</code>, lines 169 and 170: both hot signals at 0 ms.",
        "<code>session-20261126/atx-expert-collect-help.txt</code>: 140 frequency entries, all of cores.",
    ])
    refitem(4, "Your other session and its test.", [
        "Its record: <code>/home/jhan/.claude/projects/-home-jhan-workspace-ai-proj-arm-crb/5580b561-5d79-4843-8268-4fd921b91f81.jsonl</code>. Line 10 is your prompt of 2026-11-25, 22:45 UTC.",
        "The script: <code>/home/jhan/workspace/ai-proj/arm-crb/manual-run.sh</code>. Lines 19 to 23 of its header describe the two copies without the boot-id line, and line 71 writes them.",
        "The results: <code>/home/jhan/workspace/ai-proj/arm-crb/tests/2026-11-26-whole-chip-7200-manual-010958Z/</code>.",
        "<code>memcheck-20261126T010958Z.txt</code>: the start time, the boot id, the load and the memory.",
        "<code>go-T72-20261126T010958Z.log</code> and <code>go2-T72-20261126T010958Z.log</code>: the times, and <code>ALLDONE</code> as the last line.",
        "<code>k120-T72A1-20261126T010959Z/probe.txt</code>: the sha256 <code>6d67715e...</code> of the <code>ra.sh</code> that ran on CRB. The <code>ra.sh</code> of the repository has <code>0324bab1...</code>.",
        "A search of the results folder for file names with <code>hw</code>, <code>atx</code> or <code>power</code> found 0 files.",
    ])
    refitem(5, "Slack channel <code>#phoenix-crb</code>, messages since 2026-11-25 00:00 UTC, read on 2026-11-26 at 22:04 UTC. It returned three messages:", [
        "The block notice of 2026-11-24 19:26 PST, for the block of 2026-11-25 from 11:00 to 14:32 UTC.",
        "One message of 2026-11-25 13:26 PST on another subject.",
        "The block notice of 2026-11-25 18:45:34 PST, for the block of 2026-11-26 from 04:00 to 06:17 UTC.",
    ])
    refitem(6, "Commands in <code>/home/jhan/workspace/ai-proj</code>, run on 2026-11-26 between 21:58 and 22:03 UTC.", [
        "<code>git status --short</code> and <code>git log --oneline -3</code>.",
        "<code>git diff --stat</code>: 6 files, 62 lines added, 16 removed. <code>git diff --cached --stat</code>: 1 file.",
        "<code>sha256sum -c</code> in <code>arm-crb/code</code> against lines 3 to 11 of <code>arm-crb/status/2026-11-24-hw-record-evidence/test_hwwatch.out</code>: 9 of 9 OK.",
    ])
    refitem(7, "<code>stat</code> of <code>/home/jhan/workspace/titan/cache-perf/crb/new-test-kernel/status</code>.", [
        "Last change: 2026-11-24 16:43:17 PST, which is 2026-11-25 00:43:17 UTC.",
        "Prompt 3 has the time 00:44:18 UTC in the record of Ref1.",
        "The folder held no file on 2026-11-26 at 21:58 UTC.",
        "The record of this session names the folder for the first time today.",
    ])
    refitem(8, "A search for the file name of the handoff note. It covered the session records of Claude Code that changed in the last 3 days, and the folder of Codex.", [
        "Three other records hold the name.",
        "The session of Ref4 read the note as background.",
        "A session that wrote line-by-line pages of the code names the note to its helpers.",
        "A session in <code>~/workspace/notebook</code> lists the note as an uncommitted file.",
        "The folder <code>arm-crb/status</code> holds no review file.",
        "Limit: a review that left no file and no record on the agent server is not covered.",
    ])
    refitem(9, "Your tracker.", [
        "<code>/home/jhan/workspace/ai-proj/status/tracker.json</code>, read on 2026-11-26 at 22:00 UTC: two projects, and neither is this one.",
        "<code>/home/jhan/workspace/ai-proj/status/skills/jibin-tracker/SKILL.md</code>: <q>Add entries only when the user asks to record something or invokes this skill.</q>",
    ])
    add("</ol>")
    add("</main></body></html>")
    return "\n".join(H) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--now", help='time of writing in UTC, "YYYY-MM-DD HH:MM" (default: the clock)')
    a = ap.parse_args()
    if a.now:
        now = datetime.datetime.strptime(a.now, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
    else:
        now = datetime.datetime.now(UTC)
    page = build(now)
    out = pathlib.Path(a.out)
    if not out.parent.is_dir():
        die(f"the folder {out.parent} does not exist")
    out.write_text(page, encoding="utf-8")
    rows = sum(len(x["rows"]) for x in EXCHANGES)
    per = {k: sum(count(x["rows"], k) for x in EXCHANGES) for k, _, _ in LABELS}
    print(f"wrote {out} ({len(page.encode('utf-8')):,} bytes)")
    print(f"exchanges: {len(EXCHANGES)}, points: {rows}, labels: {per}, waits for your word: {len(WAITS)}")


if __name__ == "__main__":
    main()
