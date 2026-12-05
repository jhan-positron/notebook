export const meta = {
  name: 'pr5022-gate-off-desk-read',
  description: 'Desk read of the two new builds of the return-false test of PR 5022, independent verification, a source reading of what the change removes, and a review of the run design',
  phases: [
    { title: 'Desk read', detail: 'wait for the builds, read them with the record tools, predict the stack places' },
    { title: 'Verify', detail: 'repeat every number with other commands' },
    { title: 'Source', detail: 'what return false removes and what stays, from the source and the build rules' },
    { title: 'Design review', detail: 'faults of the run design before any run' },
  ],
}

const REC = '/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202'
const RES = '/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202'
const EV = RES + '/gate-off-20261204'
const STAGE = '/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked'

const COMMON = `CONTEXT (read all of it). Your output is data for the orchestrator, not a message to a person.

Words. tron = the inference program under test. rinzler = its production server. A "build" = one compiled rinzler (write "build", never "file" or "binary", for it). PR 5022 (merge commit 67a380d9c0, the commit before it is 1a7e0b637e) lets the AMX code (tile-matrix instructions of the Intel CPU) serve the model Muse Glimmer (16 query heads per KV head, head size 128). Our builds hold 2 models: Muse Glimmer 30B and llama-3.1-8b. The gate = the constexpr function shape_ok() in h/tron/kernels/amx_attn_iface.hpp: it decides at compile time which model shapes get the AMX branch in their attention function (apply_page_range in h/tron/models/self_attention.hpp). The AMD CPU has no AMX, so the AMX kernels never run there.

What is known (record ${REC}/README.md, 1,490 lines, with a section "Check of the compiled builds after three questions of jhan"). On the AMD test machine andoria-07 PR 5022 costs about 2.7 % decode perf (generated tokens per second) of Muse Glimmer. The whole loss comes from two changes that move stack data: the gate line (it makes the stack frame of the attention function 4,416 bytes larger: 9,408 to 13,824 bytes) and a second thread-local buffer P (2,048 bytes; thread-local block 14,449 to 16,497 bytes). P is declared once inside the function template weights_times_v_128x4 (src/tron/kernels/amx_attn.cpp line 198). The explicit instantiations at the end of that file (lines 245 to 254) make the compiler emit each kernel for 4 and for 16 heads, and each compiled function has its own P. The stack place rule: stack pointer offset = (64 - TLS rounded up to 64 - (glibc setting - 512) - frame) mod 4,096, and the score array s_pages starts at (stack pointer offset + its frame byte) mod 4,096. s_pages at byte 512 is the slow place (full loss), byte 4,032 gives about -1.2 to -1.6 %, bytes 1,984 and 2,560 give no loss. Existing builds, each <dir>/opt/positron/bin/rinzler: C (commit before the PR) /home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.a-1a7e0b63, D (the PR) the same path with b35build.b-67a380d9, and under ${STAGE}: swdbuild.g-67a380d9 (PR without the gate line: shape_ok accepts kv_mul 4 only), swdbuild.n-67a380d9 (PR without the gate line and with one shared buffer P), swdbuild.b-67a380d9, swdbuild.h-67a380d9, swdbuild.f-67a380d9, swdbuild.m-67a380d9, swdbuild.s-1a7e0b63, swdbuild.t-1a7e0b63, swdbuild.u-1a7e0b63, swdbuild.j-1a7e0b63.

The new task of jhan (2026-12-04 06:41 UTC, verbatim): "Please do one more text, when reverting block 1, instead of \`return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);\`, just do \`return False;\`. This basically tell compiler not to bring in Muse Glimmer AMX code at all, neither the data associated with it, right? E.g. the 2nd P. So we shall see no regression at AMD. But we will still cannot get rid off the code for AMD because we build one binary for both processors and cpuid read is at run time. Anyway, please do the above test to confirm my understanding"

What the orchestrator did so far. Two patches against the PR commit, in ${REC}/patches: gate-return-false.patch (shape_ok returns false: the test that jhan asked for) and no-16-head-instantiations.patch (removes the three explicit instantiations for 16 heads at the end of amx_attn.cpp). Two builds were started at 2026-12-04 06:44:33 UTC on the build machine sw-dev-01 (tool ${REC}/build-revert-chain.sh, which calls build-swdev.sh): build o = PR + gate-return-false.patch (tree swd-r1), build l = PR + both patches (tree swd-r2; an extra of the orchestrator, jhan did not ask for it). When a build ends, the marker ${RES}/build/build-<o|l>.done holds "ok" or "failed: ...", the record is ${RES}/build/build-<o|l>.txt (log build-<o|l>.log, compiler output build-<o|l>-ninja.log, source difference build-<o|l>.diff), and the build is staged as ${STAGE}/swdbuild.<o|l>-67a380d9/opt/positron/bin/rinzler. All these paths are on a shared filer that this machine sees (a new file can take up to a minute to show: list the folder again before you conclude that it is missing).

Prediction of the orchestrator, to be tested and not to be assumed: in build o the attention function of Muse Glimmer equals that of build g (no AMX page code, frame 9,408 bytes), but the second P stays (the explicit instantiation for 16 heads does not depend on shape_ok), so the thread-local block stays 16,497 bytes, the score array stays at byte 4,032 at the glibc setting 3,968, and the loss is about that of build g (-1.63 %), not zero. In build l the second P is gone (14,449 bytes) and the place is that of the reference (byte 1,984).

Tools of the record, in ${REC}: tls_read.py, frame-read.py, kernel-pair.py (finds the attention function of Muse Glimmer in a build and compares two builds), places.py, text-compare.py, asm-check.py (measures symbols, kernels, buffers, calls in 12 builds; read its head comment and reuse its functions by import where that helps; do NOT run it as it is: it rewrites a data file of the record), sp-check.py. Read the head comment of a tool before you use it. Source: /home/jhan/workspace/tron, READ ONLY (git -C /home/jhan/workspace/tron show <commit>:<path>, git grep <pattern> <commit> -- <paths>). Never checkout, commit, apply or change anything there.

Rules.
- Never use "cd" in a shell command (a hook prints a file list). Use absolute paths and "git -C".
- This machine gives 6 CPUs, and other agents work beside you. Run heavy commands (nm, objdump, readelf, sha256sum on a 155 MB build) one at a time, never in a parallel loop.
- Do not log in to any other machine: no ssh at all (not the test machines andoria-*, delphi-*, not the build machine sw-dev-01). Post nothing to Slack. Publish nothing.
- Do not edit ${REC}/README.md, the patches, the arms files, the settings file or any existing file of the record. Write new files only under ${EV}/<your folder> (create it), and, where your task says so, raw comparison files under ${RES}/build with new names.
- Plain English in every text you return: short sentences, one claim per sentence, every code name defined at first use, every number with its unit. No idioms.
- Ground every claim in a command output or a file line that you saw. Give the command or the file with the line. If you cannot show a thing, say "not shown" and name the check that would show it. Never fill a gap with a guess.
- Fail loud: when a step cannot be done, say so in your output. Never drop a point silently.`

