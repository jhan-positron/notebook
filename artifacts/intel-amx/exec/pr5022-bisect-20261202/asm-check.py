#!/usr/bin/env python3
"""pr5022-bisect-20261202: measure again the facts of the check of the compiled builds (2026-12-03).

jhan asked three questions on the result page of the block search on 2026-12-03. Four checks answered them, and a
verifier repeated each check. This script measures the facts of these checks again in the 12 builds, with one
command, and it stops when a number differs from the verified results.

Words: tron = the inference program under test. rinzler = its production server. Build = one compiled rinzler.
PR 5022 = the tron merge commit 67a380d9c0. The commit before it is 1a7e0b637e. AMX = the tile-matrix instructions
of the Intel CPU. Gate = the compile-time condition shape_ok in h/tron/kernels/amx_attn_iface.hpp, with its helper
group_heads_ok and its user eligible. It decides which model shapes get the AMX code compiled into their attention
function. Attention function = the compiled function apply_page_range for the shape of Muse Glimmer, the copy that
the test runs (the record tool kernel-pair.py finds it). Frame = the stack memory of one call of it. Thread-local
block = the per-thread variables of a build (program header PT_TLS of the ELF file, the file format of a build).
.symtab = the full symbol table of a build. .dynsym = its dynamic symbol table: the names that the build takes from
shared libraries or offers to them.
PV kernel = the AMX function weights_times_v_128x4. QK kernel = the AMX function qk_rowmajor_128x4.
P = the thread-local buffer of 2,048 bytes inside the PV kernel. P_second = the plain second buffer of the test
builds T and U. pv_weights_one_buffer = the one shared buffer of the revert builds b and n. Constraint = the
requires clause of a C++ template. The compiler writes it into the symbol name of every compiled function of the
template, so the name group_heads_ok stands inside the names of other things. Key token = a token whose stored
key vector is read.

What the script reads per build, one heavy command at a time:
  1. sha256 and size of the build, and the memory size of the thread-local block (record tool tls_read.py)
  2. .symtab and .dynsym, read from the ELF file with struct:
     - symbols of group_heads_ok, shape_ok and eligible themselves
     - symbols that hold group_heads_ok only inside the constraint of another name: functions, thread-local objects
     - the compiled functions of the PV kernel and of the QK kernel, with size and template argument
  3. the buffers P, P_second and pv_weights_one_buffer: offset in the thread-local block, size (tls_read.py)
  4. the attention function, with the code of kernel-pair.py (nm, then objdump of its address range): size,
     instructions, frame, frame byte of the score array s_pages and of the query-vector copies dot_q, instructions
     of the loop per key token, calls into the namespace tron::amx_attn_h128g4
Pair: build S against build j, byte for byte, with the full sha256 of both.

Facts that this script does not measure again stand in FROM_EVIDENCE below. Each names the evidence files of the
checks and a text of each file. The script stops when a file does not hold its text.

EXPECTED below holds the verified results. Sources: the README of the record (tables "Desk read of the three
builds" and "Desk read of the revert builds", sha256 values), and the results of the four checks with their
verifiers (asm-check-20261203/workflow-result.json). The script compares every measured number with it. It prints
every difference and writes no summary when one differs.

Output: asm-check-20261203/summary.json and summary.md in the results folder of the record.
Usage: python3 -B asm-check.py      (no argument; about 30 seconds on the agent machine)
"""
import datetime
import hashlib
import importlib.util
import json
import os
import platform
import re
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203"
RESULTS = "/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202"
OWN = "/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.%s/opt/positron/bin/rinzler"
STAGE = "/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked/swdbuild.%s/opt/positron/bin/rinzler"
NS = "_ZN4tron15amx_attn_h128g4"          # the namespace tron::amx_attn_h128g4 in a symbol name
GATE = {"group_heads_ok": NS + "14group_heads_okE", "shape_ok": NS + "8shape_okE", "eligible": NS + "8eligibleI"}
MENTION = "14group_heads_okE"             # the name inside the constraint of another name
PV, QK = NS + "21weights_times_v_128x4", NS + "17qk_rowmajor_128x4"
PV_LOCAL = "_ZZN4tron15amx_attn_h128g421weights_times_v_128x4"     # a variable inside the PV kernel
ONE_BUFFER = NS + "L21pv_weights_one_bufferE"
AMX_CALLS = ["available", "begin_region", "end_region", "pack_q_group_128x4", "qk_rowmajor_128x4", "weights_times_v_128x4"]

