"""amd-fix-20261128: the texts of the result page that change with every stage (used by gen_report.py).

Edit this file after a stage, then run gen_report.py. Numbers that come from result files are not typed here: the
generator reads them. A number that is typed here names its result file in the references.
"""

STATE_LINE = ("State: on the AMD test machine build F passes every acceptance check for Muse Glimmer (8 passes) and for llama-3.1-8b with 32 users (4 passes). "
              "In the control cell one check is not decided after 8 passes. On the Intel machine one check of build F is not decided: "
              "llama-3.1-8b with AMX on shows a loss of 0.2 % to 1.0 %. Build S, the change for Muse Glimmer only, passes the Intel check. On the AMD machine build S passes every check that reads build S. One check of cell G that reads the base build alone (A2) is not decided after 8 passes. Every run of the plan and of the extra work is done, and the huge page files of andoria-11 are set back. On jhan's go of 2026-11-30 the branch of build S is pushed, and draft PR 5666 of tron holds it. No other branch is pushed.")
S1B_COMPLETE = True

SHORT = [
    "This page records the tests of a fix for the decode slowdown on the AMD CI machine (plan: <code>muse-glimmer/status/fix-amd-regression.md</code>).",
    "On the AMD test machine the fixed build F removes the loss in both models, and on the Intel machine it is 0.2 % to 1.0 % slower than the base build for llama-3.1-8b with AMX on [Ref17] [Ref18].",
    "Build S, which applies the change to Muse Glimmer only, shows no loss on the Intel machine and removes the Muse Glimmer loss on the AMD test machine, where one check of the base build is not decided [Ref21] [Ref27], and on jhan's go of 2026-11-30 it is draft PR 5666 of tron [Ref30].",
]

WORDS = [
    "<b>tron</b>: the inference program under test. <b>rinzler</b>: its production server. <b>runtron</b>: its command-line tool.",
    "<b>Nightly</b>: the system test that installs the newest tron package on a CI machine every night and measures decode rates. "
    "<b>Nightly file x</b>, <b>nightly file y</b>: the rinzler file of the nightly package of Nov 25 (normal rates) and of Nov 26 (low rates).",
    "<b>Build Y</b>: our earlier build of the commit of the slow nightly (<code>d78690dbf6</code>), made on delphi-3b35. "
    "<b>Build M</b>: the base build of the plan, made on sw-dev-01 from the same commit, which is also the tip of tron main. "
    "<b>Build E</b>: the experimental build. <b>Build F</b>: the fixed build.",
    "<b>Attention kernel</b>: the compiled function of tron that computes attention on the CPU. "
    "<b>s_pages</b> and <b>dot_q</b>: its two work arrays (the scores of one block of 64 tokens, and the copies of the query vectors).",
    "<b>Stack</b>: the memory area of a thread for the local data of its function calls. <b>Stack pointer</b>: the CPU register with the address of the current data. "
    "<b>Memory page</b>: 4,096 bytes of memory. <b>Position</b>: the stack pointer inside the attention kernel, modulo 4096. "
    "<b>Offset of an array</b>: its start address, modulo 4096.",
    "<b>glibc setting</b>: the environment variable <code>GLIBC_TUNABLES=glibc.rtld.optional_static_tls=&lt;bytes&gt;</code> (512 by default). "
    "More bytes move the stack data of all threads down by the difference. No file changes.",
    "<b>Engine</b>: one rinzler process with its own FPGA cards (FPGA: the accelerator card). "
    "<b>Cell</b>: one model with one load. <b>Cell G</b>: Muse Glimmer on 4 cards, 2 engines, 8 users, prompt 1024. "
    "<b>Cell L</b>: llama-3.1-8b on 2 cards, 4 engines, 32 users, prompt 4096. <b>Cell C</b>: llama-3.1-8b on 2 cards, 4 engines, 8 users, prompt 1024 (the control).",
    "<b>TPS</b>: decode tokens per second per user. <b>TTFT</b>: time to first token.",
    "<b>Pilot run</b>: a run with tron's own attention timers. It gives the layer time and is not counted as a rate. "
    "<b>Layer time</b>: the time of one software-attention layer (a model layer in which the CPU computes the attention), in microseconds (us).",
    "<b>Scan</b>: one pilot run per setting, in random order. A scan decides nothing. It selects settings for a test with fresh runs.",
    "<b>T</b>: the limit of a cell for a difference of layer times. It is the layer time that equals half of the nightly loss: 2.6 us in cell G and 5.3 us in cell L.",
    "<b>Pilot comparison</b>: 4 fresh pairs of pilot runs (once 4 more when it is open), with the 97.5 % interval of the paired differences. "
    "Verdicts: \"differs\" (the whole interval is outside ±T), \"same\" (the whole interval is inside ±T), \"open\" (all other cases).",
    "<b>Counted pass</b>: every arm runs a cell once, with the read-out of the nightly test and no measurement tool. "
    "<b>Arm</b>: one file under test with its environment. <b>D</b>: the nightly loss of a cell (1.7 % for cell G, 1.1 % for cells L and C). "
    "Verdicts of a counted comparison: \"loss\" (the whole 97.5 % interval is below −D/2), \"no loss of the nightly size\" (the whole interval is above −D/2), \"open\" (the interval contains −D/2).",
    "<b>H0</b>: the hypothesis that the offsets of the two work arrays cause the slow positions. "
    "<b>H1</b>: the hypothesis that nightly file y has a position at which it is as fast as nightly file x in cell L.",
    "<b>Build G</b>, <b>build I</b>: two more experimental builds, made for the Intel result of section 8. They are never merged.",
    "<b>Build S</b>: the second candidate. It applies the change to kv_mul 16 only (form 1 of decision 2 of the plan), so llama-3.1-8b keeps the kernel of tron main.",
    "<b>AMX</b>: the tile-matrix instructions of the Intel CPU. tron uses them for the attention on full blocks of 64 tokens when the CPU has them. "
    "<b>AMX off</b>: a run with <code>TRON_AMX_DISABLE=1</code>, in which tron does not use them.",
    "<b>kv_mul</b>: the number of query heads per key-value head of a model shape: 16 for Muse Glimmer and 4 for llama-3.1-8b.",
    "<b>Checks A1 to A12</b>: the acceptance checks of section 6 of the plan. <b>Fast setting</b>, <b>slow setting</b>: the glibc settings at which build M is "
    "fastest and slowest in a cell, selected from an exploring scan.",
    "<b>Two-sided comparison</b>: a counted comparison that is \"stable\" when its whole 97.5 % interval is inside −D/2 to +D/2. The control cell C is always read this way.",
    "<b>Stop point</b>: a case in which the handoff tells me to stop that line of work and to report to jhan.",
    "<b>Batch job</b>: a job that the batch scheduler of the company starts on a machine for another account.",
    "<b>est.</b>: estimate.",
]

# (step, what it is, state, result so far)
STEPS = [
    ("S0", "Prepare: machine, files, source, build machine", "done",
     "Machine T is andoria-11. tron main is the commit of the slow nightly. The build from sw-dev-01 equals our earlier build, "
     "and it runs on andoria-11 and on delphi-3b35."),
    ("S1a", "Sampled positions of both nightly files in cell L", "done", "File x at 384, file y at 2304, as the plan predicted."),
    ("S1b", "Scan of both nightly files over 64 positions in cell L", "done",
     "Both files move by 56 us and 57 us over the positions. Position 384 is selected for file y."),
    ("S1c", "Counted test of H1 in cell L", "done",
     "H1 is confirmed after 8 passes: nightly file y shows the loss of the nightly size against nightly file x, the move of its stack makes it faster, "
     "and the moved file y shows no loss of the nightly size against file x. See section 3."),
    ("S2", "Build E (each array at an offset that is set at start)", "done", "Built and checked. See section 4."),
    ("S3", "Controlled tests of H0 with build E", "done",
     "H0 is confirmed for Muse Glimmer. The offset of the score array counts in llama-3.1-8b too. With the arrays at their chosen offsets, "
     "build E does not depend on the stack position in either model. See section 5."),
    ("S4", "Constants, base build and fixed build", "done",
     "Constants: offset 2,304 for kv_mul 16 and offset 3,008 for kv_mul 4. The change is a local commit. Checks 1 to 4 pass. Check 5, the profile, shows the same number of executed instructions inside the kernel. See section 6."),
    ("S5", "Counted acceptance on andoria-11", "stop point",
     "Counted passes: every check of cells G and L passes. In the control cell check A5 is not decided after 8 passes. "
     "The repeat of cell G on andoria-07 gives the same verdict for every pair. Check A8 passes. See section 7."),
    ("S6", "Second stage for llama-3.1-8b", "not run", "Not needed so far: no check of cell L fails in step S5."),
    ("S7", "Intel check on delphi-3b35", "stop point",
     "Muse Glimmer passes check A11. llama-3.1-8b with AMX on is open after 8 passes and shows a loss of 0.2 % to 1.0 %. On 2026-11-30 jhan asked for a draft PR of build S instead (step S8). See section 8."),
    ("S8", "Pull request", "partly done", "jhan's go of 2026-11-30 names the fix for Muse Glimmer only (build S). Its branch is pushed, and draft PR 5666 of tron is open with the label <code>Skip benchmarks</code> [Ref30]. The draft has no label <code>Run CI</code>, so the build and test jobs of the default CI are skipped. The legacy CMake run of the CI has not run. See sections 9 and 13."),
    ("extra", "Build S: form 1 of decision 2 as a second candidate", "stop point",
     "The listing, the unit tests, the same-tokens runs on both machines, S4 check 4 and the checks A8 and A11 pass. Counted passes on andoria-11: cells L and C pass every check that applies (4 passes). "
     "In cell G the checks A1 and A3 to A7 pass after 8 passes. Check A2, which reads the base build alone, is not decided. See section 9."),
    ("extra", "Build I: pilot tests of a form without a page-aligned frame", "done",
     "Leads, no acceptance. On the AMD machine build I is as fast as build F within T in both cells. With Muse Glimmer its layer time does not depend on the stack position. "
     "With llama-3.1-8b it is slower at its slowest setting than at its fastest, and the size of that difference against T is open. See section 10."),
]

S0_HTML = """
<h3>The AMD test machine (machine T)</h3>
<p>The handoff gives six machines in jhan's order and four tests. The first machine that passes all four is machine T [Ref1].</p>
<div class="scroll"><table>
<tr><th>Machine</th><th>Reachable</th><th>Somebody uses it</th><th>Needs of the plan</th><th>Memory for cell L</th><th>Result</th></tr>
<tr><td style="white-space:nowrap">andoria-07</td><td>yes</td><td>no login, no engine, all cards closed</td><td>met</td><td>fails: one CPU socket still has 172.7 GiB (the bad memory module is still there). Stored read throughput: 234 GB/s and 214 GB/s.</td><td>Not machine T. It can be the second machine for cell G.</td></tr>
<tr><td style="white-space:nowrap">andoria-11</td><td>yes</td><td>no login, no engine, all cards closed. One batch job of another account (a simulation on 1 CPU) ran from 18:40 to about 19:08.</td><td>met</td><td>passes by the stored values: 364 GB/s and 359 GB/s</td><td><span class="pill ok">machine T</span></td></tr>
</table></div>
<ul>
<li>The other four machines of the list were not contacted, because the second machine passed.</li>
<li>andoria-11 is a worker of the batch scheduler. A job of another account can start there at any time. Section "Load of the machines" says how the runs handle this.</li>
</ul>
<h3>The build machine check (S0 item 6)</h3>
<p>The plan builds on sw-dev-01. It first checks that a build of the slow commit from there equals our earlier build Y from delphi-3b35 [Ref3].</p>
<div class="scroll"><table>
<tr><th>Item</th><th>Build Y (delphi-3b35)</th><th>Build M (sw-dev-01)</th><th>Result</th></tr>
<tr><td>Muse Glimmer kernel</td><td class="n">13,181 bytes, 2,316 instructions, frame 13,824 bytes</td><td class="n">13,181 bytes, 2,316 instructions, frame 13,824 bytes</td><td><span class="pill ok">every instruction equal</span></td></tr>
<tr><td>llama-3.1-8b kernel</td><td class="n">12,962 bytes, 2,258 instructions, frame 10,752 bytes</td><td class="n">12,962 bytes, 2,258 instructions, frame 10,752 bytes</td><td><span class="pill ok">every instruction equal</span></td></tr>
<tr><td>Thread-local storage block</td><td class="n">16,497 bytes</td><td class="n">16,497 bytes</td><td><span class="pill ok">equal</span></td></tr>
<tr><td>Machine code of the whole file</td><td class="n">36,155,408 bytes</td><td class="n">36,155,408 bytes</td><td><span class="pill ok">equal size</span></td></tr>
<tr><td>Constant data of the whole file</td><td class="n">4,153,333 bytes</td><td class="n">4,175,413 bytes</td><td>22,080 bytes larger: the source paths of the tree are longer. So code addresses are shifted by 22,080 bytes.</td></tr>
<tr><td>Same tokens on delphi-3b35 (1 user, temperature 0, 256 tokens)</td><td colspan="2">Muse Glimmer and llama-3.1-8b, each with AMX on and with AMX off: 4 settings</td><td><span class="pill ok">identical in all 4</span></td></tr>
<tr><td>Short run of build M on andoria-11 (one pilot run per cell)</td><td colspan="2">Complete in cells G and L. Every engine process ran the file with sha256 <code>b2f272b7a728b502</code>. Layer time, as a lead: 221.3 us in cell G and 981.9 us in cell L.</td><td><span class="pill ok">runs</span></td></tr>
</table></div>
<ul>
<li>sw-dev-01 itself runs Ubuntu 24.04, and the test machines run Ubuntu 22.04. So the build runs in the Ubuntu 22.04 container on sw-dev-01.</li>
<li>I installed there the compiler and the libraries that delphi-3b35 has, at the same versions (clang 19.1.7 of the same package build, the C++ library of GCC 12) [Ref3].</li>
<li>One side effect: the package tool upgraded the C library packages of the container from 2.35-0ubuntu3.14 to 2.35-0ubuntu3.18.</li>
</ul>
<h3>Other items of S0</h3>
<ul>
<li><b>Source.</b> tron main is the commit of the slow nightly (<code>d78690dbf6</code>). No commit came after it. So build M and build E have the same base.</li>
<li><b>Files.</b> The nightly files of Nov 25 to Nov 28 and our six earlier builds are in the shared folder. Each sha256 equals its recorded value.</li>
<li><b>Stack margin.</b> A worker has a stack of 8 MiB and uses about 50 KB of it (lowest sampled stack pointer 46,048 to 50,384 bytes below the top, 70 workers of one stored run). The change of the plan adds est. 15 KB per call [Ref4].</li>
</ul>
"""