const DESK = {
  type: 'object',
  properties: {
    builds_ok: { type: 'string', description: 'state of the two build markers and when each build ended (UTC)' },
    build_o: { type: 'object', description: 'facts of build o', additionalProperties: true },
    build_l: { type: 'object', description: 'facts of build l', additionalProperties: true },
    compare: { type: 'array', items: { type: 'object', properties: { pair: { type: 'string' }, result: { type: 'string' }, file: { type: 'string' } }, required: ['pair', 'result'] } },
    predicted_places: { type: 'array', items: { type: 'object', properties: { arm: { type: 'string' }, tls_bytes: { type: 'number' }, frame_bytes: { type: 'number' }, stack_pointer_offset: { type: 'number' }, s_pages_offset: { type: 'number' }, dot_q_offset: { type: 'number' }, same_place_as: { type: 'string' }, how: { type: 'string' } }, required: ['arm', 'stack_pointer_offset', 's_pages_offset', 'how'] } },
    prediction_check: { type: 'string', description: 'does the desk read confirm or refute the prediction of the orchestrator, point by point' },
    surprises: { type: 'array', items: { type: 'string' } },
    files_written: { type: 'array', items: { type: 'string' } },
    not_done: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
  },
  required: ['builds_ok', 'build_o', 'build_l', 'compare', 'predicted_places', 'prediction_check', 'not_done', 'summary'],
}

