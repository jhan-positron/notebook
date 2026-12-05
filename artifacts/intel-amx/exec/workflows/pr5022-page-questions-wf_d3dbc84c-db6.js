export const meta = {
  name: 'pr5022-page-questions',
  description: 'Answer three review questions on the PR 5022 block search page with assembly evidence, each check verified by a second agent',
  phases: [
    { title: 'Investigate', detail: 'four checks: gate line in the assembly, gate line test build, block 3, second buffer P' },
    { title: 'Verify', detail: 'one adversarial verifier per check' },
    { title: 'Critic', detail: 'what is still open, and which page texts must change' },
  ],
}

const QUESTIONS = `jhan's three questions on the result page (verbatim):

Q1. "The gate line impact does not make sense to me: this testing code change, '154 + return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);' essentially removed the function call to group_heads_ok. However I'd expect compiler would inline that simple function and thus the product binary has no function call either. If not done yet, please poke the binary assembly and confirm whether the function is indeed kept as function or inlined."

Q2. "h/tron/kernels/amx_attn_transpose.hpp has code changes, is it part of the 5 blocks as you experimented reverting? If not, why not?"

Q3. The page shows the code lines 253-254 of src/tron/kernels/amx_attn.cpp ("template void weights_times_v_128x4<GROUP_HEADS_16>( const_v_vnni_plane_view, const float*, size_t, float*) noexcept;") with the page note "second P: thread-local block 14,449 -> 16,497 bytes". jhan: "I am confused at your explanation, 'second P: thread-local block 14,449 -> 16,497 bytes', what is second P? weights_times_v_128x4 is a template function declaration here."`

const COMMON = `CONTEXT (read all of it).
You work for jhan on the record of a finished performance investigation. Your output is data for the orchestrator, not prose for a person.

Words: tron = the inference program under test. rinzler = its production server. A "build" = one compiled rinzler (write "build", never "file" or "binary", in answer texts). PR 5022 of positron-ai/tron (merge commit 67a380d9c0, the commit before it is 1a7e0b637e) lets the AMX code (Intel tile-matrix instructions) serve the model Muse Glimmer, which has 16 query heads per KV head. On an AMD test machine the PR costs about 2.7 % decode perf although its AMX code never runs there. A block search split the product code of the PR into 5 blocks: 1 gate line, 2 kernels as templates, 3 transpose in a header, 4 no zero fill, 5 view in place of a copy. Its result: the loss comes from two changes that move stack data: the gate line (block 1), and a second thread-local buffer P that block 2 creates. "Attention function" = the compiled function apply_page_range for the Muse Glimmer shape.

${QUESTIONS}

Where things are:
- Record (source of truth): /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/README.md (1,135 lines: grep it, do not read all of it). Tools beside it: frame-read.py, kernel-pair.py, tls_read.py, text-compare.py, block-map.py, revert-patches.py, build-swdev.sh. Patches: patches/gate-line.patch, patches/second-tls-buffer.patch, patches/revert-1-gate-line.patch ... revert-5-copy.patch. Blocks: code/blocks.json, code/blocks.md.
- Results: /home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/ (andoria-07/analysis-*.json and places.json, build/build-<tag>.txt, build/build-<tag>.diff, build/kernel-pair-<pair>.txt, build/text-compare.txt).
- Source: the repository /home/jhan/workspace/tron. READ ONLY. Use "git -C /home/jhan/workspace/tron show <commit>:<path>" and "git -C /home/jhan/workspace/tron grep <pattern> <commit> -- <dirs>". Never checkout, commit or change anything there.
- Builds on this machine, each with a symbol table. Letter = the name of the build in the record:
  C  commit before the PR (the reference): /home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.a-1a7e0b63/opt/positron/bin/rinzler
  D  PR 5022:                              /home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.b-67a380d9/opt/positron/bin/rinzler
  The others are /home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked/swdbuild.<tag>/opt/positron/bin/rinzler with <tag> =
  S  s-1a7e0b63  commit before the PR + patches/gate-line.patch (the gate line as ONE changed line)
  T  t-1a7e0b63  commit before the PR + patches/second-tls-buffer.patch
  U  u-1a7e0b63  commit before the PR + both patches
  g  g-67a380d9  PR 5022 with the gate line taken out (revert-1)
  b  b-67a380d9  PR 5022 with the second buffer taken out (revert-2: one buffer for both instantiations)
  n  n-67a380d9  PR 5022 with both taken out
  h  h-67a380d9  PR 5022 with block 3 taken out (revert-3)
  f  f-67a380d9  PR 5022 with block 4 taken out (revert-4)
  m  m-67a380d9  PR 5022 with block 5 taken out (revert-5)
- Binary tools here: objdump, nm, readelf, c++filt (GNU binutils), python3. No llvm tools on this machine.

Rules:
- Never use "cd" in a shell command (a hook prints a file list). Use absolute paths and "git -C".
- This machine gives 6 CPUs. Run heavy commands (objdump, readelf, nm on a 155 MB build) ONE AT A TIME: no "&", no "xargs -P", no parallel tool calls with heavy commands. Never disassemble a whole build (its .text has 36 MB). Disassemble address ranges only (objdump -d --start-address=... --stop-address=...). kernel-pair.py shows how the record finds and disassembles the attention function of Muse Glimmer: read it and reuse its method.
- Do not touch a test machine (andoria-*, delphi-*). Post nothing to Slack. Do not edit README.md of the record, the page generator, or any patch file that exists.
- Keep evidence. Write every raw output that carries a claim, and every script you write, into your OUT folder (named in your task; create it with mkdir -p). Note the UTC clock time of your work (date -u).
- Ground every claim in a command output or a file line that you saw yourself. Statements in this prompt marked "first look" are unverified hints: check them. When a point cannot be checked, write "Insufficient data" and name the measurement that would resolve it. Label a hypothesis as a hypothesis.
- Report what you find, also when it contradicts the record or the page. A contradiction is the most useful output.`