S1_INTRO = """
<p>When this work started, the nightly loss of llama-3.1-8b with 32 users was not explained. Step S1 asks one question with the nightly files alone:
does nightly file y have a stack position at which it is as fast as nightly file x (hypothesis H1)?
The answer of the counted test S1c, after 8 passes: yes, within the limit of the decision rule.</p>
"""
S1B_TAKE = ("Both files are fast and slow at the same kind of positions. In the {n_ref} reference runs, file y at its default position "
            "(2304) took {ref_y} us and file x at its default position (384) took {ref_x} us: {diff} us more for file y. "
            "At position {sel} file y took {y_sel} us in the scan, and file x took {x_sel} us there. "
            "A scan decides nothing. The counted test S1c tests position {sel} with fresh runs.")
S1B_SKIP_NOTE = ("I copied a file of 155 MB to andoria-11 at 19:34:39, while that run was in its decode phase. "
                 "The point (file x at position 1856) ran again after the scan, as run <code>L__x__p1929</code>.")
S1B_FORM_NOTE = ("The stack frame of the llama-3.1-8b kernel has 10,688 bytes in file x and 10,752 bytes in file y, 64 bytes more [Ref8]. "
                 "So data at a fixed distance from the top of the frame has the same address in file x at position p + 64 and in file y at position p. "
                 "This fits the shift. It is a lead for step S6, and no result.")
S1C_TAKE = {
    "1": ("After 4 passes, two of the three needed results are in. The moved file y is at the rate of file x: {x_t}, and the interval contains 0. "
          "The move makes file y faster: {y_t}. The loss from file x to file y is {x_y}. Its whole interval is below 0, but it is not below the limit, "
          "so this result is open. By the rule, a second block of 4 passes runs once (passes 1405 to 1408) [Ref25]."),
    "2": ("After 8 passes all three needed results are in, so hypothesis H1 is confirmed by its rule. Nightly file y is slower than nightly file x: {x_y}, and the whole interval is below the limit. "
          "The move makes file y faster: {y_t}. The moved file y against file x gives {x_t}. This is \"no loss of the nightly size\". "
          "The interval contains 0 at its upper end, so a small remaining loss below the limit is not excluded. "
          "So a move of the stack alone, with no change of the file, brings nightly file y back to the level of nightly file x in this cell [Ref25]."),
}

S2_HTML = """
<p>Build E is the slow commit with one change: each of the two work arrays lies in a buffer of one memory page plus the array,
and starts at an offset that is read at start. One binary serves every offset, with one frame layout. It is never merged [Ref5].</p>
<div class="scroll"><table>
<tr><th>Check</th><th>Result</th><th>Verdict</th></tr>
<tr><td>Listing: dot-product block, build E against build M</td><td>Muse Glimmer: 23 and 23 instructions, equal apart from address operands. llama-3.1-8b: build E has 1 more instruction (it loads the array pointer).</td><td><span class="pill ok">as designed</span></td></tr>
<tr><td>Listing: fills of whole 64-byte vectors</td><td>96 and 96 (Muse Glimmer), 46 and 46 (llama-3.1-8b). No added fill.</td><td><span class="pill ok">equal</span></td></tr>
<tr><td>Listing: frame</td><td>Aligned to 4,096 bytes. 24,576 bytes (Muse Glimmer) and 16,384 bytes (llama-3.1-8b).</td><td><span class="pill ok">as designed</span></td></tr>
<tr><td>Listing: query vectors of llama-3.1-8b</td><td>In CPU registers, as in build M.</td><td><span class="pill ok">kept</span></td></tr>
<tr><td>Listing: loop per key token</td><td>Muse Glimmer: 3 more instructions and 4 more stack slot accesses than build M. llama-3.1-8b: 2 more accesses. They load the pointers of the two buffers.</td><td><span class="pill open">more than build M</span></td></tr>
<tr><td>Unit tests on the build machine (no AMX)</td><td>3 test programs, builds M and E. Three test cases (their names begin with "attn-stats FUSE leaves") are left out there in both builds: the container lacks the FUSE device. They run and pass on delphi-3b35.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Unit tests on delphi-3b35, with AMX on and with AMX off</td><td>3 test programs, builds M and E: 85 test cases of the model tests, 5 and 1 of the AMX tests.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Same tokens on delphi-3b35</td><td>Builds E, M and Y, both models, AMX on and AMX off.</td><td><span class="pill ok">identical</span></td></tr>
</table></div>
<p>The added pointer loads are the same for every offset. The plan compares build E with itself at different offsets only. Its level against other builds is a lead.</p>
"""

S3_INTRO = """
<p>Step S3 moves one array while the other array and the whole frame stay. It tests H0 before any source of the fix is written.</p>
"""
# The blocks of section 5, in the order of the page. gen_report.py fills the fields in braces from the result file.
#   scan:    file, xname, series [(arm, label, color index: 0 file x, 1 file y, 2 build E)], title, take, T, marks
#   compare: files [(file, label, sub, wanted verdict: "slower", "same" or None)], title, take, T
#   overlay: title, take, frame (the frame byte of s_pages in the llama-3.1-8b kernel of each nightly file)
#   html:    html
A11 = "andoria-11/l2/logs/"
S3_BLOCKS = [
    {"kind": "html", "html": """
<h3>What the scans and the comparisons of this step are</h3>
<ul>
<li><b>S3a</b> is an exploring scan: one pilot run of build E per offset. It selects offsets and decides nothing.</li>
<li><b>S3b</b> is a set of pilot comparisons with fresh runs. They decide whether the offsets of the arrays count.</li>
<li><b>S3c</b> moves the whole stack with the glibc setting while the arrays stay at their chosen offsets. It tests whether other stack data counts.</li>
<li>The rules that select the offsets were fixed in the README before the first point of a scan was read [Ref9].</li>
</ul>"""},
    {"kind": "scan", "file": A11 + "s3a-G-both.json", "xname": "offset of both arrays", "series": [("E", "build E", 2)], "T": 2.6,
     "title": "S3a, cell G (Muse Glimmer): both work arrays at the same offset",
     "marks": [{"x": 2304, "text": "candidate offset 2,304", "series": 2, "row": 0}, {"x": 512, "text": "offset of nightly file y (512)", "series": 1, "row": 1}],
     "take": "At the offsets 0 to 640, build E is 1.5 to 5.3 us slower than at its fastest offset. From 768 to 3,840 it stays within T of the fastest offset. "
             "The reference runs of nightly file y ({ref_y} us) lie at the level of the slow offsets, and those of nightly file x ({ref_x} us) at the level of the fast offsets. "
             "The candidate offset is {cand}, the middle of the fast range {fast_lo} to {fast_hi}."},
    {"kind": "scan", "file": A11 + "s3a-G-s.json", "xname": "offset of s_pages", "series": [("E", "build E", 2)], "T": 2.6,
     "title": "S3a, cell G: s_pages alone moves, dot_q stays at offset 2,048",
     "take": "The score array alone carries the slow zone in this scan: {min} to {max} us over the 8 offsets, with the slow values at 0 to 640."},
    {"kind": "scan", "file": A11 + "s3a-G-q.json", "xname": "offset of dot_q", "series": [("E", "build E", 2)], "T": 2.6,
     "title": "S3a, cell G: dot_q alone moves, s_pages stays at offset 2,048",
     "take": "The copies of the query vectors show no slow zone in this scan: {min} to {max} us over the 8 offsets."},
    {"kind": "compare", "T": 2.6, "title": "S3b, cell G: pilot comparisons with fresh runs (side B is always both arrays at 2,304)",
     "files": [(A11 + "s3b-G-both.json", "both arrays at 512", "against both at 2,304. Needed for H0: slower", "slower"),
               (A11 + "s3b-G-s.json", "s_pages at 512, dot_q at 2,304", "against both at 2,304. Recorded", None),
               (A11 + "s3b-G-q.json", "dot_q at 512, s_pages at 2,304", "against both at 2,304. Recorded", None)],
     "take": "With both arrays at offset 512, build E needs {m0} us more per layer than with both at 2,304 (97.5 % interval {lo0} to {hi0} us, {n0} pairs). "
             "The whole interval lies above T = 2.6 us, so the verdict is \"{v0}\". By the table of the plan, hypothesis H0 is confirmed for Muse Glimmer. "
             "The score array alone gives the same difference ({m1} us, \"{v1}\"). The copies of the query vectors alone give {m2} us (\"{v2}\")."},
    {"kind": "scan", "file": A11 + "s3c-G.json", "xname": "glibc setting", "series": [("E", "build E", 2)], "T": 2.6,
     "title": "S3c, cell G: build E with both arrays at 2,304, over 16 glibc settings (the whole stack moves, the arrays stay)",
     "take": "With both arrays at offset 2,304, build E stays between {min} and {max} us over the 16 glibc settings. "
             "In the scan of 2026-11-28 the same kind of move changed nightly file y by 7.8 us (221.4 to 229.2 us on andoria-07) [Ref11]. "
             "Rule 5 selects setting {slowest} as the slowest ({slowest_us} us) and setting {fastest} as the fastest ({fastest_us} us) for the pilot comparison."},
    {"kind": "compare", "T": 2.6, "title": "S3c, cell G: the slowest against the fastest glibc setting of that scan",
     "files": [(A11 + "s3c-G-compare.json", "glibc setting 3,072 (slowest by rule 5)",
                "against setting 512 (fastest). Needed: same", "same")],
     "take": "Setting 3,072 against setting 512 gives {m0} us (97.5 % interval {lo0} to {hi0} us, {n0} pairs). The whole interval lies inside ±T = 2.6 us, "
             "so the verdict is \"{v0}\". With both arrays at 2,304, build E does not depend on these stack positions."},
    {"kind": "scan", "file": A11 + "s3a-L-s.json", "xname": "offset of s_pages", "series": [("E", "build E", 2)], "T": 5.3,
     "title": "S3a, cell L (llama-3.1-8b, 32 users): s_pages moves (this kernel keeps the query vectors in CPU registers)",
     "marks": [{"x": 3008, "text": "candidate offset 3,008", "series": 2, "row": 0}],
     "take": "The offset of the score array alone moves the layer time between {min} and {max} us. That is 5.5 % of the layer time, and the nightly loss of this cell is 1.1 %. "
             "The longest unbroken range of fast offsets is {fast_lo} to {fast_hi}. Its middle, {cand}, is the candidate offset. "
             "Rule 5 selects {fastest} as the fastest offset ({fastest_us} us) and {slowest} as the slowest ({slowest_us} us)."},
    {"kind": "overlay", "frame": {"x": 2432, "y": 2496},
     "title": "Lead, cell L: build E against the two nightly files at equal offsets of s_pages",
     "take": "The three curves have the same form. In the nightly files the whole stack moves, and in build E only the score array moves. "
             "Correlation of build E with file x: {cx}, with file y: {cy}. Root mean square difference: {rx} us and {ry} us. "
             "So the offset of the score array alone reproduces most of the position effect of this model. This is exploring data, and it decides nothing."},
    {"kind": "compare", "T": 5.3, "title": "S3b, cell L: pilot comparisons with fresh runs (side B is always s_pages at 2,944)",
     "files": [(A11 + "s3b-L-slow.json", "s_pages at 3,712 (slowest by rule 5)", "against 2,944. The comparison of the plan", "slower"),
               (A11 + "s3b-L-cand.json", "s_pages at 3,008 (the candidate)", "against 2,944. Extra check. Needed: same", "same")],
     "take": "With the score array at offset 3,712, build E needs {m0} us more per layer than at 2,944 (97.5 % interval {lo0} to {hi0} us, {n0} pairs). "
             "The whole interval lies above T = 5.3 us, so the verdict is \"{v0}\": the offset of the score array counts in llama-3.1-8b. "
             "The candidate 3,008 against 2,944 gives {m1} us (interval {lo1} to {hi1} us, \"{v1}\"). So 3,008 is the chosen offset of this model."},
    {"kind": "scan", "file": A11 + "s3c-L.json", "xname": "glibc setting", "series": [("E", "build E", 2)], "T": 5.3,
     "title": "S3c, cell L: build E with s_pages at 3,008, over 16 glibc settings (the whole stack moves, the array stays)",
     "take": "With the score array at offset 3,008, build E stays between {min} and {max} us over the 16 glibc settings. "
             "In the scan of step S1b the same kind of move changed nightly file x by 55.7 us and nightly file y by 57.0 us (section 3). "
             "Rule 5 selects setting {slowest} as the slowest ({slowest_us} us) and setting {fastest} as the fastest ({fastest_us} us) for the pilot comparison."},
    {"kind": "compare", "T": 5.3, "title": "S3c, cell L: the slowest against the fastest glibc setting of that scan",
     "files": [(A11 + "s3c-L-compare.json", "glibc setting 4,096 (slowest by rule 5)",
                "against setting 3,840 (fastest). Needed: same", "same")],
     "take": "Setting 4,096 against setting 3,840 gives {m0} us (97.5 % interval {lo0} to {hi0} us, {n0} pairs). The whole interval lies inside ±T = 5.3 us, "
             "so the verdict is \"{v0}\". With the score array at 3,008, build E does not depend on these stack positions."},
    {"kind": "html", "html": """
<h3>Address check of the two scans (the arrays lie where build E was told to put them)</h3>
<div class="scroll"><table>
<tr><th>Cell</th><th>Sampler run</th><th>Configured offsets</th><th>Result</th><th>Verdict</th></tr>
<tr><td>G</td><td><code>G__E__p990</code></td><td class="n">s_pages 704, dot_q 3,136</td><td>133 of 133 workers counted for both arrays. s_pages: 105 workers at distance 0, the others 64 to 192 bytes behind. dot_q: 128 workers at distance 0, the others 64 to 128 bytes behind.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>L</td><td><code>L__E__p990</code></td><td class="n">s_pages 704</td><td>135 of 135 workers have the score stores at distance 0 (53,436 samples). The listing shows no query loads from the stack.</td><td><span class="pill ok">pass</span></td></tr>
</table></div>
<p>A worker that lies behind the offset has no sample of the first values of the array. No worker lies before the offset [Ref10].</p>"""},
]
# ---------------------------------------------------------------- sections after S3
# A section body is HTML text, or a list of blocks like S3_BLOCKS. More kinds of blocks:
#   counted: cell, title, take, rate_axis (min, max, step), heads      (the counted passes of step S5 for one cell)
#   checks:  more [(check, what it asks, result, state)]               (the acceptance checks at a glance)
#   rt:      title, take, rows (a dict with "head", or (file, cell, "tps" or "ttft", label, sub, need, limit))
#   rtscan:  file, title, take                                         (the scan of build M on the Intel machine)
D35 = "delphi-3b35/"
S4_SECTION = [
    {"kind": "html", "html": """
<p>The change is one local commit on the branch <code>jhan-attn-work-array-placement</code> of tron (commit <code>3a2ab20de8</code>, base <code>d78690dbf6</code>, the tip of tron main). This branch is not pushed. The commit itself is the first commit of the pushed branch of build S (section 9) [Ref13].</p>
<div class="scroll"><table>
<tr><th>File</th><th>What changes</th></tr>
<tr><td><code>h/tron/models/self_attention.hpp</code></td><td>A wrapper type <code>page_placed</code>: it is aligned to a memory page and holds unused bytes in front of its value. A table with one offset per measured kv_mul: 2,304 for kv_mul 16 (Muse Glimmer) and 3,008 for kv_mul 4 (llama-3.1-8b). A note that names the measurement. In the kernel, <code>s_pages</code> and <code>dot_q</code> are declared through the wrapper. A kv_mul without a measurement keeps plain locals.</td></tr>
<tr><td><code>t/t_llama_unit.cpp</code></td><td>One test case. It declares the score array at 8 stack depths and checks its offset each time.</td></tr>
</table></div>
<div class="scroll"><table>
<tr><th>Check</th><th>Result</th><th>Verdict</th></tr>
<tr><td>Stand-alone copy of the wrapper and of the test helpers, g++ 11 with warnings as errors, three optimization levels</td><td>The offset holds at all 8 stack depths for both shapes. A value that cannot be copied is built in place.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Does the test fail when the placement breaks?</td><td>Alignment removed: 15 to 16 of 16 checks fail. Unused bytes removed: 16 of 16 checks fail.</td><td><span class="pill ok">it fails</span></td></tr>
<tr><td>Format (clang-format 19.1.7) and the checks of the commit hook, done by hand</td><td>No difference. No whitespace error. The note exists under the name that the code uses.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Build F on sw-dev-01 with clang 19.1.7</td><td>Built in 671 s, 0 compiler warnings in the test programs. rinzler sha256 <code>74400a41b2e205d0</code>. The thread-local storage block has 16,497 bytes, as in build M.</td><td><span class="pill ok">built</span></td></tr>
<tr><td>S4 check 1 (check A9): listing of the Muse Glimmer kernel, build F against build M</td><td>Frame 24,576 bytes, aligned to 4,096 (build M: 13,824, aligned to 64). <code>s_pages</code> at stack pointer + 6,400 and <code>dot_q</code> at stack pointer + 14,592: both at offset 2,304. Dot-product block equal (23 and 23 instructions). Fills of 64-byte vectors: 96 and 96. Loop per key token: 25 stack accesses in both builds. Whole kernel: 399 stack accesses in both builds.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>S4 check 1 (check A9): listing of the llama-3.1-8b kernel</td><td>Frame 16,384 bytes, aligned to 4,096 (build M: 10,752). <code>s_pages</code> at stack pointer + 7,104: offset 3,008. The query vectors stay in the registers zmm0 to zmm15. Dot-product block equal (67 and 67). Fills 46 and 46. Loop per key token: 26 stack accesses in both builds. Whole kernel: 373 in both.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>S4 check 2 (check A12): unit tests of tron</td><td>Build container (no AMX): all pass, and <code>t_llama_unit</code> has 83 test cases in build F against 82 in build M. delphi-3b35 with AMX on and with AMX off: all pass, 86 test cases against 85. The new placement case runs in both places.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>S4 check 3 (check A10), Intel part: same tokens on delphi-3b35</td><td>Builds F, M, E and Y write identical tokens for both models, with AMX on and with AMX off (1 user, temperature 0, 256 tokens).</td><td><span class="pill ok">identical</span></td></tr>
<tr><td>Check A10, AMD part: same tokens on andoria-11</td><td>Builds M and F write identical tokens with runtron for Muse Glimmer (4 cards, prompt 1024) and for llama-3.1-8b (2 cards, prompt 4096), 1 user, temperature 0, 256 tokens [Ref15].</td><td><span class="pill ok">identical</span></td></tr>
<tr><td>S4 check 4: build F against build E at the chosen offsets, on andoria-11</td><td>"same" in both cells. The charts follow below.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>S4 check 5: instruction profile of builds M and F (a diagnosis, no check)</td><td>The kernel executes the same number of instructions per decode step in both builds. The table follows at the end of this section.</td><td><span class="pill ok">no added instruction</span></td></tr>
</table></div>
<ul>
<li><b>A correction of my own tool.</b> The first run of the listing tool reported one more stack slot access in the loop per key token of Muse Glimmer. The instruction is <code>lea rdx,[rsp+0x1900]</code>: it computes the address of <code>s_pages</code> and reads no memory. Build M computes the same address with two instructions that the tool did not count. The tool now counts <code>lea</code> apart. The first output is kept [Ref14].</li>
<li><b>Recorded, not tested:</b> the start address of the Muse Glimmer kernel modulo 64 changed from 0 to 32. For llama-3.1-8b it is 0 in both builds.</li>
</ul>
<p>The commit was made with <code>--no-verify</code>, because the program of the commit hook is not installed on the agent machine. The checks of the hook were done by hand, as the handoff says.</p>
<h3>S4 check 4: is build F as fast as build E at the chosen offsets?</h3>
<p>Build E was the build of the controlled tests. Build F reaches the same offsets through the wrapper type. The check asks for the verdict "same" in a pilot comparison with fresh runs [Ref15].</p>"""},
    {"kind": "compare", "T": 2.6, "title": "S4 check 4, cell G: build F against build E with both arrays at 2,304",
     "files": [(A11 + "s4-G-compare.json", "build F at its default setting", "against build E with both arrays at 2,304. Needed: same", "same")],
     "take": "Build F against build E gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The whole interval lies inside ±T = 2.6 us: \"{v0}\"."},
    {"kind": "compare", "T": 5.3, "title": "S4 check 4, cell L, first queue: noisy by rule 4, its verdict is not used",
     "files": [(A11 + "s4-L-compare.json", "build F at its default setting", "against build E with s_pages at 3,008. Not used", None)],
     "take": "The reference runs of nightly file y span more than T = 5.3 us in this queue, so the queue is noisy by rule 4 of the plan and its verdict is not used. "
             "The difference was {m0} us ({lo0} to {hi0} us). The load records show no process of another account above 18.5 % of one CPU. By rule 4 the queue ran once more."},
    {"kind": "compare", "T": 5.3, "title": "S4 check 4, cell L, the queue once more: build F against build E with s_pages at 3,008",
     "files": [(A11 + "s4-L-rerun-compare.json", "build F at its default setting", "against build E with s_pages at 3,008. Needed: same", "same")],
     "take": "Build F against build E gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The whole interval lies inside ±T = 5.3 us: \"{v0}\". "
             "This queue is not noisy."},
]