const VERIFY = {
  type: 'object',
  properties: {
    claims: { type: 'array', items: { type: 'object', properties: { claim: { type: 'string' }, verdict: { type: 'string', enum: ['confirmed', 'refuted', 'not checked'] }, own_value: { type: 'string' }, command: { type: 'string' } }, required: ['claim', 'verdict'] } },
    corrections: { type: 'array', items: { type: 'string' } },
    extra_findings: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
  },
  required: ['claims', 'corrections', 'summary'],
}

const SOURCE = {
  type: 'object',
  properties: {
    per_use: { type: 'array', items: { type: 'object', properties: { place: { type: 'string' }, with_pr: { type: 'string' }, with_return_false: { type: 'string' }, evidence: { type: 'string' } }, required: ['place', 'with_pr', 'with_return_false', 'evidence'] } },
    what_goes: { type: 'array', items: { type: 'string' } },
    what_stays: { type: 'array', items: { type: 'string' } },
    why_second_p_stays_or_goes: { type: 'string' },
    link_rules: { type: 'string', description: 'compile and link options that decide whether an unreferenced function or thread-local object is dropped, with file and line' },
    one_build_for_both_cpus: { type: 'string', description: 'check of jhan second statement: where the CPU check happens, with file and line' },
    jhan_statements: { type: 'array', items: { type: 'object', properties: { statement: { type: 'string' }, verdict: { type: 'string' }, evidence: { type: 'string' } }, required: ['statement', 'verdict', 'evidence'] } },
    not_shown: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
  },
  required: ['per_use', 'what_goes', 'what_stays', 'why_second_p_stays_or_goes', 'link_rules', 'one_build_for_both_cpus', 'jhan_statements', 'summary'],
}

const REVIEW = {
  type: 'object',
  properties: {
    findings: { type: 'array', items: { type: 'object', properties: { severity: { type: 'string', enum: ['must fix', 'should fix', 'note'] }, where: { type: 'string' }, problem: { type: 'string' }, evidence: { type: 'string' }, fix: { type: 'string' } }, required: ['severity', 'where', 'problem', 'fix'] } },
    commands: { type: 'string', description: 'the exact start, watch and analysis commands you would use, taken from the record of the earlier queues' },
    time_estimate: { type: 'string' },
    summary: { type: 'string' },
  },
  required: ['findings', 'commands', 'summary'],
}

