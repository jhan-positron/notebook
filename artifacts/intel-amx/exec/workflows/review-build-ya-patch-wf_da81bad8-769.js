export const meta = {
  name: 'review-build-ya-patch',
  description: 'Review the test-build patch that makes the five work arrays of the AMX attention path movable, then try to refute each finding',
  phases: [
    { title: 'Review', detail: 'three reviewers with different lenses read the patch and the source' },
    { title: 'Verify', detail: 'one skeptic per finding tries to refute it' },
  ],
}

const COMMON = `
You review a small C++ patch of an EXPERIMENT build of "tron" (an inference program; this build is never merged, it only serves a timing test on an Intel Xeon with AMX).

Files (READ ONLY for you; a compile job is running in the patched tree, so do not create, edit or delete anything under these two trees, and do not start any build there):
- The patch: /home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/build-ya.patch (unified diff, 3 files).
- The patched tree ("build YA"): /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-ya
- The unpatched tree ("build Y", the base): /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y
- Changed files: h/tron/kernels/amx_attn_iface.hpp, src/tron/kernels/amx_attn.cpp, h/tron/models/self_attention.hpp. Related: h/tron/kernels/amx_attn_transpose.hpp, h/common/util.hpp (make_array_of, uninitialized), the tensor headers under h/tron/tensor and h/common.

Purpose of the patch. With AMX on, tron handles a full, fully visible KV page (64 key tokens) of Muse Glimmer (head size 128, kv_mul 16) in apply_dense_amx_page (self_attention.hpp), which calls the kernels qk_rowmajor_128x4 and weights_times_v_128x4 (amx_attn.cpp). That path has five work arrays: the packed query (attn_accum::amx_qpack, heap), s_transposed (stack of the QK kernel), s_pages (stack of apply_dense_amx_page), P (thread-local of the PV kernel) and amx_o (stack). The patch gives each array an environment switch (TRON_PROBE_AMX_Q/T/S/P/O_OFFSET, multiples of 64 from 0 to 4032, default 2048) that sets the array's start address modulo 4096, by placing the array inside a larger buffer. It also prints each array's address once per thread at first use. The timing test will then compare runs that differ only in these offsets. Build Y already does the same for the arrays of the other code path (namespace attn_probe in self_attention.hpp); the patch copies that style.

Requirements the patch must meet:
R1. For every allowed offset value of every switch, the program computes exactly what build Y computes (same numerics, same tokens). No out-of-bounds access, no uninitialized read that build Y did not have, no broken contract (zero padding of the packed query for 4-head models, zero rows of P for 4-head calls, 64-byte alignment where the kernels or views need it).
R2. Each switch sets the start address modulo 4096 of exactly its array, in every thread, and changes nothing else (no other array moves when a switch value changes; stack frame layout and thread-local layout do not depend on switch values).
R3. The code compiles with clang 19, libstdc++ 12, C++20 or later, in the translation units that include these headers (amx_attn.cpp is compiled with -mamx-tile -mamx-bf16; self_attention.hpp is included by model plugin translation units).
R4. The added hot-path cost is small and equal for every offset setting.

Rules for you: work only by reading files (Read, grep) and, if you want, by compiling tiny stand-alone test programs in a new folder under /tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/review-ya/<your lens name>/ (g++ or clang++ if present; at most 2 processes at a time; this machine allows few CPUs). Do not use ssh. Do not touch any other machine. Do not use git commands that write. Report only defects or risks that you can tie to a specific line; quote the line. If you find nothing in an area, say so in "checked_ok". Do not report style points.`

const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          title: { type: 'string' },
          severity: { type: 'string', enum: ['blocker', 'major', 'minor', 'note'] },
          file: { type: 'string' },
          line: { type: 'integer' },
          claim: { type: 'string' },
          evidence: { type: 'string' },
          suggested_fix: { type: 'string' },
        },
        required: ['title', 'severity', 'file', 'claim', 'evidence', 'suggested_fix'],
      },
    },
    checked_ok: { type: 'array', items: { type: 'string' } },
  },
  required: ['findings', 'checked_ok'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    is_real: { type: 'boolean' },
    confidence: { type: 'string', enum: ['low', 'medium', 'high'] },
    reasoning: { type: 'string' },
    corrected_fix: { type: 'string' },
  },
  required: ['is_real', 'confidence', 'reasoning', 'corrected_fix'],
}