S4_SECTION.append({"kind": "html", "html": """
<h3>S4 check 5: what the kernel executes per decode step (a diagnosis, no check)</h3>
<p>12 runs with a profiler, builds M and F alternating at the default setting: 8 profiles per build in each cell, one per engine. Each value is per decode step of one engine, as the mean of the 8 profiles with the range of the single profiles [Ref23].</p>
<div class="scroll"><table>
<tr><th>Cell</th><th>Measure</th><th>Build M</th><th>Build F</th><th>Reading</th></tr>
<tr><td>G</td><td>Instructions inside the kernel</td><td class="n">384.26 million (380.7 to 389.7)</td><td class="n">384.03 million (380.4 to 387.1)</td><td>the same, the ranges overlap</td></tr>
<tr><td>G</td><td>Cycles inside the kernel</td><td class="n">227.20 million (222.1 to 231.2)</td><td class="n">226.28 million (220.9 to 230.1)</td><td>the same, the ranges overlap</td></tr>
<tr><td>G</td><td>Decode rate in the profiled round</td><td class="n">78.44 TPS</td><td class="n">78.28 TPS</td><td>−0.20 %</td></tr>
<tr><td>L</td><td>Instructions inside the kernel</td><td class="n">1,719.21 million (1,710.6 to 1,724.0)</td><td class="n">1,716.26 million (1,712.6 to 1,720.9)</td><td>the same, the ranges overlap</td></tr>
<tr><td>L</td><td>Cycles inside the kernel</td><td class="n">3,193.69 million (3,141.5 to 3,227.3)</td><td class="n">3,280.01 million (3,215.7 to 3,314.2)</td><td>+2.7 %, the ranges overlap</td></tr>
<tr><td>L</td><td>Cycles of the main thread while it waits for the workers (<code>run_joins</code>)</td><td class="n">175.28 million (157.5 to 188.0)</td><td class="n">86.98 million (81.3 to 91.7)</td><td>half, the ranges are apart</td></tr>
<tr><td>L</td><td>Decode rate in the profiled round</td><td class="n">28.36 TPS</td><td class="n">29.42 TPS</td><td>+3.72 %, which fits the counted +3.91 % of section 7</td></tr>
</table></div>
<ul>
<li>The change adds no executed instruction inside the kernel in either cell.</li>
<li>A lead for cell L, not tested: at the slow position of build M the kernel does not use more cycles in total. The main thread waits longer for the last worker. So the slow position seems to hit the slowest part of a layer, and not every worker.</li>
</ul>"""})

S5_LOOKS = ["andoria-11/analysis-s5-look1.json", "andoria-11/analysis-s5-look2.json"]
S5_FINAL = {"L": True}      # cell L was decided at the first look, so no second block runs for it
S7_A11_FILE = D35 + "s7-amxon-look2.json"
S5_ARM_ORDER = "xyMNOHFJKQ"
S5_ARMS = {"G": {"x": "x", "y": "y", "M": "M-default", "N": "M-fast", "O": "M-slow", "H": "M-3968", "F": "F-default", "J": "F-fast", "K": "F-slow", "Q": "F-3968"},
           "L": {"x": "x", "y": "y", "M": "M-default", "N": "M-fast", "F": "F-default", "J": "F-fast"}}
S5_ARMS["C"] = S5_ARMS["L"]
S5_ARM_SUB = {"G": {"x": "nightly file of Nov 25", "y": "nightly file of Nov 26", "M": "build M, default glibc setting", "N": "build M, glibc setting 3,328",
                    "O": "build M, glibc setting 4,352", "H": "build M, setting 3,968: arrays at offset 512", "F": "build F, default glibc setting",
                    "J": "build F, glibc setting 3,328", "K": "build F, glibc setting 4,352", "Q": "build F, glibc setting 3,968"},
              "L": {"x": "nightly file of Nov 25", "y": "nightly file of Nov 26", "M": "build M, default setting (its slow one here)", "N": "build M, glibc setting 3,840",
                    "F": "build F, default glibc setting", "J": "build F, glibc setting 3,840"}}
S5_ARM_SUB["C"] = dict(S5_ARM_SUB["L"], M="build M, default glibc setting")
# (check, pair "<first arm>_<second arm>" or "ttft:<pair>", what the check needs, extra pair that is no check)
S5_ROWS = {
    "G": [("A1", "x_y", "loss", False), ("A2", "N_O", "loss", False), ("A3", "O_K", "above0", False), ("A3", "x_K", "noloss", False),
          ("A4", "F_J", "stable", False), ("A4", "F_K", "stable", False), ("A4", "J_K", "stable", False), ("A5", "x_F", "noloss", False),
          ("A6", "M_F", "noloss", False), ("A6", "N_J", "noloss", False), ("A7", "ttft:M_F", "ttft", False),
          ("extra", "N_H", "loss", True), ("extra", "H_Q", "above0", True), ("extra", "x_Q", "noloss", True), ("extra", "F_Q", "stable", True),
          ("recorded", "y_F", None, False)],
    "L": [("A1", "x_y", None, False), ("A2", "N_M", "loss", False), ("A3", "M_F", "above0", False), ("A3", "x_F", "noloss", False),
          ("A4", "F_J", "stable", False), ("A5", "x_F", "noloss", False), ("A6", "M_F", "noloss", False), ("A6", "N_J", "noloss", False),
          ("A7", "ttft:M_F", "ttft", False), ("recorded", "y_F", None, False)],
    "C": [("control", "x_y", "stable", True), ("A4", "F_J", "stable", False), ("A5", "x_F", "stable", False), ("A6", "M_F", "stable", False),
          ("A6", "N_J", "stable", False), ("A7", "ttft:M_F", "ttft", False), ("recorded", "N_M", None, False), ("recorded", "y_F", None, False)],
}
S5_HEADS = {"A1": "A1: the session shows the nightly loss", "A2": "A2: build M has the loss at its slow setting", "A3": "A3: build F removes that loss",
            "A4": "A4: build F does not depend on the setting", "A5": "A5: build F is at the level of nightly file x", "A6": "A6: build F costs nothing against build M",
            "A7": "A7: TTFT is not longer (a positive value is a longer time)", "extra": "Extra pairs: the arrays of build M at offset 512 (no checks)",
            "control": "Control: the two nightly files (no check)", "recorded": "Recorded, no check"}
S5_CHECK_TEXT = [("A1", "The session shows the nightly loss: nightly file x to nightly file y."),
                 ("A2", "The base build has the loss at its slow setting: M-fast to M-slow."),
                 ("A3", "The change removes the loss where the base build has it: M-slow to F-slow, and x to F-slow."),
                 ("A4", "The fixed build does not depend on the settings: every pair of F-default, F-fast and F-slow."),
                 ("A5", "The fixed build is at the level of the Nov 25 file: x to F-default."),
                 ("A6", "The change costs nothing against its own base: M-default to F-default, and M-fast to F-fast."),
                 ("A7", "TTFT is not longer: M-default to F-default, the whole interval below +1.0 %.")]