BUILDS = [   # (letter, path, what it is)
    ("C", OWN % "a-1a7e0b63", "our build (2 models), commit before PR 5022 (the reference)"),
    ("D", OWN % "b-67a380d9", "our build (2 models), PR 5022"),
    ("S", STAGE % "s-1a7e0b63", "test build: commit before the PR + gate line, one-line test form"),
    ("T", STAGE % "t-1a7e0b63", "test build: commit before the PR + plain second buffer"),
    ("U", STAGE % "u-1a7e0b63", "test build: commit before the PR + both changes"),
    ("j", STAGE % "j-1a7e0b63", "test build: commit before the PR + gate line in the code form of the PR"),
    ("g", STAGE % "g-67a380d9", "revert build: PR without the gate line"),
    ("b", STAGE % "b-67a380d9", "revert build: PR with one buffer P"),
    ("n", STAGE % "n-67a380d9", "revert build: PR without the gate line, with one buffer P"),
    ("h", STAGE % "h-67a380d9", "revert build: PR without block 3 (transpose loop in the source file)"),
    ("f", STAGE % "f-67a380d9", "revert build: PR without block 4 (zero fill put back)"),
    ("m", STAGE % "m-67a380d9", "revert build: PR without block 5 (copy put back)"),
]

# ----------------------------------------------------------------------------- the verified results
# Attention function: (bytes, instructions, frame bytes, frame byte of s_pages, frame byte of dot_q,
#                      calls into the namespace, instructions of the loop per key token)
GATE_OFF = (10119, 1771, 9408, 576, 5248, 0, 204)      # the gate refuses 16 heads: no AMX code in the function
ONE_P = [("P", None, 5696, 2048)]
TEST_P = [("P", None, 5696, 2048), ("P_second", None, 7744, 2048)]
TWO_P = [("P", 4, 5696, 2048), ("P", 16, 7744, 2048)]
SHARED = [("pv_weights_one_buffer", None, 5696, 2048)]
PR_QK = [(4, 1487), (16, 1271)]
EXPECTED = {
    # letter: sha256 (first 16 digits), thread-local block, attention function, PV kernel functions (template
    # argument, bytes), buffers (name, template argument, offset, bytes), QK kernel functions, symbols with
    # group_heads_ok inside a constraint (functions, thread-local objects)
    "C": ("ed403f1ec3e95919", 14449, GATE_OFF, [(None, 706)], ONE_P, [(None, 1487)], (0, 0)),
    "D": ("c84f3bacabc40b83", 16497, (13181, 2316, 13824, 1472, 9664, 6, 207), [(4, 680), (16, 1269)], TWO_P, PR_QK, (6, 2)),
    "S": ("891c56b0df0fb469", 14449, (13239, 2328, 13824, 1472, 9664, 6, 208), [(None, 706)], ONE_P, [(None, 1487)], (0, 0)),
    "T": ("075a6d8693856d46", 16497, GATE_OFF, [(None, 713)], TEST_P, [(None, 1487)], (0, 0)),
    "U": ("3fef38c9aaa1e966", 16497, (13239, 2328, 13824, 1472, 9664, 6, 208), [(None, 713)], TEST_P, [(None, 1487)], (0, 0)),
    "j": ("891c56b0df0fb469", 14449, (13239, 2328, 13824, 1472, 9664, 6, 208), [(None, 706)], ONE_P, [(None, 1487)], (0, 0)),
    "g": ("c73d6bac9be82552", 16497, GATE_OFF, [(4, 680), (16, 1269)], TWO_P, PR_QK, (6, 2)),
    "b": ("c43cafaec1012c27", 14449, (13181, 2316, 13824, 1472, 9664, 6, 207), [(4, 706), (16, 1367)], SHARED, PR_QK, (6, 0)),
    "n": ("0ebc2e701f1028f7", 14449, GATE_OFF, [(4, 706), (16, 1367)], SHARED, PR_QK, (6, 0)),
    "h": ("34819ee90b104c95", 16497, (13181, 2316, 13824, 1472, 9664, 6, 207), [(4, 680), (16, 1269)], TWO_P, [(4, 1487), (16, 1487)], (6, 2)),
    "f": ("b8e49fd6e7ee024c", 16497, (13207, 2320, 13824, 1472, 9664, 6, 208), [(4, 680), (16, 1269)], TWO_P, PR_QK, (6, 2)),
    "m": ("4774f9f9f840d5d5", 16497, (13213, 2324, 13824, 1472, 9664, 6, 207), [(4, 680), (16, 1269)], TWO_P, PR_QK, (6, 2)),
}
EXPECTED_BYTES = {"S": 155342768, "j": 155342768}     # the size that the checks verified for the pair S and j
EXPECTED_SHA_S_J = "891c56b0df0fb46918a507b2f88d66e5c93ae1ee2cef8c758fb0626d6bf106e0"