const RES = '/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203'

const FINDING = {
  type: 'object',
  properties: {
    answer: { type: 'string', description: 'The direct answer to the question, in plain English, at most 12 short sentences' },
    claims: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          claim: { type: 'string' },
          evidence: { type: 'string', description: 'the output lines or numbers that carry the claim, quoted' },
          command: { type: 'string', description: 'the exact command or script that produced the evidence' },
          file: { type: 'string', description: 'absolute path of the stored raw output' },
          kind: { type: 'string', enum: ['measured', 'read from source', 'read from record', 'external source', 'hypothesis'] },
        },
        required: ['claim', 'evidence', 'kind'],
      },
    },
    tables: { type: 'string', description: 'markdown tables with the numbers per build' },
    files: { type: 'array', items: { type: 'string' } },
    gaps: { type: 'array', items: { type: 'string' }, description: 'what could not be checked, each with the measurement that would resolve it' },
    page_text_issues: { type: 'array', items: { type: 'string' }, description: 'texts of the page or the record that are wrong or unclear in the light of the findings, each with a proposed clearer text' },
    work_time_utc: { type: 'string' },
  },
  required: ['answer', 'claims', 'gaps'],
}

const VERDICT = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          claim: { type: 'string' },
          verdict: { type: 'string', enum: ['confirmed', 'refuted', 'partly wrong', 'not checkable'] },
          how_checked: { type: 'string', description: 'your own command and its output, not the one of the first agent' },
          correction: { type: 'string' },
        },
        required: ['claim', 'verdict', 'how_checked'],
      },
    },
    answer_is_sound: { type: 'boolean' },
    corrected_answer: { type: 'string', description: 'the answer as it should read after your corrections (repeat the answer when it is sound)' },
    extra_findings: { type: 'array', items: { type: 'string' } },
    files: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdicts', 'answer_is_sound', 'corrected_answer'],
}