S5_SECTION = [
    {"kind": "html", "html": """
<p>Step S5 runs counted passes on andoria-11. In a pass every arm runs a cell once, with the read-out of the nightly test (the decode rate over the generated tokens 896 to 1,024 of each request, 4 rounds per run) and no measurement tool. The order of the arms is drawn at random for every cell and pass, and every run starts fresh engines. The arms, the pairs and what each check needs were written to the README before the first pass ran [Ref17].</p>
<h3>The arms</h3>
<div class="scroll"><table>
<tr><th>Arm</th><th>File</th><th>glibc setting in cell G</th><th>glibc setting in cells L and C</th><th>Where the two work arrays lie in cell G</th></tr>
<tr><td>x</td><td>nightly file of Nov 25 (normal rates)</td><td class="n">default (512)</td><td class="n">default (512)</td><td>not sampled in this step</td></tr>
<tr><td>y</td><td>nightly file of Nov 26 (low rates)</td><td class="n">default (512)</td><td class="n">default (512)</td><td>offset 512 (sampled on 2026-11-28 [Ref11])</td></tr>
<tr><td>M-default</td><td>build M (tron main without the change)</td><td class="n">default (512)</td><td class="n">default (512): the slow setting of these cells</td><td>offset 3,968 (sampled [Ref16])</td></tr>
<tr><td>M-fast</td><td>build M</td><td class="n">3,328</td><td class="n">3,840</td><td>offset 1,152 (by the position formula of the plan)</td></tr>
<tr><td>M-slow</td><td>build M</td><td class="n">4,352</td><td>M-default serves as the slow arm</td><td>offset 128 (by the position formula)</td></tr>
<tr><td>M-3968</td><td>build M</td><td class="n">3,968</td><td>does not run</td><td>offset 512, the offset of nightly file y (sampled [Ref16])</td></tr>
<tr><td>F-default, F-fast, F-slow, F-3968</td><td>build F (the fixed build)</td><td colspan="2">the settings of the four arms of build M</td><td>offset 2,304 by the source, at every setting. The sampler runs of check A8 test this.</td></tr>
</table></div>
<h3>The acceptance checks at a glance</h3>"""},
    {"kind": "checks", "more": [
        ("A8", "The arrays lie where the source says.", "At the default and at the slow setting, the two settings that the plan names, the address check gives \"pass\" in both cells, and the stack pointer runs pass. "
               "One extra run at the setting 3,968 failed the rule by one worker with a sampling time of 8 s, and its repeat with 16 s passes. See the table of the sampler runs below.", "pass"),
        ("A9", "The kernel holds no added fill, copy or stack slot access.", "The listings of both kernels pass (section 6).", "pass"),
        ("A10", "Same tokens.", "Builds M and F write identical tokens on delphi-3b35 with AMX on and with AMX off, and on andoria-11, for both models (section 6).", "pass"),
        ("A11", "The Intel CPU keeps its speed.", "Muse Glimmer passes. llama-3.1-8b with AMX on is open after {a11_n} passes: {a11_m} % (interval {a11_lo} % to {a11_hi} %) (section 8).", "not decided"),
        ("A12", "Unit tests and CI.", "The unit tests pass on the build machine and on delphi-3b35 (section 6). The legacy CMake run of the CI has not run. It is started by hand and needs jhan's go.", "open")]},
    {"kind": "html", "html": """
<h3>S5 item 1: the fast and the slow setting of build M</h3>
<p>An exploring scan of build M over 16 glibc settings selects the settings of the arms. A scan decides nothing: the counted passes use fresh runs.</p>"""},
    {"kind": "scan", "file": A11 + "s5scan-G.json", "xname": "glibc setting", "series": [("M", "build M", 3)], "T": 2.6,
     "title": "S5 item 1, cell G: build M over 16 glibc settings (exploring scan)",
     "take": "Build M stays between {min} and {max} us over the 16 settings. Rule 5 selects setting {fastest} as the fastest ({fastest_us} us) and setting {slowest} as the slowest ({slowest_us} us). "
             "The reference runs of nightly file y took {ref_y} us, and no setting of build M reaches that level. As a lead: steps of 256 bytes put the arrays of build M at the offsets 128, 384 and 640 "
             "of the slow zone, and never at 512, the offset of nightly file y. So the arms M-3968 and F-3968 were added before the passes ran. "
             "A sampler run showed both arrays of build M at offset 512 with the setting 3,968 [Ref16]."},
    {"kind": "scan", "file": A11 + "s5scan-L.json", "xname": "glibc setting", "series": [("M", "build M", 3)], "T": 5.3,
     "title": "S5 item 1, cell L: build M over 16 glibc settings (exploring scan)",
     "take": "Build M moves between {min} and {max} us over the 16 settings, and neighbouring settings differ by up to 51 us. Rule 5 finds one setting whose two neighbours are within T: "
             "{fastest} ({fastest_us} us). It finds no slow setting. The default setting (512) took 982.4 us in this scan and 981.9 us in an earlier run, so the default serves as the slow setting of cells L and C. "
             "Rule 5 did not certify that choice: the neighbour of the default differs from it by 36 us."},
    {"kind": "counted", "cell": "G", "rate_axis": (78.0, 80.5, 0.5), "heads": S5_HEADS,
     "title": "S5 item 3, cell G: Muse Glimmer, 2 engines of 4 cards, 8 users, prompt 1024 (limit −0.85 %)",
     "take": "From nightly file x to nightly file y the decode rate changes by {x_y_m} % ({x_y_lo} % to {x_y_hi} %): the nightly loss shows in this session. "
             "Build M shows the same change from its fast setting to its slow setting ({N_O_m} %), and to the setting that puts its arrays at the offset of file y ({N_H_m} %). "
             "Build F is at the level of file x at the slow setting ({x_K_m} %, interval {x_K_lo} % to {x_K_hi} %) and at the setting 3,968 ({x_Q_m} %). "
             "Against build M at the same setting, build F gives {O_K_m} % at the slow setting and {M_F_m} % at the default setting. {state}"},
    {"kind": "counted", "cell": "L", "rate_axis": (28.5, 30.25, 0.25), "heads": S5_HEADS,
     "title": "S5 item 3, cell L: llama-3.1-8b, 4 engines of 2 cards, 32 users, prompt 4096 (limit −0.55 %)",
     "take": "From nightly file x to nightly file y the decode rate changes by {x_y_m} % ({x_y_lo} % to {x_y_hi} %). From its fast setting to its default setting, build M changes by {N_M_m} %: "
             "the default stack position of build M is a slow one in this cell. At the default setting build F against build M gives {M_F_m} %, "
             "and build F is at the level of file x ({x_F_m} %, interval {x_F_lo} % to {x_F_hi} %). Nightly file y to build F gives {y_F_m} %. {state}"},
    {"kind": "counted", "cell": "C", "rate_axis": (154.5, 156.5, 0.5), "heads": S5_HEADS,
     "title": "S5 item 3, cell C (control): llama-3.1-8b, 4 engines of 2 cards, 8 users, prompt 1024 (limits −0.55 % and +0.55 %)",
     "take": "The nightly shows no loss for this series, and the two nightly files do not differ here ({x_y_m} %). Build F does not differ from file x ({x_F_m} %) "
             "or between its two settings ({F_J_m} %). {state}"},
    {"kind": "html", "html": """
<ul>
<li><b>Three slow runs in the control cell, and check A5 there.</b> 3 of the 48 runs of cell C are slow, each in another arm: build M in pass 5102 (154.909 TPS), build F in pass 5105 (154.649 TPS) and nightly file x in pass 5107 (154.601 TPS). The other runs give 155.8 to 156.3 TPS. In each of the three, both engines of one CPU socket are slow in all 4 rounds, and the engines of the other socket are not. The load records show no process of another account above 11.2 % of one CPU. The cause is not known, and it does not follow a build. These runs widen the interval of x to F-default, so check A5 is open after 8 passes in this cell. The plan runs no third block [Ref17].</li>
<li><b>The tool line "same-build control: NOT good"</b> in the text output reads a pair that this step has not. Machine T has earlier results, so the plan asks for no second copy of file x here. The line is no finding.</li>
<li><b>What these checks cover.</b> The builds of this work hold two models. The nightly package holds all models, so its thread-local storage block and its stack positions differ. The plan calls the nightly after the merge the confirmation (check A13).</li>
</ul>"""},
]

S7_SECTION = [
    {"kind": "html", "html": """
<p>Step S7 asks whether the Intel CPU keeps its speed with the change (check A11). It runs on delphi-3b35, on our half of the machine: 4 cards and the CPUs 96 to 143.
The read-out is the decode rate of runtron for one engine: Muse Glimmer with 8 users and prompt 1024, and llama-3.1-8b with 32 users, prompt 4096 and attention on the CPU.
The rule is the counted comparison of the plan: 4 passes, once 4 more when a cell is open [Ref18].</p>"""},
    {"kind": "rtscan", "file": D35 + "gscan-m.json", "title": "First an exploring scan: build M over 8 glibc settings",
     "take": "The plan runs this scan first, because a difference between two builds cannot be read on a CPU that reacts to the stack position. "
             "Over the 8 settings the rate of build M moves by {spread_glm_on} % (Muse Glimmer) and by {spread_l8b_on} % (llama-3.1-8b) with AMX on. "
             "On the AMD machine the same kind of move changes cell L by 3.7 % (section 7). These are single runs, and they decide nothing."},
    {"kind": "rt", "title": "Check A11: build M to build F on the Intel machine",
     "rows": [{"head": "AMX on: the check"},
              (D35 + "s7-amxon-look1.json", "glm", "tps", "Muse Glimmer, decode rate", "needed: \"no loss of the nightly size\" (limit −0.85 %)", "noloss", None),
              (D35 + "s7-amxon-look2.json", "l8b", "tps", "llama-3.1-8b, decode rate", "needed: \"no loss of the nightly size\" (limit −0.55 %)", "noloss", None),
              (D35 + "s7-amxon-look1.json", "glm", "ttft", "Muse Glimmer, TTFT", "needed: the whole interval below +1.0 %", "ttft", None),
              (D35 + "s7-amxon-look2.json", "l8b", "ttft", "llama-3.1-8b, TTFT", "needed: the whole interval below +1.0 %", "ttft", None),
              {"head": "AMX off (TRON_AMX_DISABLE=1): recorded, no check"},
              (D35 + "s7-amxoff-look1.json", "glm", "tps", "Muse Glimmer, decode rate", "recorded", None, None),
              (D35 + "s7-amxoff-look1.json", "l8b", "tps", "llama-3.1-8b, decode rate", "recorded", None, None)],
     "take": "With AMX on, build F against build M gives {m0} % for Muse Glimmer ({lo0} % to {hi0} %, {n0} passes): no loss of the nightly size. "
             "For llama-3.1-8b it gives {m1} % ({lo1} % to {hi1} %, {n1} passes). That interval does not contain 0, and it contains the limit −0.55 %. "
             "So the check is open after 8 passes and is not decided, and the data show a loss of 0.2 % to 1.0 %. With AMX off the two builds do not differ ({m4} % and {m5} %). "
             "This is a stop point of the handoff. On 2026-11-30 jhan asked for a draft PR of build S (section 9)."},
    {"kind": "html", "html": """
<h3>Diagnosis of the llama-3.1-8b result (leads, no checks of the plan)</h3>
<p>The tests below ran after the stop point was reported. Each one was written to the README before it ran. They use experimental builds that are never merged, and they do not change the branch of build F [Ref19].</p>
<div class="scroll"><table>
<tr><th>Build</th><th>What it is</th><th>Frame of the llama-3.1-8b kernel</th><th>How <code>s_pages</code> gets its offset</th><th>Stack accesses per key token (listing)</th></tr>
<tr><td>M</td><td>tron main</td><td class="n">10,752 bytes, aligned to 64</td><td>not placed: the offset follows the stack position</td><td class="n">26</td></tr>
<tr><td>F</td><td>the fix for both shapes</td><td class="n">16,384 bytes, aligned to 4,096</td><td>the wrapper type: unused bytes in front, and the frame is aligned to a memory page</td><td class="n">26</td></tr>
<tr><td>E</td><td>the experimental build of step S2</td><td class="n">16,384 bytes, aligned to 4,096</td><td>a buffer of one page plus the array, with the offset read at start</td><td class="n">28</td></tr>
<tr><td>G</td><td>build F with the two buffers of the AMX path at offsets that are read at start</td><td class="n">16,384 bytes, aligned to 4,096</td><td>as in build F</td><td class="n">not listed</td></tr>
<tr><td>I</td><td>the same offsets without an aligned frame</td><td class="n">10,496 bytes, aligned to 64</td><td>a buffer of one page plus the array, and the start of the array is computed at run time</td><td class="n">28</td></tr>
</table></div>
<p>In builds F and E the output buffer of the AMX path (<code>amx_o</code>) shares the stack slot of the placed score array and starts at a memory page boundary. That gave the first hypothesis, which build G tested.</p>"""},
    {"kind": "rt", "title": "Diagnosis with AMX on: which builds lose against build M (llama-3.1-8b, and one row for Muse Glimmer)", "checks": False,
     "rows": [{"head": "Builds with the kernel frame aligned to 4,096 bytes"},
              (D35 + "s7-amxon-look2.json", "l8b", "tps", "build M to build F, passes 1 to 8", "the passes of check A11", None, None),
              (D35 + "s7-buildI-m-f.json", "l8b", "tps", "build M to build F, passes 41 to 44", "fresh passes, in one queue with build I", None, None),
              (D35 + "s7-diag-m-e.json", "l8b", "tps", "build M to build E", "s_pages at offset 3,008", None, None),
              (D35 + "s7-tamx-m-g.json", "l8b", "tps", "build M to build G", "AMX buffers at the places of build F", None, None),
              {"head": "Controlled test with one file of build G: only the AMX output buffer moves"},
              (D35 + "s7-tamx-g-h.json", "l8b", "tps", "amx_o from offset 0 to offset 2,496", "hypothesis supported only if the interval is above 0", None, None),
              {"head": "Exploring scan with build G: only the AMX score buffer moves (from offset 2,432)"},
              (D35 + "s7-asscan-g-s08.json", "l8b", "tps", "score buffer to offset 832", "exploring, decides nothing", None, None),
              (D35 + "s7-asscan-g-s16.json", "l8b", "tps", "score buffer to offset 1,664", "exploring, decides nothing", None, None),
              (D35 + "s7-asscan-g-s32.json", "l8b", "tps", "score buffer to offset 3,264", "exploring, decides nothing", None, None),
              {"head": "Build I: the same offsets, frame aligned to 64 bytes"},
              (D35 + "s7-buildI-m-i.json", "l8b", "tps", "build M to build I", "passes 41 to 44", None, None),
              (D35 + "s7-buildI-f-i.json", "l8b", "tps", "build F to build I", "passes 41 to 44", None, None),
              {"head": "Build I, Muse Glimmer (the other cell of check A11)"},
              (D35 + "s7-buildI-glm-m-i.json", "glm", "tps", "build M to build I, Muse Glimmer", "passes 61 to 64", None, None)],
     "take": "Every build with the kernel frame aligned to 4,096 bytes is slower than build M in this cell: build F ({m0} % and {m1} % in two separate sets of passes), "
             "build E ({m2} %) and build G ({m3} %). Moving the AMX output buffer away from the page boundary gives {m4} % ({lo4} % to {hi4} %, 0 inside), so that hypothesis is not supported. "
             "Build I puts the score array at the same offset without the aligned frame. Against build M it gives {m8} % ({lo8} % to {hi8} %, 0 inside), and against build F {m9} %. "
             "So the aligned frame is the lead that holds. It is a lead and no cause: build I also reaches the array through a pointer."},
    {"kind": "html", "html": """
<ul>
<li><b>Same tokens.</b> Builds G and I write the tokens of build M for both models, with AMX on and with AMX off.</li>
<li><b>What build I lacks.</b> Its llama-3.1-8b kernel has 2 more stack accesses per key token than build M, so it would not pass check A9 as it is. It has no test on the AMD machine yet.</li>
<li><b>Insufficient data</b> on which property of the frame costs the time on the Intel CPU: its alignment to 4,096 bytes or its larger size. A build with a larger frame that is aligned to 64 bytes would be the measurement.</li>
<li><b>Load.</b> No start was refused in this step. The section "Load of the machines" gives the load before the runs.</li>
</ul>"""},
]