# ----------------------------------------------------------------------------- facts that are not measured again
# value, unit, the sentence that the fact supports, and the evidence: (file, texts that the file must hold).
# A path without a leading slash lies in the folder asm-check-20261203.
FROM_EVIDENCE = [
    {"key": "gate_test_calls_of_available_per_call", "value": 1, "unit": "call of available() per call of the attention function",
     "supports": "With the gate line the attention function of Muse Glimmer calls available() (the test whether the CPU has AMX) once per call, on every CPU.",
     "evidence": [("critic/c4_frame_guard_blob.txt", ["## guard lines, build D", "1a4e0b0 <_ZN4tron15amx_attn_h128g49availableEv>"])],
     "note": "This script counts the same call in every build (summary.json, key attention_function.calls_into_amx_namespace of each build)."},
    {"key": "gate_test_zero_fill_per_call", "value": 128, "unit": "bytes per call of the attention function (2 stores of 64 bytes)",
     "supports": "With the gate line the attention function fills the 128-byte bitset amx_packed with zeros at every call, on every CPU.",
     "evidence": [("verify-q1-gate-asm/v6-guard-extra.txt", ["and the two bitset zero stores", "vmovdqa64 %zmm0,0x340(%rsp)", "vmovdqa64 %zmm0,0x300(%rsp)"]),
                  ("q1-gate-asm/src-67a380d9c0-self_attention.hpp.txt", ["std::bitset<max_minibatch_size> amx_packed;"])],
     "note": "The listing part of build C in the same file shows no such store."},
    {"key": "gate_test_byte_stores_per_call", "value": 1, "unit": "byte store per call of the attention function",
     "supports": "The attention function stores the result of available() in one byte of its frame.",
     "evidence": [("verify-q1-gate-asm/v6-guard-extra.txt", ["mov    %dl,0x15(%rsp)"])]},
    {"key": "gate_test_byte_compares_at_exit_per_call", "value": 1, "unit": "byte compare per call of the attention function",
     "supports": "At its exit the attention function tests the stored byte once more, in front of the call of end_region.",
     "evidence": [("verify-q1-gate-asm/v6-guard-extra.txt", ["1933d9b:\tcmpb   $0x0,0x15(%rsp)", "<NS::end_region>"])]},
    {"key": "gate_test_byte_compares_per_query_token_and_page", "value": 1, "unit": "byte compare per query token and page",
     "supports": "Per query token and page the attention function tests the stored byte once.",
     "evidence": [("verify-q1-gate-asm/v6-guard-D.txt", ["1931c6c:\tcmpb   $0x0,0x15(%rsp)"])],
     "note": "That this instruction runs once per query token and page is the reading of the verifier of the check q1-gate-asm (workflow-result.json)."},
    {"key": "gate_test_pointer_tests_per_query_token_and_page", "value": 1, "unit": "pointer test per query token and page",
     "supports": "Per query token and page the attention function tests once whether the pointer to the packed query is null.",
     "evidence": [("verify-q1-gate-asm/v6-guard-D.txt", ["1931eb9:\ttest   %r9,%r9"])],
     "note": "That this instruction runs once per query token and page is the reading of the verifier of the check q1-gate-asm (workflow-result.json)."},
    {"key": "key_token_loop_instructions", "value": {"S": 208, "C": 204}, "unit": "instructions of the compiled loop per key token",
     "supports": "The compiled loop per key token has 208 instructions in build S against 204 in build C. These are counts of the compiled loop, not of executed instructions.",
     "evidence": [("q1-gate-asm/s3-kernel-pair-C-S.txt", ["build C, loop per key token: +0xf6e to +0x135c, 204 instructions", "build S, loop per key token: +0x168e to +0x1a98, 208 instructions"]),
                  ("verify-q1-gate-asm/v3-token-loop-C-S.txt", ["204 instructions, 7 of them padding", "208 instructions, 7 of them padding"])],
     "note": "This script measures the same count in every build (summary.json, key attention_function.loop_per_key_token_instructions of each build)."},
    {"key": "gate_stack_objects", "value": 12608, "unit": "bytes",
     "parts": {"AMX score array s_pages": 4096, "AMX output array amx_o": 8192, "three arrays corr_arr, m_new_arr, sum_arr of 64 bytes each": 192, "bitset amx_packed": 128},
     "supports": "The stack objects that the compiler adds when the gate line accepts the shape have 12,608 bytes: 4,096 + 8,192 + 3 x 64 + 128.",
     "evidence": [("q1-gate-asm/src-67a380d9c0-self_attention.hpp.txt", [
                      "make_array_of<tensor<page::page_size>, operation_kv_mul>(uninitialized);",
                      "alignas(64) float amx_o[amx_attn_h128g4::TILE_ROWS_16 * operation_head_size];",
                      "float corr_arr[operation_kv_mul], m_new_arr[operation_kv_mul],",
                      "std::bitset<max_minibatch_size> amx_packed;"]),
                  ("verify-q1-gate-asm/v5-memset-S.txt", ["mov    $0x1000,%edx", "lea    0x25c0(%rsp),%rdi"]),
                  ("verify-q1-gate-asm/v6-guard-extra.txt", ["vmovdqa64 %zmm0,0x340(%rsp)", "vmovdqa64 %zmm0,0x300(%rsp)"]),
                  ("workflow-result.json", ["The stack objects that the gate switches on have 12,608 bytes"])],
     "note": "The sum stands in workflow-result.json only (correction of the verifier of the check q1-gate-asm). The other files show the parts: the source lines of the four kinds of object, the 4,096-byte fill of the AMX score array in build S, and the two 64-byte stores of the bitset."},
    {"key": "frame_bytes_of_the_arrays_of_the_normal_path", "unit": "frame byte (bytes from the stack pointer)",
     "value": {"score array s_pages": {"gate refuses 16 heads": 576, "gate accepts 16 heads": 1472},
               "query-vector copies dot_q": {"gate refuses 16 heads": 5248, "gate accepts 16 heads": 9664}},
     "supports": "The gate line moves the score array of the normal path from frame byte 576 to 1,472, and the query-vector copies from frame byte 5,248 to 9,664.",
     "evidence": [(RESULTS + "/andoria-07/places.json", ['"s_byte": 576', '"s_byte": 1472', '"q_byte": 5248', '"q_byte": 9664']),
                  ("q1-gate-asm/s5-frame-layout.txt", ["s_pages reached by stack pointer + 576; dot_q reached by stack pointer + 5248",
                                                       "s_pages reached by stack pointer + 1472; dot_q reached by stack pointer + 9664"])],
     "note": "This script measures the same frame bytes in every build (summary.json, keys s_pages_frame_byte and dot_q_frame_byte of each build)."},
    {"key": "frame_bytes_of_the_amx_arrays", "unit": "frame byte (bytes from the stack pointer)",
     "value": {"AMX output array amx_o": 1472, "AMX score array s_pages": 9664},
     "supports": "The compiler gives the AMX arrays the frame bytes of the arrays of the normal path: amx_o lies at frame byte 1,472, and the AMX score array at frame byte 9,664.",
     "evidence": [("q1-gate-asm/s5-frame-layout.txt", ["rcx = rsp+1472 (0x5c0), rsi = rsp+9664 (0x25c0)", "rdx = rsp+9664 (0x25c0)"])]},
    {"key": "debug_line_rows_of_amx_attn_transpose_hpp", "value": {"D": 147, "h": 0}, "unit": "rows of the debug line table that name the file",
     "supports": "The debug line data of build D names amx_attn_transpose.hpp in 147 rows. The debug line data of build h names it in 0 rows, so the header is not compiled into build h.",
     "evidence": [("q2-block3/s4_line_rows_D.txt", ["rows of the whole build that name amx_attn_transpose.hpp: 147"]),
                  ("q2-block3/s4_line_rows_h.txt", ["rows of the whole build that name amx_attn_transpose.hpp: 0"]),
                  ("verify-q2-block3/v4_dwarf_lines_D.txt", ["rows that name the file: 147"]),
                  ("verify-q2-block3/v4_dwarf_lines_h.txt", ["rows of the whole build that name 'amx_attn_transpose': 0"])]},
    {"key": "functions_16_bytes_off_modulo_64_in_build_h", "value": 29178, "unit": "function symbols",
     "supports": "29,178 functions of build h start at addresses that differ by 16 bytes modulo 64 from those of the PR build. They are the functions behind the 16-head QK kernel, which is 216 bytes larger in build h.",
     "evidence": [("q2-block3/s5_symbol_compare_D_h.txt", ["+26768 bytes (modulo 64: 16, modulo 4096: 2192):  29178 symbols", "1271 bytes in D, 0x1a53bc0 1487 bytes in h (+216)"]),
                  ("verify-q2-block3/v5_symbol_shift_D_h.txt", ["+26768 bytes (modulo 64: 16, modulo 4096: 2192):  29178 symbols"])],
     "note": "This script measures the two sizes of the 16-head QK kernel again (1,271 bytes in build D, 1,487 bytes in build h)."},
    {"key": "attention_statistics_amx_available_false", "value": 340, "unit": "of 340 attention statistics files of the block search",
     "supports": "All 340 attention statistics files of the block search on andoria-07 say amx_available false.",
     "evidence": [("critic/c7_amx_flag_counts.txt", ["files: 340", 'files with "amx_available":false : 340', 'files with "amx_available":true  : 0'])]},
    {"key": "attention_statistics_amx_visits_in_the_sampler_runs", "value": 0, "unit": "AMX visits in the 36 statistics files of the sampler runs",
     "supports": "The 36 statistics files of the sampler runs count 0 AMX visits. The 304 files of the counted passes hold no visit counts (statistics off).",
     "evidence": [("critic/c7_amx_flag_counts.txt", ['files with statistics on ("on":true)  : 36', 'files with statistics off ("on":false): 304',
                                                     "files that hold an AMX visit count above 0: 0", "files that hold an AMX visit count of 0   : 36"])]},
    {"key": "references_to_the_16_head_pv_kernel_in_build_g", "value": 0, "unit": "references (calls, jumps, stored addresses, relocation entries)",
     "supports": "Build g holds no reference to the 16-head PV kernel, and it still holds both buffers P. So the explicit instantiation for 16 heads creates the second P without any caller.",
     "evidence": [("verify-q3-second-p/v4-refs-all.txt", [
         "  PV kernel 0x1a51280, 1269 bytes, 16 heads\n    rel32 references in all executable sections: 0\n"
         "    8-byte address values in 22 allocated data sections: 0\n    relocation entries with this addend (.rela.dyn, .rela.plt): 0"])],
     "note": "This script measures again that build g holds the 16-head PV kernel (1,269 bytes) and both buffers P."},
]