const DESIGN = `THE RUN DESIGN OF THE ORCHESTRATOR (to be reviewed; nothing of it has run).
Machine andoria-07, cell G (Muse Glimmer, 2 engines, 8 users, prompt length 1024 tokens), level L2 (rinzler started by hand), the scripts of the record, exactly as the revert runs of 2026-12-03 (passes 501 to 508).
- New arms, all at the glibc setting 3968: o = build o (PR with return false in shape_ok). p = a second copy of build o (a second arm tree on the local disk, as arm E is for arm D). l = build l (return false and no explicit instantiations for 16 heads; an extra, not asked for by jhan).
- Arms file ${REC}/arms/gate-off.arms (written). Sampler spec ${REC}/specs/sp-gateoff.spec (written): two never-counted runs with the stack pointer sampler, passes 9601 (arm o) and 9602 (arm l), to measure the stack place of the two new builds.
- New lines at the end of ${REC}/settings-andoria-07.sh (not written yet, the sha256 values come from the build records): L2_VER_o=swdbuild.o-67a380d9; L2_SHA_o=<first 16 digits>; L2_VER_p=$L2_VER_o; L2_SHA_p=$L2_SHA_o; L2_VER_l=swdbuild.l-67a380d9; L2_SHA_l=<first 16 digits>.
- Counted passes 601 602 603 604 with the arms "C D g o p l" (C = reference, the commit before the PR. D = the PR. g = PR without the gate line, the existing revert build, as the same-place comparison for o). 6 arms x 4 passes = 24 runs of about 2 minutes, plus 2 sampler runs.
- Start on the machine: bash ${REC}/start-queues.sh 07 sp-gateoff gate-off "601 602 603 604" "C D g o p l" (it makes the local copy scripts-07). Watch from the agent machine with watch-queue.sh. Afterwards restore-hugepages.sh and a machine hygiene look, as after the earlier queues.
- Read-out with analyze.py as for the passes 501 to 504 (file analysis-gateoff.json), pairs: C:D, C:g, C:o, C:p, C:l, g:o, g:p, o:p, D:o, D:l, two-sided for g:o, g:p, o:p. Then engine-split.py, load-summary.py, places.py for the measured places.
- Decision rule of the record (limit 0.85 % decode perf, 97.5 % interval, verdicts "loss", "stable", "open"; an open pair gets 4 more passes once: 605 to 608).
- Predictions, to be written into the README before the first run. C to D: "loss", -2.4 to -3.4 %. C to g: -0.9 to -2.0 % (earlier -1.63 %). C to o and C to p: the same as C to g, so a loss. This is the point where jhan expects no loss. g to o, g to p, o to p: inside +-0.85 %, "stable". C to l: inside +-0.85 %, "stable" (kernel, thread-local block and place of the reference, like build n: +0.10 %).
- How the result will be read. jhan's expectation holds when C to o and C to p are "stable". The prediction of the orchestrator holds when both are a loss of about the size of C to g and the desk read shows the second P in build o. The extra arm l then shows whether the loss goes when the code and the data for 16 heads are really out of the build.
- Machine state at 2026-12-04 06:45 UTC (read-only look): no login, load average 0.06, no engine, 4 huge page files of the account bcraig with 4 GiB each, 256 of 272 huge pages free, memory error counters 0. Another session of jhan (work folder ${REC}/../intel-amd-followup-20261203, local folder /var/tmp/jhan/intel-amd-followup-20261203 on the machine) ran short lab runs on andoria-07 until 06:02 UTC today and may run more. The orchestrator asks jhan about the window before any start.`