# The counted passes of step S5, per fixed build: F = the PR branch (the wrapper for both shapes), S = form 1.
CAMPAIGNS = {
    "F": {"looks": S5_LOOKS, "final": S5_FINAL, "arms": S5_ARMS, "arm_sub": S5_ARM_SUB, "order": S5_ARM_ORDER, "rows": S5_ROWS,
          "check_text": S5_CHECK_TEXT, "a11_file": S7_A11_FILE},
}

# ---------------------------------------------------------------- the second candidate: build S (form 1 of decision 2)
SS_ARMS = {"G": {"x": "x", "y": "y", "M": "M-default", "N": "M-fast", "O": "M-slow", "H": "M-3968", "S": "S-default", "U": "S-fast", "V": "S-slow", "W": "S-3968", "F": "F-default"},
           "L": {"x": "x", "y": "y", "M": "M-default", "N": "M-fast", "S": "S-default", "U": "S-fast"}}
SS_ARMS["C"] = SS_ARMS["L"]
SS_ARM_SUB = {"G": {"x": "nightly file of Nov 25", "y": "nightly file of Nov 26", "M": "build M, default glibc setting", "N": "build M, glibc setting 3,328",
                    "O": "build M, glibc setting 4,352", "H": "build M, setting 3,968: arrays at offset 512", "S": "build S, default glibc setting",
                    "U": "build S, glibc setting 3,328", "V": "build S, glibc setting 4,352", "W": "build S, glibc setting 3,968",
                    "F": "build F, default glibc setting"},
              "L": {"x": "nightly file of Nov 25", "y": "nightly file of Nov 26", "M": "build M, default glibc setting", "N": "build M, glibc setting 3,840",
                    "S": "build S, default glibc setting", "U": "build S, glibc setting 3,840"}}
SS_ARM_SUB["C"] = SS_ARM_SUB["L"]
SS_ROWS = {
    "G": [("A1", "x_y", "loss", False), ("A2", "N_O", "loss", False), ("A3", "O_V", "above0", False), ("A3", "x_V", "noloss", False),
          ("A4", "S_U", "stable", False), ("A4", "S_V", "stable", False), ("A4", "U_V", "stable", False), ("A5", "x_S", "noloss", False),
          ("A6", "M_S", "noloss", False), ("A6", "N_U", "noloss", False), ("A7", "ttft:M_S", "ttft", False),
          ("extra", "N_H", "loss", True), ("extra", "H_W", "above0", True), ("extra", "x_W", "noloss", True), ("extra", "S_W", "stable", True),
          ("pair", "F_S", "stable", True), ("recorded", "y_S", None, False)],
    "L": [("A6", "M_S", "noloss", False), ("A6", "N_U", "noloss", False), ("A7", "ttft:M_S", "ttft", False),
          ("recorded", "x_y", None, False), ("recorded", "N_M", None, False), ("recorded", "x_S", None, False), ("recorded", "y_S", None, False),
          ("recorded", "S_U", None, False)],
    "C": [("A6", "M_S", "stable", False), ("A6", "N_U", "stable", False), ("A7", "ttft:M_S", "ttft", False),
          ("recorded", "x_y", None, False), ("recorded", "x_S", None, False), ("recorded", "S_U", None, False)],
}
SS_HEADS = dict(S5_HEADS, A3="A3: build S removes that loss", A4="A4: build S does not depend on the setting", A5="A5: build S is at the level of nightly file x",
                A6="A6: build S costs nothing against build M", recorded="Recorded, no check (in form 1 this kernel keeps its position effect)",
                pair="Extra pair: the two candidates in the same passes (no check)")
SS_CHECK_TEXT = [("A1", "The session shows the nightly loss: nightly file x to nightly file y."),
                 ("A2", "The base build has the loss at its slow setting: M-fast to M-slow."),
                 ("A3", "The change removes the loss where the base build has it: M-slow to S-slow, and x to S-slow."),
                 ("A4", "The fixed build does not depend on the settings: every pair of S-default, S-fast and S-slow."),
                 ("A5", "The fixed build is at the level of the Nov 25 file: x to S-default."),
                 ("A6", "The change costs nothing against its own base: M to S at the default setting and at the fast setting."),
                 ("A7", "TTFT is not longer: M-default to S-default, the whole interval below +1.0 %.")]
CAMPAIGNS["S"] = {"looks": ["andoria-11/analysis-s5S-look1.json", "andoria-11/analysis-s5S-look2.json"], "final": {}, "arms": SS_ARMS, "arm_sub": SS_ARM_SUB,
                  "order": "xyMNOHSUVWF", "rows": SS_ROWS, "check_text": SS_CHECK_TEXT, "a11_file": D35 + "s7-S-look1.json"}
# The repeat of cell G on the second AMD machine (S5 item 5): the arms and rows of campaign F, cell G only.
CAMPAIGNS["F7"] = {"looks": ["andoria-07/analysis-s5-look1.json", "andoria-07/analysis-s5-look2.json"], "final": {}, "arms": S5_ARMS, "arm_sub": S5_ARM_SUB,
                   "order": S5_ARM_ORDER, "rows": {"G": S5_ROWS["G"]}, "check_text": S5_CHECK_TEXT, "a11_file": S7_A11_FILE}
S5_REPEAT_BLOCKS = [
    {"kind": "html", "html": """
<h3>S5 item 4 (check A8): where the arrays of build F lie under load</h3>
<p>These are extra runs with a sampler. The memory sampler stores the data address of sampled instructions, and the address check reads where the score stores and the query loads of every worker lie.
The stack pointer sampler stores the stack pointer of samples inside the kernel. The rule of the address check: "pass" when more than half of the workers have their lowest sample exactly at the expected start, and no worker has it more than 256 bytes behind [Ref22].</p>
<div class="scroll"><table>
<tr><th>Cell and glibc setting</th><th>Memory sampler: <code>s_pages</code></th><th>Memory sampler: <code>dot_q</code></th><th>Stack pointer inside the kernel, modulo 4096</th><th>Verdict</th></tr>
<tr><td>Cell G, default (512)</td><td>expected offset 2,304: 100 of 133 workers at the start, the others 64 to 192 bytes behind</td><td>expected 2,304: 133 of 133 at the start</td><td>0 in 99.9 % to 100.0 % of the samples of each engine</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Cell G, slow setting (4,352)</td><td>106 of 133 at the start, the others 64 to 192 bytes behind</td><td>133 of 133 at the start</td><td>0 in 100.0 % of the samples</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Cell G, setting 3,968 (extra), sampling for 8 s</td><td>108 of 133 at the start, 20 at 64 bytes, 3 at 128, 1 at 256 and 1 at 320 bytes behind</td><td>130 of 133 at the start, 3 at 64 bytes</td><td>not sampled at this setting</td><td><span class="pill bad">fail by the rule</span></td></tr>
<tr><td>Cell G, setting 3,968 (extra), repeat with sampling for 16 s</td><td>128 of 133 at the start, 5 at 64 bytes behind</td><td>133 of 133 at the start</td><td>not sampled at this setting</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Cell L, default (512), the slow setting of this cell</td><td>expected offset 3,008: 135 of 135 workers at the start</td><td>not applicable: the query vectors are in CPU registers</td><td>0 in 100.0 % of the samples</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Cell L, fast setting (3,840)</td><td>135 of 135 at the start</td><td>not applicable</td><td>0 in 100.0 % of the samples</td><td><span class="pill ok">pass</span></td></tr>
</table></div>
<ul>
<li><b>The plan reads check A8 at the default and at the slow setting.</b> Those runs pass in both cells.</li>
<li><b>The extra run at the setting 3,968 fails the rule by one worker.</b> That worker has 89 samples of the score stores, the fewest of the 133 workers (the median is 147), and none in the first 5 lines of 64 bytes. No worker of any run has a sample in front of the expected start.</li>
<li><b>What the listing says.</b> The kernel reaches <code>s_pages</code> at stack pointer + 6,400 in a frame that is aligned to 4,096 bytes. So the offset is 2,304 in every call, whatever the glibc setting is.</li>
<li><b>The test of that miss.</b> Hypothesis: the miss is a gap of the sampling. The prediction was written down before the repeat: with twice the sampling time the run passes. The repeat with 16 s gives "pass", with no worker more than 64 bytes behind the start. Only the sampling time changed between the two runs.</li>
</ul>
<h3>S5 item 5: the repeat of cell G on a second machine (andoria-07)</h3>
<p>The plan repeats cell G on the optional second AMD machine when that machine is free. andoria-07 had no login and no engine. It has the same CPU model and the same C library as andoria-11.
The arms and the glibc settings are those of machine T. Two sampler runs first showed that the arrays of build M lie at the same offsets there (512 at the setting 3,968, and 3,968 at the default) [Ref20].
The acceptance checks are read on machine T. This repeat shows whether a second machine gives the same differences. No rate of one machine is compared with a rate of the other.</p>"""},
    {"kind": "counted", "campaign": "F7", "cell": "G", "rate_axis": (76.5, 80.5, 0.5), "heads": S5_HEADS,
     "title": "Repeat on andoria-07, cell G: Muse Glimmer, 2 engines of 4 cards, 8 users, prompt 1024 (limit −0.85 %)",
     "take": "On the second machine, from nightly file x to nightly file y the decode rate changes by {x_y_m} % ({x_y_lo} % to {x_y_hi} %). "
             "Build M changes by {N_O_m} % from its fast to its slow setting, and by {N_H_m} % to the setting with its arrays at the offset of file y. "
             "Build F against file x gives {x_F_m} % at the default setting and {x_K_m} % at the slow setting. Build F against build M gives {O_K_m} % at the slow setting and {M_F_m} % at the default setting. {state} "
             "The slow positions cost more on this machine than on andoria-11. Every pair has the verdict that it has on machine T."},
]
S_SECTION = [
    {"kind": "html", "html": """
<p>Check A11 is not decided for llama-3.1-8b with build F (section 8). Decision 2 of the plan names a fallback for the case that the llama-3.1-8b checks do not all pass.
It is form 1: the wrapper for kv_mul 16 only, so that llama-3.1-8b keeps the kernel that it has in tron main. Build S is that form.
It is a second candidate beside build F. On 2026-11-30 jhan asked for a draft PR of this form. It is draft PR 5666 of tron [Ref21] [Ref30].</p>
<div class="scroll"><table>
<tr><th>Item</th><th>Result</th><th>Verdict</th></tr>
<tr><td>Source</td><td>Branch <code>jhan-attn-work-array-placement-kv16</code>, commit <code>986cdca562</code> on top of the commit of build F. The entry of kv_mul 4 leaves the table of offsets. The note in the source gives the measured fast offset of kv_mul 4 and the reason why it is not used. The placement test covers kv_mul 16. The branch is pushed since 2026-11-30 with one more commit, <code>79d3115d23</code>, which adds the changelog fragment of the PR.</td><td><span class="pill ok">pushed, draft PR 5666</span></td></tr>
<tr><td>Build S on sw-dev-01 with clang 19.1.7</td><td>Built in 583 s. rinzler sha256 <code>197563b6ffaf52c0</code>. The thread-local storage block has 16,497 bytes, as in builds M and F.</td><td><span class="pill ok">built</span></td></tr>
<tr><td>Listing of the llama-3.1-8b kernel, build S against build M (the unchanged shape)</td><td>Equal: 2,258 of 2,258 instructions when only jump targets and addresses relative to the instruction are masked. The same size (12,962 bytes), the same frame (10,752 bytes, aligned to 64), and <code>s_pages</code> at stack pointer + 2,496 in both. The start address of the kernel modulo 64 is 48 in build S and 0 in build M.</td><td><span class="pill ok">equal kernel</span></td></tr>
<tr><td>Listing of the Muse Glimmer kernel (check A9)</td><td>Against build M: the same numbers as build F (frame 24,576 bytes aligned to 4,096, dot-product block 23 and 23, fills 96 and 96, loop per key token 25 and 25 stack accesses, whole kernel 399 and 399). Against build F: equal, 2,314 of 2,314 instructions, at the same start address.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Unit tests (check A12)</td><td>Build container: all pass. <code>t_llama_unit</code> has 83 test cases in build S against 82 in build M. delphi-3b35 with AMX on and with AMX off: all pass, 86 test cases against 85.</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Same tokens on delphi-3b35 (check A10, Intel part)</td><td>Build S writes the tokens of builds M, F, E, G, I and Y for both models, with AMX on and with AMX off.</td><td><span class="pill ok">identical</span></td></tr>
<tr><td>Same tokens on andoria-11 (check A10, AMD part)</td><td>Build S writes the tokens of build M for Muse Glimmer at prompt 1024 and for llama-3.1-8b at prompt 4096 (1 user, temperature 0, 256 tokens) [Ref24].</td><td><span class="pill ok">identical</span></td></tr>
<tr><td>S4 check 4 on andoria-11, cell G</td><td>Build S against build E with both arrays at offset 2,304: the layer times do not differ (chart below).</td><td><span class="pill ok">same</span></td></tr>
<tr><td>Counted passes on andoria-11 (checks A1 to A7)</td><td>136 runs, no refused and no void run. The arms are those of section 7 with build S in place of build F, and cell G also runs build F at the default setting. Cells L and C (4 passes) pass every check that applies to an unchanged shape. Cell G (8 passes) passes the checks A1 and A3 to A7. Check A2 reads the base build alone, and it is not decided: build M changes by −1.19 % from its fast to its slow setting (interval −1.58 % to −0.80 %), and "loss" needs the whole interval below −0.85 % [Ref27].</td><td><span class="pill open">A2 not decided</span></td></tr>
<tr><td>Sampler runs on andoria-11 (check A8)</td><td>Cell G: the address check passes at the default setting, at the slow setting and at the setting 3,968, and both stack pointer runs pass. At the slow setting the first run, with a sampling time of 8 s, failed the rule by one worker. Its repeat with 16 s passes, as predicted before the run. Cell L: the stack position inside the kernel is equal in builds M and S at both settings (table below) [Ref28].</td><td><span class="pill ok">pass</span></td></tr>
</table></div>
<p><b>A side result for hypothesis H4 of the plan.</b> Builds M and S hold the same llama-3.1-8b kernel at two start addresses (0 and 48 modulo 64), with an equal thread-local storage block. The plan's test T-code asks for such a pair. So the pair M to S reads whether the start address of the kernel alone changes the rate, on both CPUs.</p>"""},
    {"kind": "rt", "title": "Check A11 for build S: build M to build S on the Intel machine, AMX on",
     "rows": [{"head": "AMX on: the check"},
              (D35 + "s7-S-look1.json", "glm", "tps", "Muse Glimmer, decode rate", "needed: \"no loss of the nightly size\" (limit −0.85 %)", "noloss", None),
              (D35 + "s7-S-look1.json", "l8b", "tps", "llama-3.1-8b, decode rate", "needed: \"no loss of the nightly size\" (limit −0.55 %)", "noloss", None),
              (D35 + "s7-S-look1.json", "glm", "ttft", "Muse Glimmer, TTFT", "needed: the whole interval below +1.0 %", "ttft", None),
              (D35 + "s7-S-look1.json", "l8b", "ttft", "llama-3.1-8b, TTFT", "needed: the whole interval below +1.0 %", "ttft", None),
              {"head": "AMX off (TRON_AMX_DISABLE=1): recorded, no check"},
              (D35 + "s7-S-amxoff-look1.json", "glm", "tps", "Muse Glimmer, decode rate", "recorded", None, None),
              (D35 + "s7-S-amxoff-look1.json", "l8b", "tps", "llama-3.1-8b, decode rate", "recorded", None, None)],
     "take": "With AMX on, build S against build M gives {m0} % for Muse Glimmer ({lo0} % to {hi0} %, {n0} passes) and {m1} % for llama-3.1-8b ({lo1} % to {hi1} %, {n1} passes). Both intervals contain 0 and lie above their limits, so check A11 passes for build S. The TTFT differences are {m2} % and {m3} %, and both intervals lie below +1.0 %. The llama-3.1-8b kernel of build S is the kernel of build M at another start address. So this pair also shows that the start address alone does not change the rate on the Intel CPU by the nightly size. With AMX off the two builds give {m4} % and {m5} %."},
]