const TASKS = [
  {
    key: 'q1-gate-asm',
    prompt: `${COMMON}

YOUR TASK: Q1, read the builds. OUT folder: ${RES}/q1-gate-asm

Background, first look (verify each point): the gate is constexpr code in h/tron/kernels/amx_attn_iface.hpp. Before the PR: shape_ok(head_size, kv_mul) returns head_size == HEAD_SIZE_128 && kv_mul == GROUP_HEADS_4. The PR: shape_ok returns head_size == HEAD_SIZE_128 && group_heads_ok(kv_mul), and group_heads_ok is true for 4 and 16. shape_ok is called by eligible<query_scalar_t>(), and eligible is used in "if constexpr (amx_attn_h128g4::eligible<...>(operation_head_size, operation_kv_mul))" in h/tron/models/self_attention.hpp (about line 1882 of the PR commit). group_heads_ok is also used in requires clauses. The test patch gate-line.patch is applied to the commit BEFORE the PR, where no group_heads_ok exists: it changes "kv_mul == GROUP_HEADS_4" to "(kv_mul == GROUP_HEADS_4 || kv_mul == 16)". So the page compares "gate accepts 4" with "gate accepts 4 and 16", and jhan read it as "function call" against "no function call".

Do these steps and store the raw outputs:
1. Source. At both commits list EVERY use of shape_ok, group_heads_ok and eligible in the whole repository (git grep over all directories, then sort into: product code under h/ and src/, tests under t/, other). For each product use say whether the language forces evaluation at compile time (if constexpr condition, requires clause, static_assert, template argument) or allows evaluation at run time. A single run-time use would change the answer, so search carefully. Quote the lines.
2. Symbols. For each of the 11 builds (C D S T U g b n h f m): is there a function symbol of group_heads_ok, shape_ok or eligible ITSELF (Itanium names start with _ZN4tron15amx_attn_h128g414group_heads_okE, _ZN4tron15amx_attn_h128g48shape_okE, _ZN4tron15amx_attn_h128g48eligibleI)? Check .symtab and .dynsym. Count separately the symbols of OTHER functions whose mangled name only mentions group_heads_ok inside a constraint (for example ...weights_times_v_128x4ILm4EQclL_ZNS0_14group_heads_okEmET_EE...). Give one table: build, symbols of the three functions themselves, symbols that mention group_heads_ok in a constraint.
3. Calls and instructions of the attention function of Muse Glimmer in the builds C, S, U, D, g, n, b (and T if cheap). For each: address, size in bytes, number of instructions, frame size (the sub from rsp, and the alignment), the list of call targets with counts (demangled, shortened), the count of AMX instructions (mnemonics that start with tile, tdp, ldtilecfg, sttilecfg), and the count of direct calls or jumps to functions of the namespace tron::amx_attn_h128g4 (available, pack_q_group_128x4, qk_rowmajor_128x4, weights_times_v_128x4) or to apply_dense_amx_page / is_dense_amx_page. State for each build whether the AMX branch is part of the attention function. Check the numbers of the record: C and g and n and T: 1,771 instructions and frame 9,408. S and U: 2,328 and 13,824. D and b: 2,316 and 13,824.
4. Is there ANY call instruction in a whole build whose target is group_heads_ok or shape_ok? With no such symbol there can be none; say so plainly with the evidence of step 2. Do not disassemble a whole build for this.
5. Where the 4,416 extra frame bytes come from (13,824 - 9,408). Is apply_dense_amx_page a function symbol of its own in S and D, or is it inlined into the attention function? Which local arrays does the AMX branch declare in the source (apply_dense_amx_page and what it calls inline), with their sizes in bytes? Does their sum explain 4,416 bytes? Mark as measured only what a listing or a symbol table shows, the rest as hypothesis.
6. The run-time guard. In build S or D show the instructions of the attention function that decide at run time whether the AMX branch runs (source: "if (amx_q_packed != nullptr && is_dense_amx_page(...))"), and show from the source where amx_q_packed gets its value (amx_attn_h128g4::available()). The page says "On the AMD CPU the branch never runs": say whether source and listing support it.
7. Debug information, only if cheap: check with "readelf -SW" whether the builds hold .debug_info. If yes, try within 10 minutes of machine time for ONE build (D) to find the debug entry of group_heads_ok (DW_TAG_subprogram with or without a low_pc address, and any DW_TAG_inlined_subroutine that refers to it). A function that is inlined at run time leaves DW_TAG_inlined_subroutine entries, a function that is only evaluated by the compiler leaves none. Write only filtered output to disk (the full dump has many GB). If it is too slow, stop and report "Insufficient data".
8. The C++ rule: the condition of "if constexpr" must be a constant expression and the discarded branch of a template is not instantiated (C++ standard, section [stmt.if]). Give the section and, if you can fetch it (for example https://eel.is/c++draft/stmt.if through the web-fetch agent or WebFetch), the sentence itself. Mark it as external source.

Another agent builds, at this moment, the direct pair for the question (the gate line in the exact form of the PR on the commit before the PR, against build S). Do not build anything.

In "answer" say precisely which of three cases holds for group_heads_ok and shape_ok in the product build: (a) kept as a function and called at run time, (b) inlined into run-time code, so its compare instructions run, (c) evaluated by the compiler only, so no instruction of the build computes it. Then say in two sentences what the gate line DOES change in the build. In "page_text_issues" list page or record texts that invite jhan's reading, with a clearer text.`,
  },
  {
    key: 'q1-gate-build',
    prompt: `${COMMON}

YOUR TASK: Q1, the direct test. Build the gate line in the EXACT FORM OF THE PR on the commit before the PR, and compare the build with build S (the gate line as one changed line). If the two builds hold the same machine code, the function form and the one-line form are the same thing for the compiler, and jhan's question is answered by measurement. OUT folder: ${RES}/q1-gate-build

jhan's standing rule: a build on the build machine needs no go. Read first: /home/jhan/.claude/projects/-home-jhan-workspace-intel-AMX-muse-glimmer/memory/sw-dev-01-tron-build-container.md and the head comment of /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/build-swdev.sh and build-revert-chain.sh (how the earlier builds were started).

Step 1, the patch. Write the NEW file /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/patches/gate-line-pr-form.patch (do not change any other patch). It applies to h/tron/kernels/amx_attn_iface.hpp of commit 1a7e0b637e and brings block 1 of the PR in the code form of the PR:
  - after the line "inline constexpr size_t GROUP_HEADS_4 = 4;" add the three lines of the PR: "inline constexpr size_t GROUP_HEADS_16 = 16;" and the two-line static_assert(GROUP_HEADS_16 == TILE_ROWS_16, "16 heads fill one tile's 16 rows (PV) and 16 columns (QK) exactly");
  - replace the three comment lines above shape_ok ("// The shape half of the gate: ..." to "// Note [AMX attention dispatch]).") by ONE comment line "// BISECT BUILD of PR 5022, never merged: block 1 of PR 5022 in the code form of the PR (constant, function, call)." followed by the function of the PR: "constexpr bool group_heads_ok(size_t group_heads) noexcept {" / "  return group_heads == GROUP_HEADS_4 || group_heads == GROUP_HEADS_16;" / "}";
  - in shape_ok replace "model_kv_mul == GROUP_HEADS_4" by "group_heads_ok(model_kv_mul)".
  Copy the code lines from "git -C /home/jhan/workspace/tron show 67a380d9c0:h/tron/kernels/amx_attn_iface.hpp" so they equal the PR text character by character. The net change is +4 lines, the same as gate-line.patch, so the line numbers below shape_ok are equal in both builds. Make the patch with diff -u on two copies in your OUT folder (labels a/h/tron/kernels/amx_attn_iface.hpp and b/h/tron/kernels/amx_attn_iface.hpp) and prove that it applies: use a scratch index, never the repository work tree (see how build-swdev.sh computes "want" with GIT_INDEX_FILE). Also check that the header holds no line-number-dependent code (assert(, __LINE__, source_location) between the edit and the end of the file; report what you find.

Step 2, the build, on the build machine sw-dev-01 inside the container claude-dev (ssh jhan@sw-dev-01, then podman exec). Tag j. Tree s (the work tree /home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-s, where build S was made; it now holds the two patches of build U).
  - Check first: no build of ours runs there (processes build-swdev.sh, ninja, clang in the container; uptime), the tag j is unused (no build-j.* under /home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/build, no swdbuild.j-* under the stage folder), the tree is at commit 1a7e0b637e.
  - Reset the product files of the tree as build-revert-chain.sh does: git -C <tree> checkout -- h src (inside the container).
  - Start: ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=j REF=1a7e0b637ed72085a1ba9f2e60e46624cb7aff8a TREE=s JOBS=4 PATCHES=/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/patches/gate-line-pr-form.patch bash /home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202/build-swdev.sh'
  - Wait for the marker /home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/build/build-j.done (the home folder is shared between the machines; a new file can appear some seconds late). A good marker reads like build-s.done. Wait with one shell command that loops until the marker exists (for example: timeout 540 bash -c 'until [ -e <marker> ]; do sleep 15; done'), and repeat the command when it times out. The build takes about 5 to 15 minutes. The log is build/build-j.log, the compile log build/build-j-ninja.log.
  - If the build fails by a mistake of yours (patch does not apply, wrong argument), fix it and try once more. If it fails for another reason, stop and report the log lines.
  - Leave the tree as it is after the build and say so.

Step 3, while the build runs: a small demonstration with clang++-19 of the container (work in a new folder under your OUT folder, which the container sees under the same path). One source file with a constexpr function ok(size_t) like group_heads_ok and three users: (1) "if constexpr (ok(N))" in a function template that is instantiated for N=16, with a call of an external function in the taken branch, (2) a plain run-time "if (ok(x))" on a function argument, (3) nothing else. Compile it with -std=c++20 at -O0 and at -O2 to an object file and list for each: is there a symbol of ok, is there a call of ok, are there compare instructions for 4 and 16 in user (1) and in user (2). This separates the three cases "kept as a function", "inlined", "evaluated by the compiler only". Keep the source, the commands and the listings.

Step 4, compare build j with build S (S = /home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked/swdbuild.s-1a7e0b63/opt/positron/bin/rinzler; j is staged as swdbuild.j-1a7e0b63 beside it). Run the compare tools on THIS machine (agentsrv), one heavy command at a time:
  - sha256 and size of both builds, and the record build/build-j.txt (tip, patches, sha256, TLS segment).
  - Section by section (readelf -SW): which sections are byte-equal and which differ, with sizes. For .text and .rodata give the number of differing bytes (text-compare.py does this for .text, .rodata, .tbss: read its usage). A debug section may differ by line numbers; say which sections differ and why you think so (label as hypothesis unless shown).
  - The attention function of Muse Glimmer: kernel-pair.py for the pair S and j (read its usage; the record keeps such outputs as build/kernel-pair-<pair>.txt; write yours to your OUT folder, not to the build record folder).
  - Symbols: does build j hold a function symbol of group_heads_ok or shape_ok (nm, .symtab and .dynsym)?
  - frame-read.py for j: thread-local block, frame, array places.
State the result plainly: equal machine code or not, and where not.

In "answer" give the result of the direct test in at most 8 sentences. Put the sha256 values, section results and times in "tables" and "claims".`,
  },
  {
    key: 'q2-block3',
    prompt: `${COMMON}

YOUR TASK: Q2, the file h/tron/kernels/amx_attn_transpose.hpp. OUT folder: ${RES}/q2-block3

First look (verify each point): the file is new in the PR (94 lines, 67 code lines) and is block 3 "transpose in a header" together with three changes in src/tron/kernels/amx_attn.cpp (the include, the constant TILE_FP32S that moved, and the old transpose loop that became one call of transpose_scores<group_heads>). The revert build h takes block 3 out with patches/revert-3-transpose.patch: it removes the include and puts the old loop back, and it leaves the header file in the tree. Build h ran in the passes 501 to 508.

Do these steps and store the raw outputs:
1. code/blocks.json and block-map.py: which block holds each changed code line of amx_attn_transpose.hpp? Is any code line of that file outside block 3? Quote the entries.
2. The revert: compare patches/revert-3-transpose.patch with build/build-h.diff (must be the same change) and with the PR diff (git show 67a380d9c0 -- src/tron/kernels/amx_attn.cpp): does the patch restore the old transpose loop and the constant exactly as the commit before the PR had them (compare with git show 1a7e0b637e:src/tron/kernels/amx_attn.cpp, code lines; the loop bound and the template context may differ, say how)? What does the patch NOT revert of block 3 (the header file stays on disk)?
3. Is the header compiled into build h? Show which files of the PR commit include amx_attn_transpose.hpp (git grep over the whole repository; product code against tests). Then check the builds: symbols of transpose_scores and store_transposed_rows in D against h (nm, demangled; they are inline templates and can be inlined away, so also search the file names in the debug line tables if the builds hold them: for example count the string amx_attn_transpose in D and in h with grep -a -c or strings, one build at a time). State what the builds show.
4. Where the code of block 3 lives in build D: inside which compiled functions (the two instantiations of qk_rowmajor_128x4?), their addresses and sizes in D and in h, and the difference of size. Can these functions run on the AMD CPU? (They are AMX kernels: show from the source who calls them and under which run-time condition.)
5. Does block 3 change the attention function of Muse Glimmer or the stack data? Read build/kernel-pair-D-h.txt and the rows of the builds D and h in andoria-07/places.json or the README section "Desk read of the revert builds": thread-local block, frame size, array places, instruction counts, equal or not.
6. The measured result of build h. From andoria-07/analysis-revert.json (passes 501 to 504), analysis-revert-second.json and analysis-revert-copies2.json (passes 505 to 508): the pairs C_h (reference to h), D_h (PR build to h), and h against each of the four copies of the PR build (D, r, E, s): mean, interval, the paired differences, the word of the rule. Read the decision rule of the record (README, "Predicted results of the revert runs" and "Second look of the revert runs") and say what the rule concludes for block 3.
7. Direction 1 of the search (changes added to the commit before the PR): block 3 was NOT added there. Find in the README why (grep "block 3", "transpose", "movers", "Desk read"), and say whether block 3 could be added alone to the commit before the PR at all (it uses group_heads_ok of block 1 and the template parameter of block 2).
8. Anything about this file that the search did NOT cover (for example: block 3 was taken out alone, never together with another block; tests of the PR that include the header are not in the build).

In "answer": yes or no first (is the file part of the 5 blocks, and was it reverted in the experiment), then the result with its numbers, then the limits. In "page_text_issues": where the page could make this easier to find.`,
  },
  {
    key: 'q3-second-p',
    prompt: `${COMMON}

YOUR TASK: Q3, the note "second P: thread-local block 14,449 -> 16,497 bytes". OUT folder: ${RES}/q3-second-p

First look (verify each point): P is the variable of line 198 of src/tron/kernels/amx_attn.cpp at the PR commit: "alignas(64) thread_local uint16_t P[TILE_ROWS_16][PAGE_TOKENS_64] = {};" (16 x 64 x 2 bytes = 2,048 bytes), a thread_local variable INSIDE the function weights_times_v_128x4. The PR made that function a template with the parameter group_heads. The lines 251 to 254 are two explicit instantiation definitions (not plain declarations): they make the compiler emit the function for 4 heads and for 16 heads. Each instantiation of a function template has its own copy of a static or thread_local local variable, so P exists twice: "second P" means the second copy of the buffer P, the one of the 16-head instantiation. The thread-local block of the build (program header PT_TLS) grows by 2,048 bytes.

Do these steps and store the raw outputs:
1. Source at both commits: the declaration of P with its surrounding lines, the template head, the explicit instantiations at the end of the file, and the declaration in h/tron/kernels/amx_attn_iface.hpp. Say exactly what kind of C++ construct the lines 251 to 254 are, and why the definition of the template is in the .cpp file (so that only these lines create the compiled functions).
2. The builds. For each of the 11 builds (C D S T U g b n h f m): the PT_TLS memory size (readelf -lW), and every thread-local symbol (type TLS in the symbol table) whose name ends in ::P or E1P or holds P_second or pv_weights_one_buffer: mangled name, demangled name (GNU c++filt may fail on names with a constraint: then explain the mangled name by hand: ILm4E = template argument 4, ILm16E = 16, E1P = the local variable P), offset in the block, size. One table. tls_read.py of the record does part of this: read it. Check: 16,497 - 14,449 = 2,048 = size of P.
3. The two compiled functions. In build D find the function symbols of weights_times_v_128x4 for 4 and for 16 heads (address, size). Disassemble both (address ranges) and show the instruction of each that takes the address of its P (an access through the fs segment register or a thread-pointer offset). Show that the two offsets differ, by how much, and that they match the two TLS symbols. In build C show the one function and its one P.
4. Which source line creates the second P: the explicit instantiation for 16 heads, the call from the attention function, or the gate line? Use build g (PR without the gate line: the attention function does not call the 16-head kernel there, first look) and build b (one shared buffer) and build T (a plain second buffer P_second on the commit before the PR). Say for each how many buffers it holds and its PT_TLS size.
5. The C++ rules, as external source with the section names and, if you can fetch them (https://eel.is/c++draft/temp.explicit and https://eel.is/c++draft/temp.fct.spec through the web-fetch agent or WebFetch), the sentences: an explicit instantiation definition; "each function template specialization instantiated from a template has its own copy of any static variable"; and the rule that makes this hold for thread_local block variables too (storage duration, [basic.stc.thread] / [stmt.dcl]).
6. Why a larger thread-local block matters here, from the record only (README: grep "TLS", "thread-local", "Rule for the stack pointer"): one or two sentences with the place in the README.
7. Write a clearer text for the page: (a) a short note for line 251, (b) a short note for line 253 (each at most about 60 characters, they sit at the right edge of a code line), (c) one or two caption sentences that say what "second P" is, and (d) a definition of "explicit instantiation" for the word list of the page. Plain English: short sentences, no idioms, each number with its unit.

In "answer": what "second P" is, and what the lines 251 to 254 are, in at most 8 short sentences, with the numbers of the builds.`,
  },
]