const LENSES = [
  {
    key: 'cpp-correctness',
    prompt: `Your lens: C++ correctness (requirements R1 and R3). Check, line by line: every placement new (object lifetime, guaranteed copy elision of the prvalue from make_array_of, array placement new without a cookie), the size of every buffer against the largest offset 4032, the alignment of every pointer handed to code that needs 64-byte alignment (tensor<64> rows, const_view with VIEW_ALIGNED_TRUE, the packer contract), the rounding arithmetic of the thread-local P buffer (is the 3-page buffer always large enough, for every possible buffer address aligned to 64), strict aliasing, the inline variable amx_probe::offsets with a lambda initializer across translation units (one definition rule, initialization before first use, also when a static initializer of another translation unit could call the kernels), noexcept functions that call fprintf, use of gettid() (glibc 2.35 on the test machine, header and feature macro), [[unlikely]] syntax, static thread_local inside always_inline member function templates, std::byte arrays inside an over-aligned struct used as a std::vector element (does std::vector<amx_qpack_slot>::resize zero-fill new slots; does libstdc++ 12 call the aligned operator new for alignment 4096; does tron replace global operator new, and does that replacement honor the alignment: search the tree for "operator new"). Also check that nothing else in the tree still uses the old member amx_qpack_slot::v as an array or the old array types (sizeof(amx_o), std::size, range-for).`,
  },
  {
    key: 'same-results',
    prompt: `Your lens: same results as build Y (requirement R1). Read apply_dense_amx_page, packed_amx_query, the caller loop in self_attention.hpp, both kernels and transpose_scores in full, in both trees. For each of the five arrays, list every write and every read in program order and check that with the patch each read still sees the same values as in build Y, for every offset. Look for: a read of buffer bytes that are no longer written (for example padding columns of the packed query that the old code relied on being zero, for 4-head and for 16-head groups); rows of P that must stay zero for 4-head calls, given that P now lives at a set offset inside a zero-initialized thread-local buffer; the two template instantiations (4 heads, 16 heads) and whether they share or do not share buffers as before; s_pages now being a reference into a buffer instead of an object (any place that copied it, took sizeof it, or relied on its type); amx_o now a pointer (any sizeof or array-to-pointer difference); the vector amx_qpack resize when the minibatch grows or shrinks (old slots keep their content, new slots are zero; a slot is now 8192 bytes); any code path where the offset variable could be read before it is initialized. State clearly whether you found any way in which build YA could produce different numbers than build Y.`,
  },
  {
    key: 'measurement-validity',
    prompt: `Your lens: validity as a measurement instrument (requirements R2 and R4). Questions: (1) Is the list of five arrays complete? Read apply_dense_amx_page, the kernels, transpose_scores and its helpers (amx_attn_transpose.hpp) and list every memory object that the AMX path of one page visit writes or reads on the stack, in thread-local storage or on the heap (include small ones such as corr_arr, m_new_arr, sum_arr, unpacked_tile, the tile configuration, the scratchpad v_star/s_star/m_star), and say which of them the patch does not make movable. (2) For each switch: does a change of its value move only its array? Check that buffer sizes, stack frame layout and thread-local layout are compile-time constants that do not depend on the environment. (3) Does alignas(4096) on the stack objects really give a page-aligned buffer in every thread (the function is inlined into apply_page_tok, which already holds page-aligned buffers in build Y; the QK kernel in amx_attn.cpp gets its first over-aligned local with this patch)? (4) Does the page-aligned std::vector element really make every packed-query slot start at a page boundary (sizeof 8192, alignment 4096; which allocation function does the vector reach in this tree)? (5) The first-use report: is it correct per thread, can lines of different threads mix, could it be skipped or doubled, is the reported pointer the one the kernels use? (6) Hot-path cost per page visit of the added code (three thread-local flag tests, the rounding for P, loads of the offset variables): estimate in instructions and say whether it is the same for every offset setting. (7) Side effects on the other code path (the dot-product loop in apply_page_tok) and on the 4-head model: stack frame growth (about 20 KiB more in apply_page_tok and about 8 KiB in the QK kernel), thread-local block growth (two 12288-byte buffers in place of two 2048-byte arrays), and whether the worker threads' stack size can hold it (search for thread creation and stack size settings in the tree). (8) Anything that makes a timing comparison between two offset settings of this build unfair.`,
  },
]

const results = await pipeline(
  LENSES,
  lens => agent(COMMON + '\n\n' + lens.prompt + '\n\nReturn your findings in the structured output. Severity: blocker = wrong results, crash or a switch that does not do what it says; major = likely to distort the measurement or fail to compile; minor = small risk; note = worth knowing, no change needed.',
    { label: `review:${lens.key}`, phase: 'Review', schema: FINDINGS_SCHEMA }),
  (review, lens) => {
    if (!review) return { lens: lens.key, findings: [], checked_ok: [], failed: true }
    return parallel(review.findings.map((f, i) => () =>
      agent(COMMON + `\n\nAnother reviewer (lens "${lens.key}") reported the finding below. Your task: try to REFUTE it. Read the cited lines in the patched tree and in the base tree, and decide whether the defect or risk is real for this build and this use (a timing test of Muse Glimmer, 16 heads, on an Intel Xeon with AMX, glibc 2.35, clang 19, libstdc++ 12). If you can, prove your verdict with a tiny stand-alone test program in a new folder under /tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/review-ya/verify-${lens.key}-${i}/ (at most 2 processes at a time). If the finding is real, give the smallest correct fix as exact replacement code. If it is not real, say exactly why.\n\nFinding:\nTitle: ${f.title}\nSeverity: ${f.severity}\nFile: ${f.file}${f.line ? ' line ' + f.line : ''}\nClaim: ${f.claim}\nEvidence: ${f.evidence}\nSuggested fix: ${f.suggested_fix}`,
        { label: `verify:${lens.key}:${i}`, phase: 'Verify', schema: VERDICT_SCHEMA })
        .then(v => ({ ...f, verdict: v }))
    )).then(vs => ({ lens: lens.key, findings: vs.filter(Boolean), checked_ok: review.checked_ok }))
  }
)

return { results }