SS_HEADS_G = dict(SS_HEADS, recorded="Recorded, no check")
# The two parts of the sampler text of build S that change with the repeat run G__S__p7206.
S_A8_REPEAT_ROW = ('<tr><td>Cell G, slow setting (4,352), repeat with sampling for 16 s</td><td>129 of 133 at the start, 4 at 64 bytes behind</td>'
                   '<td>132 of 133 at the start, 1 at 64 bytes</td><td>not sampled in this run</td><td><span class="pill ok">pass</span></td></tr>')
S_A8_TEST_ITEM = ("<li><b>The test of that miss.</b> Hypothesis: the miss is a gap of the sampling. The prediction was written down before the repeat: with a sampling time of 16 s the run passes. "
                  "The repeat gives \"pass\": 129 of 133 workers have their lowest sample at the start, and the other 4 are 64 bytes behind. Only the sampling time changed between the two runs. "
                  "The run has 40,530 samples of the score stores, against 19,224 in the run of 8 s.</li>")
# The checks of build S after A7: (check, what it asks, result, state). The state of A8 changes with the repeat run.
S_MORE = [
    ("A8", "The arrays lie where the source says.", "Cell G: the address check passes at the default setting, at the slow setting and at the setting 3,968, and both stack pointer runs pass. "
           "At the slow setting the first run, with a sampling time of 8 s, failed the rule by one worker. The repeat with 16 s passes, as predicted before the run. "
           "Cell L, the unchanged shape: the stack position inside the kernel is equal in builds M and S at both settings. See the table of the sampler runs below.", "pass"),
    ("A9", "The kernel holds no added fill, copy or stack slot access.", "The listing of the Muse Glimmer kernel passes. The llama-3.1-8b kernel equals the one of build M (table above).", "pass"),
    ("A10", "Same tokens.", "Builds M and S write identical tokens on delphi-3b35 with AMX on and with AMX off, and on andoria-11, for both models (table above).", "pass"),
    ("A11", "The Intel CPU keeps its speed.", "Both models pass. llama-3.1-8b with AMX on: {a11_m} % (interval {a11_lo} % to {a11_hi} %, {a11_n} passes). See the chart above.", "pass"),
    ("A12", "Unit tests and CI.", "The unit tests pass on the build machine and on delphi-3b35 (table above). On draft PR 5666 the build and test jobs of the default CI are skipped, because the PR is a draft without the label Run CI. The legacy CMake run of the CI has not run. It is started by hand and needs jhan's go.", "open")]
# The sampler runs of build S and the status of llama-3.1-8b with form 1. The numbers of this text come from the files of [Ref27] and [Ref28].
S_AFTER = [
    {"kind": "html", "html": """
<h3>Check A8 for build S: where the arrays lie under load</h3>
<p>The sampler runs and the rule of the address check are those of section 7. For the unchanged shape the plan replaces check A8: the sampled stack position inside the llama-3.1-8b kernel must be equal in builds M and S [Ref28].</p>
<div class="scroll"><table>
<tr><th>Cell and glibc setting</th><th>Memory sampler: <code>s_pages</code></th><th>Memory sampler: <code>dot_q</code></th><th>Stack pointer inside the kernel, modulo 4096</th><th>Verdict</th></tr>
<tr><td>Cell G, default (512)</td><td>expected offset 2,304: 99 of 133 workers at the start, the others 64 to 192 bytes behind</td><td>expected 2,304: 133 of 133 at the start</td><td>0 in 99.9 % to 100.0 % of the samples of each engine</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Cell G, slow setting (4,352), sampling for 8 s</td><td>106 of 133 at the start, 20 at 64 bytes, 3 at 128, 3 at 192 and 1 at 320 bytes behind</td><td>131 of 133 at the start, 2 at 64 bytes</td><td>0 in 100.0 % of the samples</td><td><span class="pill bad">fail by the rule</span></td></tr>
__S_A8_REPEAT_ROW__
<tr><td>Cell G, setting 3,968 (extra)</td><td>107 of 133 at the start, the others 64 to 192 bytes behind</td><td>131 of 133 at the start, 2 at 64 bytes</td><td>not sampled at this setting</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>Cell L, default (512), the slow setting of this cell</td><td colspan="2">not sampled: this kernel is the kernel of build M</td><td>build M: 1,664 in 100.0 % of the samples of all 4 engines. Build S: 1,664 in 100.0 % of the samples of all 4 engines</td><td><span class="pill ok">equal</span></td></tr>
<tr><td>Cell L, fast setting (3,840)</td><td colspan="2">not sampled</td><td>build M: 2,432 in 100.0 % of the samples of all 4 engines. Build S: 2,432 in 100.0 % of the samples of all 4 engines</td><td><span class="pill ok">equal</span></td></tr>
</table></div>
<ul>
<li><b>One run fails the rule by one worker.</b> At the slow setting one worker of 133 has its lowest sampled score store 320 bytes behind the start of <code>s_pages</code>, and the rule allows 256 bytes. That worker has 117 samples of the score stores. None of them lies in the first 5 lines of 64 bytes.</li>
<li><b>The same miss occurred with build F</b> at the setting 3,968, and its repeat with twice the sampling time passed (section 7). The Muse Glimmer kernels of builds F and S are equal instruction for instruction.</li>
__S_A8_TEST_ITEM__
<li><b>The stack pointer runs pass at both settings.</b> The kernel frame is aligned to a memory page in at least 99.9 % of the samples, and the listing puts <code>s_pages</code> at a constant distance from the stack pointer.</li>
</ul>
<h3>llama-3.1-8b with form 1: the recovery status</h3>
<p>Form 1 leaves the llama-3.1-8b kernel as it is in tron main. So the checks A2 to A5 do not apply to this model with build S. The plan asks for its recovery status apart: the result of step S1c and the state of step S6.</p>
<ul>
<li><b>Result of S1c.</b> Hypothesis H1 is confirmed after 8 passes. The loss of nightly file y in cell L follows the stack position: a move of its stack alone brings it to the level of nightly file x within the limit of the rule (section 3) [Ref25].</li>
<li><b>State of S6.</b> Step S6 did not run. The plan starts it when a check of cell L fails in step S5, when step S3b gives "same" or the opposite sign, or when no offset can be selected. None of these occurred, and with build F every check of cell L passes (section 7).</li>
<li><b>What form 1 leaves as it is.</b> On the AMD CPU the model keeps its dependence on the stack position. From the default setting to the fast setting, build S changes by +4.03 % in cell L (interval +3.79 % to +4.27 %). At the default setting build S is 3.75 % slower than nightly file x (interval −3.95 % to −3.56 %). Build M is at the level of build S there: build M to build S gives −0.11 % [Ref27].</li>
<li><b>Hypothesis, not tested:</b> a nightly package built from form 1 keeps the nightly loss of this model. Form 1 changes neither the thread-local storage block nor the llama-3.1-8b kernel, so the kernel should stay at the stack position of nightly file y. The nightly after the merge is the measurement.</li>
<li><b>A side result for hypothesis H4 (the place of the code counts).</b> Builds M and S hold the same llama-3.1-8b kernel at the start addresses 0 and 48 modulo 64, with an equal thread-local storage block and an equal sampled stack position. In cell L build M to build S gives −0.11 % (−0.33 % to +0.12 %) at the default setting and +0.07 % (−0.24 % to +0.37 %) at the fast setting [Ref27]. Both intervals contain 0 and lie inside the limits −0.55 % and +0.55 %. So the start address alone does not change the decode rate of this cell by the nightly size. The plan's test T-code reads layer times in a pilot comparison. This reading uses counted passes, so it is a side result. The array offsets were not sampled for this pair. They follow from the equal stack position and the equal listing.</li>
</ul>""".replace("__S_A8_REPEAT_ROW__", S_A8_REPEAT_ROW).replace("__S_A8_TEST_ITEM__", S_A8_TEST_ITEM)},
]
S_SECTION += [
    {"kind": "compare", "T": 2.6, "title": "S4 check 4 for build S, cell G: build S against build E with both arrays at 2,304",
     "files": [(A11 + "s4S-G-compare.json", "build S at its default setting", "against build E with both arrays at 2,304. Needed: same", "same")],
     "take": "Build S against build E gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The whole interval lies inside ±T = 2.6 us: \"{v0}\". "
             "So the wrapper of build S costs no layer time against the experimental build with the arrays at the same offset [Ref26]."},
    {"kind": "html", "html": """
<h3>The acceptance checks of build S at a glance</h3>
<p>For the changed shape (cell G) every check applies. For the unchanged shape (cells L and C) the plan drops the checks A2 to A5 and reads check A6 at both settings.</p>"""},
    {"kind": "checks", "campaign": "S", "more": S_MORE},
    {"kind": "counted", "campaign": "S", "cell": "G", "rate_axis": (78.0, 80.5, 0.5), "heads": SS_HEADS_G,
     "title": "Build S, cell G: Muse Glimmer, 2 engines of 4 cards, 8 users, prompt 1024 (limit −0.85 %)",
     "take": "From nightly file x to nightly file y the decode rate changes by {x_y_m} % ({x_y_lo} % to {x_y_hi} %). "
             "Build M changes by {N_O_m} % from its fast setting to its slow setting, and by {N_H_m} % to the setting with its arrays at the offset of file y. "
             "Build S against nightly file x gives {x_S_m} % at the default setting and {x_V_m} % at the slow setting ({x_V_lo} % to {x_V_hi} %). "
             "Build S against build M gives {O_V_m} % at the slow setting and {M_S_m} % at the default setting. "
             "Build F to build S in the same passes gives {F_S_m} % ({F_S_lo} % to {F_S_hi} %). {state}"},
    {"kind": "counted", "campaign": "S", "cell": "L", "rate_axis": (28.5, 30.25, 0.25), "heads": SS_HEADS,
     "title": "Build S, cell L: llama-3.1-8b, 4 engines of 2 cards, 32 users, prompt 4096 (limit −0.55 %)",
     "take": "In form 1 the llama-3.1-8b kernel is the kernel of build M, so only the checks A6 and A7 apply in this cell. "
             "Build M to build S gives {M_S_m} % ({M_S_lo} % to {M_S_hi} %) at the default setting and {N_U_m} % ({N_U_lo} % to {N_U_hi} %) at the fast setting. "
             "Recorded: nightly file x to nightly file y gives {x_y_m} %, and build S changes by {S_U_m} % from its default setting to its fast setting. {state}"},
    {"kind": "counted", "campaign": "S", "cell": "C", "rate_axis": (154.5, 156.5, 0.5), "heads": SS_HEADS,
     "title": "Build S, cell C (control): llama-3.1-8b, 4 engines of 2 cards, 8 users, prompt 1024 (limits −0.55 % and +0.55 %)",
     "take": "Build M to build S gives {M_S_m} % ({M_S_lo} % to {M_S_hi} %) at the default setting and {N_U_m} % ({N_U_lo} % to {N_U_hi} %) at the fast setting. {state}"},
]
S_SECTION += S_AFTER