phase('Desk read')
const deskP = agent(`${COMMON}

YOUR TASK: the desk read of the two new builds, before any run. Work folder: ${EV}/desk.

1. Wait for the builds. Poll the two markers ${RES}/build/build-o.done and ${RES}/build/build-l.done (one shell loop per call: until both exist or 9 minutes passed, sleep 20 between looks; repeat the call for up to 45 minutes in total). When a marker does not say "ok": read the last 60 lines of build-<tag>.log and the lines with "error" of build-<tag>-ninja.log, report the reason word for word in builds_ok and not_done, and go on with the build that is there. Do not try to repair or to rebuild.
2. Read the method of the record first: README sections "Desk read of the revert builds" and "Predicted places of the revert arms" (about lines 480 to 525), "Places of the stack data" (about line 616), and the section "Check of the compiled builds after three questions of jhan" (about line 1081). Use the same tools and give the same columns.
3. For build o and build l measure, and for the builds g, n, C and D read again as the comparison (take their values from your own commands, not from the README):
   - sha256 and size of rinzler, and check them against build-<tag>.txt. Memory size of the thread-local block (program header PT_TLS).
   - Thread-local buffers of the PV kernel weights_times_v_128x4 (symbols that end in E1P): name, template argument, offset in the block, size. The whole list of thread-local symbols of build o against build g and against build D, and of build l against build n and against build C: which symbols differ.
   - Compiled functions of the three AMX kernels (pack_q_group_128x4, qk_rowmajor_128x4, weights_times_v_128x4): count, template argument and size of each. For build o: the number of references to each of the six kernel functions from other code (calls, jumps, stored addresses), as the earlier check counted them for build g (see ${RES}/asm-check-20261203/q3-second-p and summary.md). For build l: is any symbol with the 16-head argument left?
   - Symbols of group_heads_ok, shape_ok and eligible themselves (expected 0).
   - The attention function of Muse Glimmer (as kernel-pair.py finds it): size, instruction count, stack frame, frame bytes of s_pages and of dot_q, calls into the namespace tron::amx_attn_h128g4 (count and names), loop per key token (instruction count). Compare with kernel-pair.py: o against g, o against C, o against D, l against n, l against C, o against l. Write the raw output to ${RES}/build/kernel-pair-<first>-<second>.txt (the names of the record; do not overwrite an existing file).
   - The attention function of llama-3.1-8b (kv_mul 4, the other model of our builds). With return false it should lose its AMX page code too. Find it (kernel-pair.py finds the function by the model shape: read how, and adapt in your own script, do not edit the tool). Give size, instructions, frame and calls of AMX functions in the builds D, g, o and l. This decides whether build o differs from build g outside the attention function of Muse Glimmer.
   - The whole code: text-compare.py for o against g and for l against n (how many functions differ, and by how many bytes the start addresses of the attention function of Muse Glimmer and of its loop per key token move, modulo 64 bytes and modulo 4,096 bytes).
4. Predicted places at the glibc setting 3968 for the arms o, p (a second copy of build o) and l, with the rule of the record (places.py holds it: reuse its function). Give stack pointer offset, s_pages offset and dot_q offset, and name the earlier arm with the same place (g, T, C, D, S ...). Show the arithmetic in "how".
5. prediction_check: for each point of the orchestrator's prediction say "confirmed" or "refuted" with the number.
6. surprises: anything that the prediction did not name (for example a changed loop, a moved code address, a different frame, a missing or extra symbol, a warning of the compiler that is more than an unused parameter).
Write a readable summary file ${EV}/desk/desk-read.md with the tables and the commands, and return the structured result.`, { label: 'desk-read', phase: 'Desk read', schema: DESK })