function verifyPrompt(task, finding) {
  return `${COMMON}

YOUR TASK: you are the VERIFIER of the check "${task.key}". Another agent did the task below and returned the result below. Try to REFUTE it. OUT folder: ${RES}/verify-${task.key}

How to verify:
- Do not trust the result, its stored files or its scripts. For each claim that carries the answer, get the number or the fact again with a command of YOUR OWN, where possible by another method than the first agent used (for example python on the ELF sections in place of a tool of the record, readelf in place of nm, cmp on dumped sections in place of a compare script, a direct read of the JSON in place of a quoted number). Store your outputs.
- Check the logic too: does the evidence carry the claim, or only something weaker? Is a count a count of the right thing? Is "equal" shown for the whole range or for a sample? Does a statement about "every build" cover every build?
- Check the answer against jhan's question: does it answer what was asked, and would a careful reader be misled by a word?
- Look for one thing the first agent did not look at and that could change the answer. Report it under extra_findings, also when it changes nothing.
- When you cannot check a claim, the verdict is "not checkable" with the reason. When in doubt between confirmed and refuted, do the extra command.
- Do not build anything and do not start anything on another machine. A build of the first agent (tag j) may exist already: you may read it.

THE TASK OF THE FIRST AGENT:
${task.prompt.slice(COMMON.length)}

THE RESULT OF THE FIRST AGENT (JSON):
${JSON.stringify(finding, null, 1)}`
}