S5_SECTION[-1:-1] = S5_REPEAT_BLOCKS      # the repeat stands before the closing notes of section 7

# Pilot tests of build I on the AMD test machine: extra work, a lead for the decision on the form. The section shows
# when its first result file exists.
I_SECTION = [
    {"kind": "html", "html": """
<p>Build I is the experimental build of section 8. It puts the work arrays at the offsets of build F without a kernel frame that is aligned to a memory page:
each kernel computes the place of its arrays at run time. On the Intel machine it shows no loss for llama-3.1-8b.
These pilot tests ask whether build I is as fast as build F on the AMD machine, and whether it depends on the stack position.
They use the timers of tron in pilot runs. They are leads for jhan's decision on the form of the fix, and no acceptance [Ref29].</p>"""},
    {"kind": "compare", "T": 2.6, "title": "Build I, cell G: build I against build F, both at the default setting",
     "files": [(A11 + "i-G-compare.json", "build I at its default setting", "against build F at its default setting", None)],
     "take": "Build I against build F gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The verdict of the rule is \"{v0}\" (T = 2.6 us). \"same\" means that build I is as fast as build F within T."},
    {"kind": "compare", "T": 5.3, "title": "Build I, cell L: build I against build F, both at the default setting",
     "files": [(A11 + "i-L-compare.json", "build I at its default setting", "against build F at its default setting", None)],
     "take": "Build I against build F gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The verdict of the rule is \"{v0}\" (T = 5.3 us). \"same\" means that build I is as fast as build F within T. The whole interval lies above 0 and below T: build I is slower than build F in this cell, by less than the layer time of half of the nightly loss."},
    {"kind": "scan", "file": A11 + "iscan-G.json", "xname": "glibc setting", "series": [("I", "build I", 2)], "T": 2.6,
     "title": "Build I, cell G: 16 glibc settings (exploring scan)",
     "take": "Build I stays between {min} and {max} us over the 16 settings. Rule 5 selects the setting {slowest} as the slowest ({slowest_us} us) and {fastest} as the fastest ({fastest_us} us). A scan decides nothing: the pilot comparison below sets these two settings against each other with fresh runs."},
    {"kind": "compare", "T": 2.6, "title": "Build I, cell G: its slowest setting against its fastest setting",
     "files": [(A11 + "i-G-pos-compare.json", "build I at its slowest setting", "against build I at its fastest setting", None)],
     "take": "The slowest setting against the fastest setting gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The verdict of the rule is \"{v0}\" (T = 2.6 us). \"same\" means that the layer time of build I does not depend on the stack position within T between these two settings."},
    {"kind": "scan", "file": A11 + "iscan-L.json", "xname": "glibc setting", "series": [("I", "build I", 2)], "T": 5.3,
     "title": "Build I, cell L: 16 glibc settings (exploring scan)",
     "take": "Build I takes {min} to {max} us over the 16 settings. That span is larger than T. The settings 2,304 to 3,840 are slower than the other settings. Rule 5 selects the setting {slowest} as the slowest ({slowest_us} us) and {fastest} as the fastest ({fastest_us} us). A scan decides nothing: the pilot comparison below sets these two settings against each other with fresh runs."},
    {"kind": "compare", "T": 5.3, "title": "Build I, cell L: its slowest setting against its fastest setting",
     "files": [(A11 + "i-L-pos-compare.json", "build I at its slowest setting", "against build I at its fastest setting", None)],
     "take": "The slowest setting against the fastest setting gives {m0} us per layer (97.5 % interval {lo0} to {hi0} us, {n0} pairs, {zero0}). The verdict of the rule is \"{v0}\" (T = 5.3 us). \"same\" means that the layer time of build I does not depend on the stack position within T between these two settings. \"open\" means that the interval contains T. The whole interval lies above 0, so build I is slower at its slowest setting than at its fastest setting. Whether the difference is larger than T is not decided. The second block of 4 pairs ran twice, and both queues were noisy by rule 4 (table below), so the comparison stands on its first 4 pairs."},
    {"kind": "html", "html": """
<p>The two noisy blocks, recorded and not used for the verdict [Ref29]:</p>
<div class="scroll"><table>
<tr><th>Block</th><th>Differences of its 4 pairs (slowest minus fastest setting)</th><th>Reference runs of nightly file x</th><th>Reference runs of nightly file y</th><th>By rule 4</th></tr>
<tr><td>Second block</td><td>+8.36, +7.31, +4.95, +8.36 us</td><td>941.8, 942.2, 943.0 us (span 1.2 us)</td><td>952.5, 952.0, 959.7 us (span 7.7 us)</td><td><span class="pill bad">noisy</span></td></tr>
<tr><td>Second block, once more</td><td>+9.28, +9.87, +11.52, +6.57 us</td><td>942.6, 942.5, 942.7 us (span 0.2 us)</td><td>953.3, 949.8, 960.3 us (span 10.4 us)</td><td><span class="pill bad">noisy</span></td></tr>
</table></div>
<ul>
<li><b>All 12 pairs of the three blocks are positive</b> (+2.97 to +11.52 us).</li>
<li><b>In both noisy queues the high run is the last reference run of nightly file y.</b> The reference runs of nightly file x stay within 1.2 us.</li>
<li><b>Insufficient data</b> on why single runs of nightly file y are high. Repeated pilot runs of file y alone, beside runs of file x, would be the measurement.</li>
</ul>"""},
    {"kind": "html", "html": """
<h3>Build I, cell L: where the score array lies at these two settings</h3>
<p>Build I computes the place of <code>s_pages</code> at run time. Two runs with the memory sampler show whether the array lies at offset 3,008 at the slowest and at the fastest setting of the scan.
The prediction was written down before the runs: "pass" for both [Ref29].</p>
<div class="scroll"><table>
<tr><th>glibc setting</th><th>Memory sampler: <code>s_pages</code>, sampling for 16 s</th><th>Verdict</th></tr>
<tr><td>3,584 (slowest by rule 5)</td><td>expected offset 3,008: 135 of 135 workers at the start (116,342 samples)</td><td><span class="pill ok">pass</span></td></tr>
<tr><td>512 (fastest by rule 5)</td><td>135 of 135 workers at the start (116,907 samples)</td><td><span class="pill ok">pass</span></td></tr>
</table></div>
<ul>
<li><b>The array lies where build I puts it, at both settings.</b> So a higher layer time at the slow setting does not come from the place of <code>s_pages</code>.</li>
<li><b>A lead:</b> without a page-aligned frame, the layer time of llama-3.1-8b depends on stack data other than <code>s_pages</code>. The position comparison above shows a difference above 0 and leaves its size against T open. In build F the page-aligned frame keeps every stack slot of the kernel at a constant offset.</li>
<li><b>Insufficient data</b> on which stack data it is. A profile of the kernel at both settings would be the measurement.</li>
</ul>"""},
]

LATER_SECTIONS = [
    ("6. The source change and its checks (step S4)", S4_SECTION),
    ("7. Counted acceptance on the AMD test machine (step S5)", S5_SECTION),
    ("8. Intel check on delphi-3b35 (step S7)", S7_SECTION),
    ("9. The change for Muse Glimmer only (build S), now draft PR 5666", S_SECTION),
    ("10. Pilot tests of build I on the AMD test machine (leads, no acceptance)", I_SECTION),
]

LOAD_INTRO = """
<p>Before every run the script samples the machine for 5 s. It refuses the run when another account is logged in, when a process of
another account uses more than half a CPU, when all CPUs together are more than 0.5 % busy, or when a card is open. A refused run waits and tries again.
New in this work: the script samples the machine once more after the run. A run that ends with a process of another account above the limit is void and runs again.</p>
<p>All refused starts and void runs of andoria-11 fall on 2026-11-28, while a batch job of another account ran. The acceptance passes of step S5 had no refused start, no void run and no failed attempt.</p>
"""

NOT_RUN = [
    "Check A5 is not decided in the control cell after 8 passes: nightly file x to build F gives +0.13 % (interval −0.36 % to +0.62 %), and \"stable\" needs the whole interval inside ±0.55 %. No third block ran, as the plan says [Ref17].",
    "Check A11 is not decided for llama-3.1-8b with AMX on. No third block ran, as the plan says.",
    "Check A2 is not decided in the passes of build S after 8 passes: build M from its fast to its slow setting gives −1.19 % (interval −1.58 % to −0.80 %), and \"loss\" needs the whole interval below −0.85 %. No third block ran, as the plan says [Ref27].",
    "The pilot tests of build I on andoria-11 are done (section 10). They are extra work and leads. Build I has no counted pass, no check A1 to A8 and no unit test of its own on the AMD machine.",
    "The position comparison of build I in cell L is open: +5.73 us (97.5 % interval +1.74 to +9.72 us, 4 pairs) against T = 5.3 us. Its second block ran twice in noisy queues and is not used. No further queue ran, as fixed before the run [Ref29].",
    "The legacy CMake workflow of the CI, the only pipeline that builds the AMX code, has not run. It is started by hand and needs jhan's go. The go of 2026-11-30 names the draft PR only. On draft PR 5666 the build and test jobs of the default CI are skipped: a draft runs them only with the label <code>Run CI</code>, and the agent guide of tron allows that label only on the user's word [Ref30].",
    "Step S3d (a constant stack start for every thread) did not run. The plan asks for it only when S3c gives \"differs\".",
    "Step S6 (the second stage for llama-3.1-8b) did not run. The plan asks for it only when a check of cell L fails in step S5.",
    "No pilot comparison of the steps of the plan needed a second block of 4 pairs: each was decided at its first look. One queue of the plan (S4 check 4, cell L) was noisy and ran once more.",
    "The memory read test of the machines was not repeated. The handoff says to use the stored values while the hardware is unchanged.",
    "andoria-02, andoria-09, andoria-14 and andoria-16 were not contacted.",
    "The stack of the thread that runs the model was not identified. Every thread stack of an engine has 4 MiB or more.",
    "<b>Insufficient data</b> on the processor mechanism behind the slow offsets. It is not a task of this work. "
    "A profile of cache and store events of the kernel at a fast and at a slow offset would be the measurement.",
    "<b>Insufficient data</b> on other models with kv_mul 4 or 16. The offsets were measured with Muse Glimmer and llama-3.1-8b only. "
    "A scan of the offset with each other model would be the measurement.",
    "<b>Insufficient data</b> on the 3 slow runs of the control cell. A record of the clock frequency and of the memory placement of each engine during such a run would be the measurement.",
]

# The forms of the fix side by side, shown before the list of open decisions. Fields in braces come from result files.
DECISION_BLOCKS = [
    {"kind": "candidates", "title": "The forms of the fix side by side", "order": ("F", "S", "I"),
     "heads": ["Build F: the wrapper for both shapes", "Build S: the wrapper for Muse Glimmer only (form 1 of decision 2, draft PR 5666)",
               "Build I: both shapes, no page-aligned frame (experimental)"],
     "pending": {"S_G": "Its counted passes run on andoria-11.", "S_L": "Its counted passes run on andoria-11.",
                 "I_G": "queued on andoria-11.", "I_L": "the runs are in progress on andoria-11.", "I_Gpos": "no result yet", "I_Lpos": "no result yet", "I_glm": "The run is queued on delphi-3b35.",
                 "F7_G": "no result yet."},
     "rows": [
        ("What it changes", {"F": "The kernels of kv_mul 16 and of kv_mul 4 get the wrapper. Their frames are aligned to a memory page.",
                             "S": "The kernel of kv_mul 16 gets the wrapper. The llama-3.1-8b kernel equals the one of build M.",
                             "I": "Both kernels reach the arrays through a pointer that is computed at run time. No frame is aligned to a memory page. It is a test build and no finished source."}),
        ("Muse Glimmer on the AMD machine (cell G)", {"F": "{F_G}<br>Repeat on andoria-07: {F7_G}", "S": "{S_G}", "I": "Pilot comparison against build F: {I_G}"}),
        ("llama-3.1-8b, 32 users, on the AMD machine (cell L)",
         {"F": "{F_L}", "S": "The kernel is unchanged, so the model keeps its position effect and its nightly loss. {S_L}", "I": "Pilot comparison against build F: {I_L}"}),
        ("Does the speed follow the stack position on the AMD machine?",
         {"F": "No, in both models. The settings of build F give the same rate within the limit (check A4, section 7).",
          "S": "Muse Glimmer: no (check A4, section 9). llama-3.1-8b: yes, as in build M. Build S changes by +4.03 % from its default to its fast setting.",
          "I": "Muse Glimmer: no. Slowest against fastest setting: {I_Gpos}.<br>llama-3.1-8b: slowest against fastest setting: {I_Lpos}. The whole interval lies above 0. The score array lies at its offset at both settings. A lead: other stack data count (section 10)."}),
        ("Muse Glimmer on the Intel machine, AMX on (build M to this build)", {"F": "{F_glm}", "S": "{S_glm}", "I": "{I_glm}"}),
        ("llama-3.1-8b on the Intel machine, AMX on (build M to this build)", {"F": "{F_l8b}", "S": "{S_l8b}", "I": "{I_l8b}. A lead, no acceptance."}),
        ("Listing (check A9)", {"F": "Both kernels pass.", "S": "The Muse Glimmer kernel passes. The llama-3.1-8b kernel equals the one of build M.",
                                "I": "Muse Glimmer: no added stack access. llama-3.1-8b: 2 more stack accesses per key token, so it would not pass as it is."}),
        ("What is missing", {"F": "jhan's decision on the Intel result.",
                             "S": "Draft PR 5666 is open. Missing: jhan's decision on check A2, which is not decided, the legacy CMake run, the review, and a later change for llama-3.1-8b, if that model is to be fixed too.",
                             "I": "A source form for a PR, a decision on check A9, and every step of the acceptance. The pilot tests on the AMD machine are leads."}),
     ]},
]