phase('Source')
const sourceP = agent(`${COMMON}

YOUR TASK: a reading of the source and of the build rules. It answers: what does "return false" in shape_ok remove from a build, and what stays? Do not wait for the new builds. Work folder: ${EV}/source.

1. Read at the PR commit 67a380d9c0: h/tron/kernels/amx_attn_iface.hpp (whole file), src/tron/kernels/amx_attn.cpp (whole file), and every use of shape_ok, eligible, group_heads_ok, amx_eligible, amx_on and available in h/tron/models/self_attention.hpp with its surrounding code (git grep -n at the commit, then read each place). Read both patches.
2. per_use: one entry for every place in the product code where the gate decides something (the constexpr variable amx_eligible, each "if constexpr", the static_assert in apply_dense_amx_page, the stack objects declared under the gate, the requires clauses of the kernels, the explicit instantiations at the end of amx_attn.cpp). For each: what the compiler does with the PR as it is, and what it does with return false, for Muse Glimmer (head size 128, kv_mul 16) and for llama-3.1-8b (find its head size and kv_mul in the source or in the registry file /home/jhan/workspace/intel-AMX/exec/pr5022-amxoff-ab-20261126/models.amxoff.yaml and the model definitions; give the file and line).
3. what_goes and what_stays, each item with its evidence. Cover at least: the AMX page code in the attention function of each model, the run-time check in front of it (the call of available(), the bitset, the byte tests), the stack objects of the AMX branch, the six compiled kernel functions, the two thread-local buffers P, the functions available(), begin_region and end_region, the TLS block size.
4. why_second_p_stays_or_goes: the C++ rule (explicit instantiation definition, [temp.explicit]; one copy of a static or thread_local local variable per specialization, [temp.fct.spec]) with the source lines, and the evidence of an existing build: build g holds no reference to the 16-head kernels and still holds both buffers P (${RES}/asm-check-20261203/summary.md and the folders q3-second-p and verify-q3-second-p there, with a toy example in q3-second-p/toy). State plainly whether shape_ok takes any part in the explicit instantiations.
5. link_rules: would the linker drop a kernel function or a thread-local object that nothing references? Find the compile and link options of the rinzler target (CMakeLists.txt, cmake/*.cmake, CMakePresets.json at the PR commit; and the real command lines if a build log shows them: ${RES}/build/build-g-ninja.log or compile_commands.json under /home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-r1/gen if it is readable from this machine). Look for -ffunction-sections, -fdata-sections, --gc-sections, -flto, visibility options, and say what each means for an unreferenced explicit instantiation and for its thread-local variable. A thread-local variable sits in the sections .tdata or .tbss: say whether the linker of this build (lld) can drop one of them, and whether that is shown or not shown here.
6. one_build_for_both_cpus: check jhan's second statement. Where is the CPU checked for AMX (the function available(): file, lines, what it reads: cpuid, the operating system permission, the variable TRON_AMX_DISABLE)? Is it a run-time check, and is one build made for both CPUs (no AMD-only build option that removes the AMX code; the option TRON_AMX_DISPATCH: where it is defined, its default, and what the nightly preset sets)?
7. jhan_statements: split the task text of jhan into its single statements (return false keeps the AMX code of Muse Glimmer out; it keeps the data out, for example the second P; so no regression on AMD; the code cannot be removed for AMD because one build serves both CPUs and cpuid is read at run time). Give each a verdict from the source alone: "holds", "does not hold", "holds in part" or "the source cannot decide it, the run decides", with the evidence.
Write ${EV}/source/source-reading.md with the file lines quoted, and return the structured result.`, { label: 'source-reading', phase: 'Source', schema: SOURCE })

phase('Design review')
const designP = agent(`${COMMON}

${DESIGN}

YOUR TASK: review this run design before anything runs. You are a reviewer who did not write it. Find what is wrong, missing or risky. Do not wait for the builds. Work folder: ${EV}/design-review.

Read first: the README sections "Rules of this work", "Revert builds", "Predicted results of the revert runs", "Second look of the revert runs", "Results" (the sub-sections of the passes 501 to 508 and "What the results say"), and the State rows of 2026-12-03 04:30 to 07:23 (they hold the exact commands of the last two queues and every trap that was met). Read the scripts start-queues.sh, queue-counted.sh, queue-extra.sh, l2-chain.sh, l2-run.sh, l2-prepare-arms.sh, l2-start.sh, settings-andoria-07.sh, watch-queue.sh, analyze.py (its options and its decision rule), pairs-table.py, places.py, sp-check.py, restore-hugepages.sh, and the new files arms/gate-off.arms and specs/sp-gateoff.spec.

Check at least:
1. Arm letters o, p and l: does a script, the settings file, an earlier arms file or an existing results file give one of them another meaning? Does a file name pattern of the results folder (${RES}/andoria-07/l2/G__<arm>__p<pass>.*) or a tool (analyze.py, watch-queue.sh, engine-split.py, places.py, sp-check.py) fail on a lower-case letter, on the letter l or on the letter p? Are the pass numbers 601 to 608 and 9601 to 9602 unused in the results folder?
2. The settings trap of the record (the run scripts read the settings file again after the arms file) and the trap of ARMS_G in an arms file that a sampler queue reads. Do the planned lines and the arms file avoid both? Where exactly must the new lines stand?
3. The arm trees. The arms C, D and g have trees on the local disk of the machine from the earlier passes (/var/tmp/jhan/l2-arm-C, -D, -g). Does l2-prepare-arms.sh reuse them or write them again, and does that change the comparison with the earlier passes? What does it do for the new arms o, p and l?
4. The power of the design. From the per-pass values of the earlier passes (analysis-*.json in ${RES}/andoria-07): can 4 passes tell "no loss" (jhan's expectation) from "a loss of about 1.2 to 1.6 %" (the prediction) for one pair? Is the second copy p useful, and is a second copy of another arm needed? The record says that copies of one build differ by up to 0.9 % at the stack place of the PR: what does that mean for each planned pair?
5. Confounders. Build o differs from build g also outside the attention function of Muse Glimmer when llama loses its AMX page code: code addresses can move. What would show that, and does the design need another arm or another read to separate it? Is build g (built 2026-12-03 in the same trees) a fair comparison?
6. The predictions and the reading rules: is any prediction not falsifiable, or any pair missing that the report will need? Is the reading of "jhan's expectation holds" fair to jhan's text?
7. Machine care: huge page files of the account bcraig, the load limits, the other session of jhan on the same machine (what do l2-run.sh and its load snapshot do when a process of the same account is busy, and what does a run of the other session do to a run of this queue that has already started?), the check of the sha256 of the first run of every new arm, the hygiene steps after the queue. How can a collision of two runs of the two sessions be found afterwards from the records?
8. Time: how long did the queues of 28 to 36 runs take (from the State rows)? Estimate this queue.
Give in "commands" the exact command lines for the start, the watch, the read-out and the hygiene, copied from the State rows and adapted to this queue. Mark each finding with its severity and a concrete fix.`, { label: 'design-review', phase: 'Design review', schema: REVIEW })