def stop(text):
    sys.exit("asm-check.py: " + text)


def module(name, file):
    """A tool of the record as a module (its file name holds a dash, so a plain import does not work)."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def sha256(path):
    h, size = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 24), b""):
            h.update(part)
            size += len(part)
    return h.hexdigest(), size


def same_bytes(a, b):
    """(bytes compared, offset of the first differing byte or None)."""
    done = 0
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x, y = fa.read(1 << 24), fb.read(1 << 24)
            if x != y:
                first = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
                return done + first, done + first
            if not x:
                return done, None
            done += len(x)


def symbol_tables(path):
    """{".symtab": [...], ".dynsym": [...]} with one (name, type, address or offset, size) per symbol.
    Type: 2 = function, 6 = thread-local object (ELF symbol types STT_FUNC and STT_TLS)."""
    tables = {}
    with open(path, "rb") as f:
        eh = f.read(64)
        if eh[:4] != b"\x7fELF" or eh[4] != 2:
            stop("%s is not a 64-bit ELF file" % path)
        e_shoff = struct.unpack_from("<Q", eh, 40)[0]
        e_shentsize, e_shnum = struct.unpack_from("<HH", eh, 58)
        secs = []
        for i in range(e_shnum):
            f.seek(e_shoff + i * e_shentsize)
            secs.append(struct.unpack("<IIQQQQIIQQ", f.read(64)))
        for s in secs:
            if s[1] in (2, 11):      # SHT_SYMTAB, SHT_DYNSYM
                f.seek(secs[s[6]][4])
                strtab = f.read(secs[s[6]][5])
                f.seek(s[4])
                rows = []
                for st_name, st_info, _, _, st_value, st_size in struct.iter_unpack("<IBBHQQ", f.read(s[5])):
                    rows.append((strtab[st_name:strtab.index(b"\0", st_name)].decode("ascii", "replace"), st_info & 0xf, st_value, st_size))
                tables[".symtab" if s[1] == 2 else ".dynsym"] = rows
    if sorted(tables) != [".dynsym", ".symtab"]:
        stop("%s: the build has no .symtab or no .dynsym (found: %s)" % (path, ", ".join(sorted(tables)) or "none"))
    return tables


def short(name):
    """(function name, template argument or None) of a symbol of the namespace tron::amx_attn_h128g4."""
    rest = name[len(NS):]
    m = re.match(r"(\d+)", rest)
    if not m:
        return rest, None
    end = m.end() + int(m.group(1))
    arg = re.match(r"ILm(\d+)E", rest[end:])
    return rest[m.end():end], int(arg.group(1)) if arg else None


def shown(name, arg):
    return name if arg is None else "%s<%d>" % (name, arg)


def frame_byte(text):
    m = re.match(r"stack pointer \+ (\d+)$", text or "")
    return int(m.group(1)) if m else None


def read_build(kp, tls_read, letter, path, what):
    digest, size = sha256(path)
    (_, tls_mem, tls_align), tls_syms = tls_read.read(path, 1)
    tables = symbol_tables(path)
    symtab = tables[".symtab"]
    gate = {key: {t: sum(1 for row in tables[t] if row[0].startswith(prefix)) for t in (".symtab", ".dynsym")} for key, prefix in GATE.items()}
    mention = sorted(set(row for row in symtab if MENTION in row[0] and not row[0].startswith(GATE["group_heads_ok"])))
    functions = sorted(set(row for row in symtab if row[1] == 2 and row[0].startswith(NS)), key=lambda row: row[2])
    by_address = {}
    for row in functions:
        by_address.setdefault(row[2], row[0])

    def compiled(prefix):
        return [{"template_argument": short(row[0])[1], "bytes": row[3], "address": "0x%x" % row[2], "symbol": row[0]}
                for row in functions if row[0].startswith(prefix)]

    buffers = []
    for value, sz, name in tls_syms:
        if name.startswith(PV_LOCAL) and name.endswith("E1P"):
            buffers.append({"name": "P", "template_argument": short("_" + name[2:])[1], "offset": value, "bytes": sz, "symbol": name})
        elif name.startswith(PV_LOCAL) and name.endswith("E8P_second"):
            buffers.append({"name": "P_second", "template_argument": short("_" + name[2:])[1], "offset": value, "bytes": sz, "symbol": name})
        elif name == ONE_BUFFER:
            buffers.append({"name": "pv_weights_one_buffer", "template_argument": None, "offset": value, "bytes": sz, "symbol": name})

    start, fsize_bytes, _ = kp.kernel_symbol(path, "G")       # heavy: nm
    L = kp.listing(path, start, fsize_bytes)                  # heavy: objdump of one address range
    frame, align = kp.frame(L)
    lo, hi, _ = kp.dot_loop(L)
    s_text, q_text, _, _ = kp.array_access(L, lo, hi)
    tok = kp.token_loop(L, lo, hi)
    direct, indirect, into = 0, 0, []
    for _, t in L:
        if t.startswith("call"):
            m = re.match(r"call ([0-9a-f]+) <", t)
            if not m:
                indirect += 1
                continue
            direct += 1
            if int(m.group(1), 16) in by_address:
                into.append(shown(*short(by_address[int(m.group(1), 16)])))
    return {
        "what": what, "path": path, "sha256": digest, "sha256_first_16": digest[:16], "bytes": size,
        "thread_local_block_bytes": tls_mem, "thread_local_block_alignment": tls_align,
        "symtab_entries": len(symtab), "dynsym_entries": len(tables[".dynsym"]),
        "gate_symbols": gate,
        "group_heads_ok_inside_a_constraint": {
            "functions": sum(1 for row in mention if row[1] == 2), "thread_local_objects": sum(1 for row in mention if row[1] == 6),
            "other": sum(1 for row in mention if row[1] not in (2, 6)), "symbols": [row[0] for row in mention]},
        "attention_function": {
            "address": "0x%x" % start, "bytes": fsize_bytes, "instructions": len(L), "frame_bytes": frame, "frame_alignment": align,
            "s_pages_frame_byte": frame_byte(s_text), "dot_q_frame_byte": frame_byte(q_text),
            "loop_per_key_token_instructions": tok["instructions"] if tok else None,
            "direct_calls": direct, "indirect_calls": indirect,
            "calls_into_amx_namespace": {"count": len(into), "names": into}},
        "pv_kernel_functions": compiled(PV), "qk_kernel_functions": compiled(QK), "buffers": buffers,
    }


def compare(letter, got):
    """(number of comparisons, the differences as texts) of one build against EXPECTED."""
    sha, tls, att, pv, bufs, qk, mention = EXPECTED[letter]
    a = got["attention_function"]
    bad, done = [], [0]

    def need(what, measured, expected):
        done[0] += 1
        if measured != expected:
            bad.append("build %s, %s: measured %r, verified result %r" % (letter, what, measured, expected))

    need("sha256 (first 16 digits)", got["sha256_first_16"], sha)
    if letter in EXPECTED_BYTES:
        need("size in bytes", got["bytes"], EXPECTED_BYTES[letter])
    need("thread-local block in bytes", got["thread_local_block_bytes"], tls)
    for key, counts in got["gate_symbols"].items():
        for table, count in counts.items():
            need("symbols of %s itself in %s" % (key, table), count, 0)
    m = got["group_heads_ok_inside_a_constraint"]
    need("symbols with group_heads_ok inside a constraint (functions, thread-local objects, other)",
         (m["functions"], m["thread_local_objects"], m["other"]), mention + (0,))
    need("attention function (bytes, instructions, frame, frame byte of s_pages, frame byte of dot_q, calls into the namespace, loop per key token)",
         (a["bytes"], a["instructions"], a["frame_bytes"], a["s_pages_frame_byte"], a["dot_q_frame_byte"],
          a["calls_into_amx_namespace"]["count"], a["loop_per_key_token_instructions"]), att)
    if att[5]:
        need("names of the calls into the namespace", sorted(n.split("<")[0] for n in a["calls_into_amx_namespace"]["names"]), AMX_CALLS)
    need("indirect calls in the attention function", a["indirect_calls"], 0)
    need("PV kernel functions (template argument, bytes)", [(f["template_argument"], f["bytes"]) for f in got["pv_kernel_functions"]], pv)
    need("QK kernel functions (template argument, bytes)", [(f["template_argument"], f["bytes"]) for f in got["qk_kernel_functions"]], qk)
    need("buffers (name, template argument, offset, bytes)",
         [(b["name"], b["template_argument"], b["offset"], b["bytes"]) for b in got["buffers"]], bufs)
    return done[0], bad


def evidence():
    """FROM_EVIDENCE with absolute paths, after a check that every file holds its texts."""
    out, bad = [], []
    for fact in FROM_EVIDENCE:
        files = []
        for rel, texts in fact["evidence"]:
            path = rel if rel.startswith("/") else os.path.join(OUT, rel)
            if not os.path.exists(path):
                bad.append("fact %s: the evidence file %s does not exist" % (fact["key"], path))
                continue
            body = open(path, encoding="utf-8", errors="replace").read()
            for text in texts:
                if text not in body:
                    bad.append("fact %s: the evidence file %s does not hold the text %r" % (fact["key"], path, text))
            files.append({"file": path, "seen": texts})
        item = {k: v for k, v in fact.items() if k != "evidence"}
        item["evidence_files"] = files
        out.append(item)
    return out, bad


def n(x):
    return "none" if x is None else format(x, ",")


def markdown(doc):
    b = doc["builds"]
    md = ["# Check of the compiled builds: the facts, measured again", "",
          "Written by `exec/pr5022-bisect-20261202/asm-check.py` on %s UTC on the machine %s. Every measured number" % (doc["written_utc"], doc["machine"]),
          "equals the verified result of the checks of 2026-12-03 (%d comparisons, 0 differences)." % doc["comparisons"], "",
          "Words: a build = one compiled rinzler (the tron server). Gate functions = `group_heads_ok`, `shape_ok` and",
          "`eligible`, the compile-time condition that decides which model shapes get the AMX code (AMX = the tile-matrix",
          "instructions of the Intel CPU). Attention function = the compiled function `apply_page_range` for the shape of Muse",
          "Glimmer. Frame = the stack memory of one call of it. Thread-local block = the per-thread variables of a build",
          "(program header PT_TLS). `.symtab` = the full symbol table of a build. `.dynsym` = its dynamic symbol table: the names",
          "that the build takes from shared libraries or offers to them. PV kernel = `weights_times_v_128x4`. QK kernel = `qk_rowmajor_128x4`. `P` = the thread-local",
          "buffer of the PV kernel.", "",
          "## The 12 builds", "",
          "| Build | What it is | sha256 (first 16 digits) | Size (bytes) | Thread-local block (bytes) |", "|---|---|---|---|---|"]
    for k, r in b.items():
        md.append("| %s | %s | `%s` | %s | %s |" % (k, r["what"], r["sha256_first_16"], n(r["bytes"]), n(r["thread_local_block_bytes"])))
    md += ["", "## Symbols of the gate functions", "",
           "Columns 2 to 4: symbols whose name starts with the name of the function itself, in `.symtab` + `.dynsym`. Columns 5",
           "and 6: symbols of `.symtab` that hold `group_heads_ok` only inside the constraint (the requires clause) of another",
           "name.", "",
           "| Build | `group_heads_ok` itself | `shape_ok` itself | `eligible` itself | In a constraint: functions | In a constraint: thread-local objects | Entries of `.symtab` | Entries of `.dynsym` |",
           "|---|---|---|---|---|---|---|---|"]
    for k, r in b.items():
        g, m = r["gate_symbols"], r["group_heads_ok_inside_a_constraint"]
        md.append("| %s | %s | %s | %s | %d | %d | %s | %s |" % (
            k, *("%d + %d" % (g[x][".symtab"], g[x][".dynsym"]) for x in ("group_heads_ok", "shape_ok", "eligible")),
            m["functions"], m["thread_local_objects"], n(r["symtab_entries"]), n(r["dynsym_entries"])))
    md += ["", "## The attention function of Muse Glimmer (found and read with the code of `kernel-pair.py`)", "",
           "Frame byte = bytes from the stack pointer. `s_pages` = the score array of the normal path. `dot_q` = the copies of the",
           "query vectors. The loop per key token is a count of the compiled loop, not of executed instructions.", "",
           "| Build | Size (bytes) | Instructions | Frame (bytes) | `s_pages` at frame byte | `dot_q` at frame byte | Loop per key token (instructions) | Direct calls | Calls into `tron::amx_attn_h128g4` | Names of these calls |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in b.items():
        a = r["attention_function"]
        md.append("| %s | %s | %s | %s | %s | %s | %s | %d | %d | %s |" % (
            k, n(a["bytes"]), n(a["instructions"]), n(a["frame_bytes"]), n(a["s_pages_frame_byte"]), n(a["dot_q_frame_byte"]),
            n(a["loop_per_key_token_instructions"]), a["direct_calls"], a["calls_into_amx_namespace"]["count"],
            ", ".join("`%s`" % x for x in a["calls_into_amx_namespace"]["names"]) or "none"))
    md += ["", "No build has an indirect call in the attention function.", "",
           "## The compiled functions of the PV kernel, and the thread-local buffers", "",
           "| Build | Compiled functions of `weights_times_v_128x4` | Size of each (bytes), with the template argument | Buffers: name, offset in the thread-local block, size (bytes) |",
           "|---|---|---|---|"]
    for k, r in b.items():
        md.append("| %s | %d | %s | %s |" % (
            k, len(r["pv_kernel_functions"]),
            ", ".join("%s (%s)" % (n(f["bytes"]), "no template" if f["template_argument"] is None else "%d heads" % f["template_argument"]) for f in r["pv_kernel_functions"]),
            "; ".join("`%s`%s at %s, %s" % (x["name"], "" if x["template_argument"] is None else " of the %d-head function" % x["template_argument"],
                                            n(x["offset"]), n(x["bytes"])) for x in r["buffers"])))
    md += ["", "## The compiled functions of the QK kernel", "",
           "| Build | Compiled functions of `qk_rowmajor_128x4` | Size of each (bytes), with the template argument |", "|---|---|---|"]
    for k, r in b.items():
        md.append("| %s | %d | %s |" % (k, len(r["qk_kernel_functions"]), ", ".join(
            "%s (%s)" % (n(f["bytes"]), "no template" if f["template_argument"] is None else "%d heads" % f["template_argument"]) for f in r["qk_kernel_functions"])))
    p = doc["pairs"]["S_j"]
    md += ["", "## Build S against build j, byte for byte", "",
           "- sha256 of build S: `%s`" % p["sha256_S"], "- sha256 of build j: `%s`" % p["sha256_j"],
           "- Size: %s bytes each. Bytes compared: %s. Differing bytes: %s." % (n(p["bytes_S"]), n(p["bytes_compared"]), "none" if p["equal"] else "yes"),
           "- Result: %s." % ("the two builds are equal byte for byte" if p["equal"] else "THE TWO BUILDS DIFFER"),
           "", "## Facts from the evidence of the checks (not measured again by this script)", "",
           "The script checked that every evidence file holds the text that carries the value. The paths are folders of",
           "`exec/results/pr5022-bisect-20261202/asm-check-20261203` unless they start with a slash.", "",
           "| Value | Unit | Sentence that the fact supports | Evidence files |", "|---|---|---|---|"]
    for f in doc["from_evidence"]:
        value = f["value"]
        if isinstance(value, dict):
            value = "; ".join("%s: %s" % (k, ", ".join("%s %s" % (kk, n(vv)) for kk, vv in v.items()) if isinstance(v, dict) else n(v)) for k, v in value.items())
        else:
            value = n(value)
        files = ", ".join("`%s`" % (e["file"][len(OUT) + 1:] if e["file"].startswith(OUT + "/") else e["file"]) for e in f["evidence_files"])
        md.append("| %s | %s | %s%s | %s |" % (value, f["unit"], f["supports"], " Note: " + f["note"] if f.get("note") else "", files))
    return "\n".join(md) + "\n"


def main():
    kp = module("kernel_pair", "kernel-pair.py")
    tls_read = module("tls_read", "tls_read.py")
    facts, bad = evidence()
    builds, comparisons = {}, 0
    for letter, path, what in BUILDS:
        if not os.path.exists(path):
            stop("build %s is not at %s" % (letter, path))
        print("build %s ..." % letter, flush=True)
        builds[letter] = read_build(kp, tls_read, letter, path, what)
        count, differences = compare(letter, builds[letter])
        comparisons += count
        bad += differences
        print("   %d comparisons, %s" % (count, "all equal to the verified results" if not differences else "%d DIFFERENT" % len(differences)), flush=True)
    s, j = builds["S"], builds["j"]
    compared, first = same_bytes(s["path"], j["path"])
    pair = {"sha256_S": s["sha256"], "sha256_j": j["sha256"], "bytes_S": s["bytes"], "bytes_j": j["bytes"],
            "bytes_compared": compared, "first_differing_offset": first,
            "equal": first is None and s["sha256"] == j["sha256"] and s["bytes"] == j["bytes"] == compared}
    comparisons += 2
    if not pair["equal"]:
        bad.append("build S and build j are not equal: sha256 %s against %s, %d against %d bytes, first differing offset %r" % (
            s["sha256"], j["sha256"], s["bytes"], j["bytes"], first))
    if s["sha256"] != EXPECTED_SHA_S_J:
        bad.append("build S: full sha256 %s, verified result %s" % (s["sha256"], EXPECTED_SHA_S_J))
    if bad:
        stop("%d differences against the verified results, no summary written:\n   " % len(bad) + "\n   ".join(bad))
    doc = {"written_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
           "tool": os.path.abspath(__file__), "machine": platform.node(),
           "tools": {"python": platform.python_version(),
                     "nm": subprocess.run(["nm", "--version"], capture_output=True, text=True).stdout.split("\n")[0],
                     "objdump": subprocess.run(["objdump", "--version"], capture_output=True, text=True).stdout.split("\n")[0]},
           "comparisons": comparisons, "differences": 0,
           "builds": builds, "pairs": {"S_j": pair}, "from_evidence": facts}
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as f:
        f.write(markdown(doc))
    print("%d comparisons with the verified results, 0 differences; %d facts from the evidence, every file holds its text" % (comparisons, len(facts)))
    print("written: %s/summary.json and summary.md" % OUT)


if __name__ == "__main__":
    main()