phase('Investigate')
const results = await pipeline(
  TASKS,
  (task) => agent(task.prompt, { label: `investigate:${task.key}`, phase: 'Investigate', schema: FINDING }),
  (finding, task) => {
    if (!finding) return null
    return agent(verifyPrompt(task, finding), { label: `verify:${task.key}`, phase: 'Verify', schema: VERDICT })
      .then((verdict) => ({ key: task.key, finding, verdict }))
  },
)

const done = results.filter(Boolean)
log(`${done.length} of ${TASKS.length} checks came back with a verifier result`)

phase('Critic')
const CRITIC = {
  type: 'object',
  properties: {
    open_points: { type: 'array', items: { type: 'string' }, description: 'what is still not answered or weakly supported, each with the check that would close it' },
    contradictions: { type: 'array', items: { type: 'string' }, description: 'findings that contradict each other, the record or the page' },
    page_changes: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          where: { type: 'string' },
          current_text: { type: 'string' },
          problem: { type: 'string' },
          new_text: { type: 'string' },
        },
        required: ['where', 'problem', 'new_text'],
      },
    },
    answer_q1: { type: 'string' },
    answer_q2: { type: 'string' },
    answer_q3: { type: 'string' },
  },
  required: ['open_points', 'contradictions', 'page_changes', 'answer_q1', 'answer_q2', 'answer_q3'],
}
const critic = await agent(`${COMMON}

YOUR TASK: you are the completeness critic. Four checks ran, each with a verifier. Their results are below. OUT folder: ${RES}/critic

1. For each of jhan's three questions write the answer that the verified evidence supports (answer_q1, answer_q2, answer_q3): plain English, short sentences, one claim per sentence, each number with its unit, each code name explained at first use, the direct answer first. Use only claims that a verifier confirmed, or that you checked yourself now. Where a verifier corrected a claim, use the correction.
2. open_points: what do the answers still not cover? Think of what jhan would ask next. For Q1 in particular: jhan doubts that the gate line can have an effect. Is it shown, by measurement, (a) that no function call exists, (b) that the one-line form of the test build equals the form of the PR in the machine code, (c) what the gate line changes in the build (AMX branch in the attention function, frame size), and (d) that this change, not something else, is what moved the decode perf (read the record: README sections "Fixed-place runs", "Revert runs" and "What the results say")? Name each missing link.
3. contradictions: between the four results, between a result and the record (README), between a result and the page.
4. page_changes: read the live page text. The generator output is /home/jhan/workspace/intel-AMX/muse-glimmer/pr5022-bisect/pr5022-bisect.html (407 KB: grep for the passages, do not read all). Look at the code figure of part 1 (heading "The two code changes, with their surrounding code", Figure 2), at the word list ("Words used here"), at section C and section K of part 2. List each text that is wrong or that invites the misreadings of jhan's three questions, with the new text. Keep notes at the right edge of a code line under about 60 characters. Do not edit any file.

RESULTS (JSON):
${JSON.stringify(done, null, 1)}`, { label: 'critic', phase: 'Critic', schema: CRITIC })

return { checks: done, critic }