const desk = await deskP
log('desk read: ' + (desk ? desk.summary : 'no result'))

phase('Verify')
let verify = null
if (desk) {
  verify = await agent(`${COMMON}

YOUR TASK: verify a desk read. Another agent read the two new builds o and l with the tools of the record. Its result is below. Repeat every number with OTHER commands than the record tools: readelf -lW, readelf -sW or nm -S, objdump -d on an address range (--start-address, --stop-address), sha256sum, cmp, and small Python of your own. Do not import or run kernel-pair.py, frame-read.py, tls_read.py, places.py, text-compare.py or asm-check.py. Work folder: ${EV}/verify-desk.

Check at least, for build o and build l (${STAGE}/swdbuild.o-67a380d9 and swdbuild.l-67a380d9, each /opt/positron/bin/rinzler):
1. sha256, size, thread-local block size (PT_TLS memory size), and the thread-local symbols of the buffers P (name, offset, size).
2. The six kernel functions: which exist, with size. For build o: count the references to the three 16-head kernel functions yourself (direct calls and jumps in the disassembly of the whole text section are costly: at least search the disassembly of the attention functions and the relocations and symbol tables; say what you covered and what not).
3. The attention function of Muse Glimmer: find it yourself (its symbol name holds apply_page_range and the model shape; the earlier evidence in ${RES}/asm-check-20261203/q1-gate-asm and verify-q1-gate-asm shows how it was found). Size, instruction count, the frame from the instruction that lowers the stack pointer, the calls into tron::amx_attn_h128g4. Then compare it between build o and build g instruction by instruction with the addresses masked, and say how many instructions differ. The same for build l against build n.
4. The attention function of llama-3.1-8b in the builds D, g, o and l: instruction count, frame, calls of AMX functions.
5. The predicted places: compute them yourself from the rule in the context and from your own numbers (TLS block, frame, frame bytes of s_pages and dot_q, glibc setting 3968).
6. The source difference of each build (${RES}/build/build-o.diff, build-l.diff) against the two patch files: does each build hold exactly its patches? And the compiler warnings of the two builds: anything other than the unused parameters of shape_ok?
For each claim of the desk read give "confirmed", "refuted" (with your value) or "not checked" (with the reason). List in corrections every number that the orchestrator must change.

THE DESK READ TO VERIFY (JSON):
${JSON.stringify(desk, null, 1)}`, { label: 'verify-desk', phase: 'Verify', schema: VERIFY })
}

const [source, design] = await Promise.all([sourceP, designP])
return { desk, verify, source, design }