DECISIONS = [
    "<b>Decided by jhan on 2026-11-30.</b> The PR carries the fix for Muse Glimmer only (build S), as a draft: draft PR 5666 of tron [Ref30]. The items below on build F and on build I stay as the record of the other forms. A later change for llama-3.1-8b starts from them.",
    "<b>New, from step S7 (a stop point of the handoff).</b> Build F is 0.2 % to 1.0 % slower than build M on the Intel machine for llama-3.1-8b with AMX on. The choices:"
    "<ul><li>Accept that loss for the gain on the AMD machine.</li>"
    "<li>Change the form of the fix so that the kernel frame is not aligned to 4,096 bytes, as in build I. This needs a finished source, the AMD tests again, and a decision on check A9. "
    "The pilot tests of build I on the AMD machine are leads: it is as fast as build F within T in both cells, and with llama-3.1-8b it is slower at its slowest setting than at its fastest (section 10).</li>"
    "<li>Give the wrapper to Muse Glimmer only (form 1 of decision 2, build S). llama-3.1-8b then stays as it is on both machines. Decision 2 of the plan names this form as the fallback. "
    "Build S passes check A11. On the AMD machine it passes every check that reads build S, and check A2 is not decided (next item, and section 9).</li>"
    "<li>Run more passes on another day.</li></ul>",
    "<b>New, from the passes of build S (a stop point of the handoff).</b> Check A2 is not decided in cell G after 8 passes. The check asks that the passes show the loss of the base build at its slow setting. "
    "Build M from its fast to its slow setting gives −1.19 % (interval −1.58 % to −0.80 %, 0 not inside), and \"loss\" needs the whole interval below −0.85 %. Every check that reads build S passes. The choices:"
    "<ul><li>Accept the acceptance of build S with check A2 not decided. Three results of the same day stand beside it. The same two arms gave −1.51 % (−1.89 % to −1.13 %), \"loss\", in the passes of build F (section 7). "
    "In the passes of build S, build M loses 1.95 % at the setting 3,968 (−2.28 % to −1.62 %), and nightly file y loses 1.80 % against nightly file x (−2.03 % to −1.57 %).</li>"
    "<li>Run new counted passes of cell G on another day.</li>"
    "<li>Take the nightly after the merge as the check.</li></ul>",
    "<b>New, from step S5 (a stop point of the handoff).</b> In the control cell, check A5 is not decided after 8 passes: nightly file x to build F gives +0.13 % (interval −0.36 % to +0.62 %). "
    "The lower end is above −0.55 %, so the pair shows no loss of the nightly size. The upper end is above +0.55 %, so it is not \"stable\". The plan gives two choices: more passes on another day, or the nightly as the check.",
    "Decision 1 (the scope of the PR): step S3c gave \"same\" in both cells, so the constant stack start (option C) is not needed. The change is the wrapper alone.",
    "Decision 2 (one PR or two): both shapes got a constant in step S3, and the checks of cell L pass in step S5. Form 2 (the wrapper for both shapes) now depends on the Intel result above.",
    "Decision 6 (the build machine) is not needed for the builds of this work: the check of sw-dev-01 passed on the listings, on the tokens and on the short runs.",
    "Decisions 3, 4, 5 and 7 of section 8 of the plan are open: a test on the nightly machine, a stopgap, a new change for the llama-3.1-8b hypotheses, and a build with all models.",
    "The change keys the offset on kv_mul, as the plan says. So another model with kv_mul 4 or 16 gets the offset of the measured model without a measurement of its own.",
    "Still with jhan for draft PR 5666: the legacy CMake run of the CI, the label <code>Run CI</code> for the default CI, the step from draft to ready for review, and whether its two code commits become one commit before that. No other branch is pushed.",
]

REFS = [
    "The handoff: <code>intel-AMX/muse-glimmer/status/fix-amd-regression-handoff.md</code>, section 5. The profiles of the two machines: "
    "<code>exec/results/amd-fix-20261128/&lt;host&gt;/profile-&lt;host&gt;-20261128T1852Z.txt</code>.",
    "<code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s1a-positions.json</code>, made by <code>tls-test-summary.py</code> from the two runs of pass 600.",
    "<code>exec/results/amd-fix-20261128/build/kernel-pair-Y-M.txt</code> (made by <code>kernel-pair.py</code>), <code>build-m.txt</code>, <code>swdev-setup.txt</code>, "
    "and <code>exec/results/amd-fix-20261128/delphi-3b35/identity.txt</code>.",
    "<code>exec/amd-fix-20261128/README.md</code>, section \"Stack margin\": read from the stored run <code>G__y__p101</code> of andoria-07.",
    "tron, local branch <code>jhan-attn-probe-e</code>, commit <code>311138e0c6</code> (not pushed). Checks: <code>exec/results/amd-fix-20261128/build/kernel-pair-M-E.txt</code>, "
    "<code>tests-claude-sw-dev-01-m-e.txt</code>, <code>tests-delphi-3b35-m-e.txt</code>.",
    "<code>exec/results/amd-fix-20261128/delphi-3b35/rt-results.txt</code> and the folder <code>load/</code> beside it.",
    "The plan: <code>intel-AMX/muse-glimmer/status/fix-amd-regression.md</code> (reviewed version, sha256 <code>8aa4cd44…</code>). "
    "Scripts and README of this work: <code>intel-AMX/exec/amd-fix-20261128/</code>.",
    "Section 2.8 of the plan, and the table <code>FRAMES</code> of <code>exec/amd-fix-20261128/tls-test-summary.py</code> "
    "(the first instructions of the kernel in the listing of each nightly file).",
    "<code>exec/amd-fix-20261128/README.md</code>, table \"State\": the rows \"fixed before the run\" of 2026-11-28 23:38 and of 2026-11-29 01:24, 01:57 and 02:34.",
    "<code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-G-address-check.txt</code> and <code>s3a-L-address-check.txt</code>, made by <code>array-address-check2.py</code>.",
    "Section 2.4 of the plan: the scan of nightly file y over 32 positions in cell G on andoria-07, 2026-11-28.",
    "The result files of step S3: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-*.json</code>, <code>s3b-*.json</code> and <code>s3c-*.json</code>, "
    "made by <code>scan-summary.py</code> and <code>pilot-compare.py</code>. The specs of the pilot comparisons: <code>exec/amd-fix-20261128/specs/</code>.",
    "tron, local branch <code>jhan-attn-work-array-placement</code> in the work tree <code>~/workspace/ai-runs/amd-fix-20261128-build/swd-f</code> (not pushed). "
    "The stand-alone check: the README of <code>exec/amd-fix-20261128/</code>, table \"State\", row of 2026-11-29 04:12.",
    "<code>exec/results/amd-fix-20261128/build/</code>: <code>build-f.txt</code>, <code>kernel-pair-M-F.txt</code> (first output: <code>kernel-pair-M-F.first.txt</code>), "
    "<code>tests-claude-sw-dev-01-m-f.txt</code>, <code>tests-delphi-3b35-m-f.txt</code>, and <code>delphi-3b35/identity.txt</code>.",
    "S4 check 4: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s4-G-compare.json</code>, <code>s4-L-compare.json</code> (the noisy queue) and <code>s4-L-rerun-compare.json</code>. "
    "Same tokens of builds M and F on andoria-11: <code>andoria-11/amd-identity.log</code> (the check written at 05:46:09) and the token files <code>andoria-11/tokens/amdid-*.tokens</code>.",
    "The scans of build M: <code>andoria-11/l2/logs/s5scan-G.json</code> and <code>s5scan-L.json</code>. The two sampler runs of build M in cell G "
    "(<code>G__M__p6900</code> and <code>G__M__p6901</code>): <code>andoria-11/l2/logs/s5-pos-G-address-check.txt</code>.",
    "The counted passes of step S5: <code>andoria-11/analysis-s5-look1.txt</code> and <code>analysis-s5-look1.json</code> (and <code>-look2</code> after the second block), "
    "made by <code>analyze.py</code>. The arms: <code>exec/amd-fix-20261128/specs/s5.arms</code>. What was fixed before the run: the README, table \"State\", the two rows of 2026-11-29 05:39. "
    "The run records: <code>andoria-11/l2/&lt;cell&gt;__&lt;arm&gt;__p&lt;pass&gt;.txt</code>.",
    "Step S7: <code>exec/results/amd-fix-20261128/delphi-3b35/s7-amxon-look1.json</code>, <code>s7-amxon-look2.json</code>, <code>s7-amxoff-look1.json</code> (made by <code>rt-pairs.py</code>), "
    "<code>gscan-m.json</code>, <code>rt-results.txt</code>, and the run logs in <code>delphi-3b35/rt/</code>.",
    "The diagnosis of step S7: <code>delphi-3b35/s7-diag-m-e.json</code>, <code>s7-tamx-*.json</code>, <code>s7-asscan-*.json</code>, <code>s7-buildI-*.json</code> and <code>identity.txt</code>. "
    "Listings: <code>build/kernel-pair-M-I.txt</code> and the README, table \"State\", rows of 2026-11-29 06:08 to 09:00. "
    "tron, local branches <code>jhan-attn-probe-g</code> (commit <code>f2ff4ee0cc</code>) and <code>jhan-attn-probe-i</code> (commit <code>1c1ecfb577</code>), not pushed.",
    "The repeat of cell G on andoria-07: <code>exec/results/amd-fix-20261128/andoria-07/analysis-s5-look1.json</code>, the position check "
    "<code>andoria-07/l2/logs/s5-pos-G-address-check.txt</code>, and the README, table \"State\", rows of 2026-11-29 10:49 and 10:54.",
    "Build S: tron, branch <code>jhan-attn-work-array-placement-kv16</code>, commit <code>986cdca562</code> (pushed on 2026-11-30 as the branch of draft PR 5666). <code>exec/results/amd-fix-20261128/build/build-s.txt</code>, "
    "<code>kernel-pair-M-S.txt</code>, <code>kernel-pair-F-S.txt</code>, <code>tests-claude-sw-dev-01-m-s.txt</code>, <code>tests-delphi-3b35-m-s.txt</code>, "
    "<code>delphi-3b35/identity.txt</code> and <code>delphi-3b35/s7-S-look1.json</code>. What was fixed before the runs: the README, rows of 2026-11-29 10:32 and 10:44.",
    "The sampler runs of check A8: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s5-A8-address-check.txt</code> (made by <code>array-address-check2.py</code>) and "
    "<code>s5-A8-sp-check.txt</code> (made by <code>sp-check.py</code>). The runs: <code>G__F__p7001</code> to <code>p7005</code> and <code>L__F__p7011</code> to <code>p7014</code>. "
    "The README, table \"State\", rows of 2026-11-29 10:15, 12:30 and 12:57. The repeat: <code>s5-A8-repeat-address-check.txt</code> (run <code>G__F__p7006</code>).",
    "The profiles of S4 check 5: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s4-profiles-G.txt</code> and <code>s4-profiles-L.txt</code> with their JSON files "
    "(made by <code>perf-funcs.py</code> and <code>perf-compare.py</code>). The runs: passes 7101 to 7104 in cell G and 7111 to 7112 in cell L, arms M and F.",
    "Same tokens of builds M and S on andoria-11: <code>exec/results/amd-fix-20261128/andoria-11/amd-identity.txt</code> (written 2026-11-29 14:01:16), "
    "<code>amd-identity.log</code> and the token files <code>andoria-11/tokens/amdid-*.tokens</code>.",
    "Step S1c: <code>exec/results/amd-fix-20261128/andoria-11/analysis-s1c-look1.json</code> (made by <code>analyze.py</code>), the position check "
    "<code>andoria-11/l2/logs/s1c-position.json</code> (run <code>L__t__p1400</code>), the arm in <code>exec/amd-fix-20261128/specs/s1c.arms</code>, "
    "the second look <code>analysis-s1c-look2.json</code>, and the README, table \"State\", rows of 2026-11-28 23:35 and of 2026-11-29 14:00, 14:01 and 15:18.",
    "S4 check 4 for build S: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s4S-G-compare.json</code> (made by <code>pilot-compare.py</code>), "
    "the spec <code>exec/amd-fix-20261128/specs/s4S-G.spec</code>, and the README, table \"State\", row of 2026-11-29 14:17.",
    "The counted passes of build S: <code>exec/results/amd-fix-20261128/andoria-11/analysis-s5S-look1.json</code> (4 passes of every cell) and <code>analysis-s5S-look2.json</code> with its text file (8 passes of cell G), "
    "made by <code>analyze.py</code>. The arms: <code>exec/amd-fix-20261128/specs/s5-S.arms</code>. What was fixed before the runs: the README, table \"State\", rows of 2026-11-29 10:44, 10:49 and 19:24. The second look: the row of 21:17.",
    "The sampler runs of build S: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/s5S-A8-address-check.txt</code> and <code>s5S-A8-sp-check.txt</code>. "
    "The runs: <code>G__S__p7201</code> to <code>p7205</code>, and <code>L__M__p7211</code>, <code>L__S__p7212</code>, <code>L__M__p7213</code>, <code>L__S__p7214</code>. "
    "The README, table \"State\", rows of 2026-11-29 19:29, 19:41 and 21:17. The repeat: <code>exec/amd-fix-20261128/specs/s5S-A8-repeat.spec</code> (run <code>G__S__p7206</code>), "
    "read-out <code>s5S-A8-repeat-address-check.txt</code>.",
    "The pilot tests of build I on andoria-11: <code>exec/results/amd-fix-20261128/andoria-11/l2/logs/i-G-compare.json</code>, <code>i-L-compare.json</code>, <code>iscan-G.json</code>, <code>iscan-L.json</code>, "
    "<code>i-G-pos-compare.json</code>, <code>i-L-pos-compare.json</code> (first look: <code>-look1</code>, the noisy second block: <code>-look2-noisy</code>) and <code>i-L-address-check.txt</code>. "
    "The specs: <code>exec/amd-fix-20261128/specs/i-*.spec</code>. What was fixed before the runs: the README, table \"State\", rows of 2026-11-29 10:44, 22:16, 22:53, 22:55 and 23:31, and of 2026-11-30 00:02.",
    "Draft PR 5666 of tron: <a href=\"https://github.com/positron-ai/tron/pull/5666\">github.com/positron-ai/tron/pull/5666</a>, opened on 2026-11-30 at 04:44 UTC on jhan's go, with the label <code>Skip benchmarks</code>. Its head <code>79d3115d23</code> holds the two commits of build S (<code>3a2ab20de8</code>, <code>986cdca562</code>) and the changelog fragment <code>changelog.d/5666.fixed.md</code>. The text of the PR: <code>exec/amd-fix-20261128/pr-text/form1-kv16.md</code>. The checks before the push: the README, table \"State\", row of 2026-11-30 04:46.",
]
