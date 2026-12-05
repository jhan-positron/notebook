#!/usr/bin/env python3
"""intel-amd-followup-20261203: write the run lists of the queues "aq" and "aq2" on delphi-3b35 (the Intel test
machine). They complete item 3 of jhan's prompt (the test with AMX on): they move the work arrays of the AMX code.
Design and rules: intel-queue.md in this folder, section "Part 3".

Words: tron = the inference program under test. rinzler = its production server. AMX = an instruction set of the
Intel CPU. AMX code = the code path of tron that handles a full, fully visible KV page (64 key tokens) with AMX.
Arm = one build under test in the run scripts. Arm YB = test build YB: probe build Y (commit 8ea3868a3f) plus the
patch build-yb.patch, which gives each of the five work arrays of the AMX code a switch for its offset. (Arm YA with
build-ya.patch was the first form of this build. It ran the same-tokens check and 4 trial runs only: a review found
that its packed queries did not lie side by side as in build Y.) Arm y = the
nightly build of 2026-11-26. Offset = the start address of an array modulo 4,096 bytes. Placement = one offset for
each of the five arrays. Cell T = Muse Glimmer 30B on one engine with 4 users, prompt 2048 and 1,024 generated
tokens. Cell X = the same with 16 users. Cell H = the same engine with 4 users, prompt 1024 and 1,536 generated
tokens. Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1).

The five arrays and their switches (amx_probe in h/tron/kernels/amx_attn_iface.hpp of the patched tree):
  Q  TRON_PROBE_AMX_Q_OFFSET  the packed query (heap, 4,096 bytes)
  T  TRON_PROBE_AMX_T_OFFSET  s_transposed, the scores as the tiles store them (stack, 4,096 bytes)
  S  TRON_PROBE_AMX_S_OFFSET  s_pages of the AMX code, the scores that the softmax step rewrites (stack, 4,096 bytes)
  P  TRON_PROBE_AMX_P_OFFSET  the weights as bf16 (thread-local, 2,048 bytes)
  O  TRON_PROBE_AMX_O_OFFSET  the output of the second AMX kernel (stack, 8,192 bytes)
The arrays of the dot-product loop stay in every run where setting B0 of the earlier queue put them (the array
that the softmax step writes at offset 2,304).

Queue aq:
  part A  the comparison of the earlier queue on the array with the same role: S at offset 512 (setting SA) against
          S at offset 2,304 (setting SB), the four other arrays at their offsets of placement 0. 6 rounds per cell.
          Passes: cell T SA 95000+k, SB 95100+k. Cell X SA 96000+k, SB 96100+k. SA runs first in the rounds 1, 4, 5.
  part B  the scan. 40 placements, drawn with a fixed seed: every array takes 40 different offsets of the 64
          possible ones (multiples of 64), in a random order of its own. Placement 0 is one more draw and serves as
          the base. Per cell 8 blocks of [one run of placement 0, five runs of placements]. Passes: cell T base
          97000+j, placement i 97100+i. Cell X base 98000+j, placement i 98100+i.
  refs    nightly build y (arm y) in cell H at its default setting (AMX on): 80911 at the start, 80912 in the
          middle, 80913 at the end.
  One round holds the blocks [T scan block, T part A pair, X scan block, X part A pair] (rounds 7 and 8: the scan
  blocks only). The block order turns by one place from round to round.
Queue aq2 (written after the read-out of part B):
  part C  per cell the placement with the highest layer time of the scan (setting CS) against the one with the
          lowest (setting CF), 6 rounds. Passes: cell T CS 99000+k, CF 99100+k. Cell X CS 99200+k, CF 99300+k.
  part D  the control of the patch itself: probe build Y (setting DY, arm Y) against test build YB with four arrays at
          the offsets that they have in rinzler of build Y (setting DB: S 0, O 0, T 3,968, P 1,472; the offsets of
          build Y were read from its compiled code by a reviewer, the one of P is an estimate). Build Y does not print
          where its packed queries stand, so Q takes its offset of placement 0. 6 rounds per cell. Passes: cell T DY
          99400+k, DB 99500+k. Cell X DY 99600+k, DB 99700+k. Both sides of a pair carry the same environment text.
  part E  the offsets of build Y against placement 0, both in test build YB: the DB runs of part D against runs at
          placement 0 (setting E0) in the same rounds. Passes: cell T E0 99800+k, cell X E0 99900+k.
  part F  the places of the nightly build y against placement 0, both in test build YB (added 2026-12-04, before the
          first run of the queue aq2). Setting N: T 3,008, S 512, P 1,792, O 512, as register samples of the nightly
          build y show them in every worker thread (run H__y__p39107, tool amx-places.py), with Q of placement 0.
          Its pairs: N against the E0 runs of the same rounds. Passes: cell T N 89100+k, cell X N 89300+k.
  part G  setting N against setting N2. N2 is N with the three stack arrays moved by 1,792 bytes (T 704, S 2,304,
          O 2,304). The move takes the score array from offset 512 to 2,304, the two places of the earlier
          comparison "slow place against fast place". Passes: cell T N2 89200+k, cell X N2 89400+k.
          Order inside a round: DY, DB, E0, N, N2, or the reverse. So each comparison uses two neighbours.
  refs    three reference runs, as in the queue aq: 80914 before the first round, 80915 after round 3, 80916 after
          the last round (changed 2026-12-04 after the review of the tools: one run at the end gave no span).
Queue aq2p (the four position runs; it runs BEFORE the queue aq2, so that the places are read before the timing runs):
          four runs with the register sampler spsample, AMX on: nightly build y in cell T (80921) and cell X
          (80922), probe build Y in cell T (80923) and cell X (80924). They give no time value. amx-places.py reads
          the places of the arrays. When they show other places than OFFSETS_OF_NIGHTLY or OFFSETS_OF_Y below, these
          two constants are corrected before the run list of the queue aq2 is written (rule in intel-queue.md).
Queue aq3 (the second pass of the scan; added 2026-12-04 21:18 UTC, before the final read-out of the queue aq):
          a cell gets a second pass when the final read-out of the queue aq says that the scan alone does not exclude
          a difference of the limit in it. Per cell the 40 placements once more, in a new random order (seed text
          "<SEED>-<cell>-2"), in 8 blocks of [five runs of placements, then one run of placement 0]. A cell runs as
          one group. Passes: cell T base 97200+j, placement i 97300+i. Cell X base 98200+j, placement i 98300+i.
  refs    nightly build y in cell H: 80917 before the first block, 80918 after half of the blocks, 80919 at the end.

Usage: make-aq-spec.py queue > i3b35/specs/aq.spec
       make-aq-spec.py smoke > i3b35/specs/smoke-aq.spec
       make-aq-spec.py placements        (prints the table of the placements)
       make-aq-spec.py json              (the same as JSON, for the read-out)
       make-aq-spec.py positions wrap=<staged script folder> > i3b35/specs/aq2p.spec      (4 run lines)
       make-aq-spec.py part-c T:<slow>:<fast> X:<slow>:<fast> > i3b35/specs/aq2.spec     (placement numbers; 87 run lines)
       make-aq-spec.py scan2 T [X] > i3b35/specs/aq3.spec     (the cells with a second pass; 51 run lines for one cell, 99 for two)
Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
"""
import importlib.util
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "intel-amd-diff-20261202")
USERS = {"T": 4, "X": 16}
ARRAYS = ("Q", "T", "S", "P", "O")
SEED = 20261204
N_PLACEMENTS, PER_BLOCK, BLOCKS, ROUNDS_A, ROUNDS_C = 40, 5, 8, 6, 6
PASS_A = {"T": {"SA": 95000, "SB": 95100}, "X": {"SA": 96000, "SB": 96100}}
PASS_BASE = {"T": 97000, "X": 98000}
PASS_PLACE = {"T": 97100, "X": 98100}
PASS_C = {"T": {"CS": 99000, "CF": 99100}, "X": {"CS": 99200, "CF": 99300}}
PASS_D = {"T": {"DY": 99400, "DB": 99500}, "X": {"DY": 99600, "DB": 99700}}
ROUNDS_D = 6
# Part E: test build YB at placement 0, in the rounds of part D. Its pairs with the DB runs compare the placement
# that build Y has for T, S, P and O with the base placement of the scan.
PASS_E = {"T": 99800, "X": 99900}
# Where four of the arrays stand in rinzler of build Y. T, S and O are read from the compiled build. P is an estimate:
# thread pointer minus 12,416 bytes in rinzler of build Y, with a thread pointer at offset 1,600 (glibc 2.35 workers).
# In runtron of build Y the same rule gives 2,944. The Q offset of build Y is not measured, so Q keeps placement 0.
OFFSETS_OF_Y = {"T": 3968, "S": 0, "P": 1472, "O": 0}
# Parts F and G. Where four of the arrays stand in rinzler of the nightly build y (package 2026.11.26-d78690db): read
# from the register samples of run H__y__p39107 of 2026-12-01 (4 users, prompt 1024, AMX on) with amx-places.py. Every
# sampled worker thread shows these values. The packed query has a place of its own in each worker there, so Q keeps
# placement 0. STACK_MOVE takes the score array S from 512 to 2,304.
OFFSETS_OF_NIGHTLY = {"T": 3008, "S": 512, "P": 1792, "O": 512}
STACK_MOVE = 1792
PASS_N = {"T": {"N": 89100, "N2": 89200}, "X": {"N": 89300, "N2": 89400}}
PASS_POS = {"T": {"y": 80921, "Y": 80923}, "X": {"y": 80922, "Y": 80924}}
# The wrap script of a position run: the sampler reads from 18 s to 58 s after the start of the server in cell T, and
# from 40 s to 90 s in cell X (16 users need about 31 s to the first token).
WRAP_SCRIPT = {"T": "spwrap.sh", "X": "spwrap-x.sh"}
REFS = (80911, 80912, 80913)
REFS_C = (80914, 80915, 80916)      # queue aq2: before round 1, after round 3, after round 6
REFS_3 = (80917, 80918, 80919)      # queue aq3: before the first block, after half of the blocks, after the last block
PASS_BASE2 = {"T": 97200, "X": 98200}
PASS_PLACE2 = {"T": 97300, "X": 98300}
S_A, S_B = 512, 2304
ARM = "YB"


def base_environment():
    """Setting B0 of the earlier queue for the arrays of the dot-product loop, with tron's timers on."""
    spec = importlib.util.spec_from_file_location("make_k10_spec", os.path.join(OLD, "make-k10-spec.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    env = m.environments("amd")["B0"]
    assert "TRON_ATTN_STATS=1" in env.split() and "TRON_PROBE_S_OFFSET=2304" in env.split()
    assert "TRON_AMX_DISABLE" not in env and "K_PREFETCH" not in env and "TRON_PROBE_AMX" not in env
    return env


def placements():
    """Placement 0 (the base) and the placements 1 to 40. Each is a dict {array letter: offset}."""
    rng = random.Random(SEED)
    base = {a: 64 * rng.randrange(64) for a in ARRAYS}
    columns = {a: [64 * v for v in rng.sample(range(64), N_PLACEMENTS)] for a in ARRAYS}
    out = [base] + [{a: columns[a][i] for a in ARRAYS} for i in range(N_PLACEMENTS)]
    for a in ARRAYS:
        assert len({p[a] for p in out[1:]}) == N_PLACEMENTS
    return out


def amx_env(p):
    """The five switches. Every value takes 4 digits (64 is written 0064, the build reads it as a decimal number),
    so that the environment of the engines has the same length in every run of build YB."""
    return " ".join("TRON_PROBE_AMX_%s_OFFSET=%04d" % (a, p[a]) for a in ARRAYS)


def nightly_placements(pl):
    """Setting N and setting N2 of the parts F and G."""
    n = dict(pl[0], **OFFSETS_OF_NIGHTLY)
    n2 = dict(n, **{a: (n[a] + STACK_MOVE) % 4096 for a in ("T", "S", "O")})
    assert n2["S"] == 2304 and n2["T"] == 704 and n2["O"] == 2304 and n2["P"] == n["P"] and n2["Q"] == n["Q"]
    return n, n2


def text(p):
    return " ".join("%s=%d" % (a, p[a]) for a in ARRAYS)


def line(p, cell, arm, env, label):
    return "%d|%s|%s|1|%s||%s" % (p, cell, arm, env, label)


def ref(pass_no, i):
    return line(pass_no, "H", "y", "TRON_ATTN_STATS=1", "reference point %d, nightly build y (AMX on)" % i)


def part_a_block(cell, k, env, pl):
    first = ("SA", "SB") if k in (1, 4, 5) else ("SB", "SA")
    out = []
    for s in first:
        p = dict(pl[0], S=S_A if s == "SA" else S_B)
        out.append(line(PASS_A[cell][s] + k, cell, ARM, env + " " + amx_env(p),
                        "part A, cell %s (users: %d), round %d, setting %s (%s)" % (cell, USERS[cell], k, s, text(p))))
    return out


def scan_block(cell, j, env, pl, order):
    out = [line(PASS_BASE[cell] + j, cell, ARM, env + " " + amx_env(pl[0]),
                "part B, cell %s (users: %d), block %d, placement 0 (%s)" % (cell, USERS[cell], j, text(pl[0])))]
    for i in order[(j - 1) * PER_BLOCK:j * PER_BLOCK]:
        out.append(line(PASS_PLACE[cell] + i, cell, ARM, env + " " + amx_env(pl[i]),
                        "part B, cell %s (users: %d), block %d, placement %d (%s)" % (cell, USERS[cell], j, i, text(pl[i]))))
    return out


def scan_order(cell):
    """The order of the 40 placements in the scan of one cell: a seeded shuffle of its own for each cell."""
    order = list(range(1, N_PLACEMENTS + 1))
    random.Random("%d-%s" % (SEED, cell)).shuffle(order)
    return order


def scan_order2(cell):
    """The order of the 40 placements in the second pass of the scan of one cell: another seeded shuffle."""
    order = list(range(1, N_PLACEMENTS + 1))
    random.Random("%d-%s-2" % (SEED, cell)).shuffle(order)
    return order


def scan_block2(cell, j, env, pl, order):
    """A block of the second pass: five runs of placements, then one run of placement 0."""
    out = []
    for i in order[(j - 1) * PER_BLOCK:j * PER_BLOCK]:
        out.append(line(PASS_PLACE2[cell] + i, cell, ARM, env + " " + amx_env(pl[i]),
                        "second pass of part B, cell %s (users: %d), block %d, placement %d (%s)" % (cell, USERS[cell], j, i, text(pl[i]))))
    out.append(line(PASS_BASE2[cell] + j, cell, ARM, env + " " + amx_env(pl[0]),
                    "second pass of part B, cell %s (users: %d), block %d, placement 0 (%s)" % (cell, USERS[cell], j, text(pl[0]))))
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    pl = placements()
    if mode == "placements":
        print("placement  " + "  ".join("%5s" % a for a in ARRAYS))
        for i, p in enumerate(pl):
            print("%9d  " % i + "  ".join("%5d" % p[a] for a in ARRAYS))
        for cell in ("T", "X"):
            print("scan order of cell %s: %s" % (cell, " ".join(map(str, scan_order(cell)))))
        return
    if mode == "json":
        json.dump({"seed": SEED, "arrays": ARRAYS, "placements": pl, "scan_order": {c: scan_order(c) for c in ("T", "X")},
                   "pass_a": PASS_A, "pass_base": PASS_BASE, "pass_place": PASS_PLACE, "pass_c": PASS_C, "pass_d": PASS_D,
                   "pass_e": PASS_E, "rounds_d": ROUNDS_D, "placement_d": dict(pl[0], **OFFSETS_OF_Y),
                   "pass_n": PASS_N, "placement_n": nightly_placements(pl)[0], "placement_n2": nightly_placements(pl)[1],
                   "stack_move": STACK_MOVE, "pass_pos": PASS_POS,
                   "refs": REFS, "refs_c": REFS_C, "s_a": S_A, "s_b": S_B, "arm": ARM,
                   "refs_3": REFS_3, "pass_base2": PASS_BASE2, "pass_place2": PASS_PLACE2,
                   "scan_order2": {c: scan_order2(c) for c in ("T", "X")},
                   "rounds_a": ROUNDS_A, "rounds_c": ROUNDS_C, "blocks": BLOCKS, "per_block": PER_BLOCK}, sys.stdout, indent=1)
        print()
        return
    env = base_environment()
    head = ["# intel-amd-followup-20261203: run list of the queue %s on delphi-3b35 (Intel CPU). Written by make-aq-spec.py.",
            "# Test build YB (probe build Y plus one offset switch for each of the five work arrays of the AMX code), AMX on.",
            "# Format of queue-extra.sh: <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>"]
    if mode == "smoke":
        out = [head[0] % "aqsmoke"] + head[1:]
        other = {a: (pl[0][a] + 2048 + 64 * n) % 4096 for n, a in enumerate(ARRAYS)}
        # The pass numbers 94981 to 94984 lie outside the ranges of the queues fq and aq. (The trial runs of the first
        # form of the build, arm YA, had the numbers 95991 to 95994.)
        # Build Y does not read the five switches. Its run carries them so that both builds get the same environment text.
        out.append(line(94981, "T", "Y", env + " " + amx_env(pl[0]), "smoke run, probe build Y, setting B0 (for the comparison of the layer time)"))
        out.append(line(94982, "T", ARM, env + " " + amx_env(pl[0]), "smoke run, test build YB, placement 0 (%s)" % text(pl[0])))
        out.append(line(94983, "T", ARM, env + " " + amx_env(other), "smoke run, test build YB, every array at another offset (%s)" % text(other)))
        out.append(line(94984, "X", ARM, env + " " + amx_env(pl[0]), "smoke run, test build YB, cell X, placement 0 (%s)" % text(pl[0])))
        print("\n".join(out))
        return
    if mode == "positions":
        # Position runs: no time value. The hook WRAP starts the server under the register sampler.
        wrap = [a[5:].rstrip("/") for a in sys.argv[2:] if a.startswith("wrap=")]
        assert len(wrap) == 1 and wrap[0].startswith("/"), "positions needs wrap=<staged script folder on the test machine>"
        out = [head[0] % "aq2p", "# The four position runs: the server under the register sampler spsample, AMX on. They give no time value.", head[2]]
        pd = dict(pl[0], **OFFSETS_OF_Y)
        for arm, name, e in (("y", "nightly build y", "TRON_ATTN_STATS=1"), ("Y", "probe build Y", env + " " + amx_env(pd))):
            for cell in ("T", "X"):
                out.append("%d|%s|%s|1|%s|WRAP=%s/%s|position run (register sampler, no time value), %s, AMX on, cell %s (users: %d)" % (
                    PASS_POS[cell][arm], cell, arm, e, wrap[0], WRAP_SCRIPT[cell], name, cell, USERS[cell]))
        print("\n".join(out))
        return
    if mode == "scan2":
        cells = sys.argv[2:]
        assert cells and len(set(cells)) == len(cells) and all(c in USERS for c in cells), "scan2 needs the cells with a second pass: T, X or T X"
        out = [head[0] % "aq3", head[1], "# The second pass of the scan (part B) for the cells: %s. Rule: intel-queue.md, changes of 2026-12-04 21:18 UTC." % " ".join(cells),
               head[2]]
        blocks = [(c, j) for c in cells for j in range(1, BLOCKS + 1)]
        out.append(ref(REFS_3[0], 7))
        for n, (c, j) in enumerate(blocks, 1):
            out += scan_block2(c, j, env, pl, scan_order2(c))
            if n == len(blocks) // 2:
                out.append(ref(REFS_3[1], 8))
        out.append(ref(REFS_3[2], 9))
        print("\n".join(out))
        return
    if mode == "part-c":
        out = [head[0] % "aq2"] + head[1:]
        pick = {}
        for arg in sys.argv[2:]:
            assert not arg.startswith("wrap="), "the position runs have a run list of their own: mode positions"
            cell, slow, fast = arg.split(":")
            pick[cell] = {"CS": int(slow), "CF": int(fast)}
        assert sorted(pick) == ["T", "X"], "part-c needs T:<slow>:<fast> and X:<slow>:<fast>"
        out.append(ref(REFS_C[0], 4))
        for k in range(1, ROUNDS_C + 1):
            for cell in (("T", "X") if k % 2 else ("X", "T")):
                first = ("CS", "CF") if k in (1, 4, 5) else ("CF", "CS")
                for s in first:
                    i = pick[cell][s]
                    out.append(line(PASS_C[cell][s] + k, cell, ARM, env + " " + amx_env(pl[i]),
                                    "part C, cell %s (users: %d), round %d, setting %s = placement %d (%s)" % (
                                        cell, USERS[cell], k, s, i, text(pl[i]))))
            pd = dict(pl[0], **OFFSETS_OF_Y)
            pn, pn2 = nightly_placements(pl)
            for cell in (("X", "T") if k % 2 else ("T", "X")):
                # A chain of neighbours: DY-DB (part D), DB-E0 (part E), E0-N (part F), N-N2 (part G).
                chain = ("DY", "DB", "E0", "N", "N2")
                for s in (chain if k in (1, 4, 5) else chain[::-1]):
                    if s in ("N", "N2"):
                        p = pn if s == "N" else pn2
                        what = ("the places of the nightly build y" if s == "N" else
                                "setting N with the three stack arrays moved by %d bytes" % STACK_MOVE)
                        out.append(line(PASS_N[cell][s] + k, cell, ARM, env + " " + amx_env(p),
                                        "part %s, cell %s (users: %d), round %d, setting %s = test build YB at %s (%s)" % (
                                            "F" if s == "N" else "G", cell, USERS[cell], k, s, what, text(p))))
                    elif s == "E0":
                        out.append(line(PASS_E[cell] + k, cell, ARM, env + " " + amx_env(pl[0]),
                                        "part E, cell %s (users: %d), round %d, setting E0 = test build YB at placement 0 (%s)" % (
                                            cell, USERS[cell], k, text(pl[0]))))
                    elif s == "DY":
                        # Build Y does not read the five switches. Both sides of a pair get the same environment text.
                        out.append(line(PASS_D[cell][s] + k, cell, "Y", env + " " + amx_env(pd),
                                        "part D, cell %s (users: %d), round %d, setting DY = probe build Y" % (cell, USERS[cell], k)))
                    else:
                        out.append(line(PASS_D[cell][s] + k, cell, ARM, env + " " + amx_env(pd),
                                        "part D, cell %s (users: %d), round %d, setting DB = test build YB at the offsets of build Y (%s)" % (
                                            cell, USERS[cell], k, text(pd))))
            if k == ROUNDS_C // 2:
                out.append(ref(REFS_C[1], 5))
        out.append(ref(REFS_C[2], 6))
        print("\n".join(out))
        return
    if mode != "queue":
        raise SystemExit(__doc__)
    out = [head[0] % "aq"] + head[1:]
    order = {c: scan_order(c) for c in ("T", "X")}
    out.append(ref(REFS[0], 1))
    for k in range(1, BLOCKS + 1):
        blocks = [scan_block("T", k, env, pl, order["T"])]
        if k <= ROUNDS_A:
            blocks.append(part_a_block("T", k, env, pl))
        blocks.append(scan_block("X", k, env, pl, order["X"]))
        if k <= ROUNDS_A:
            blocks.append(part_a_block("X", k, env, pl))
        turn = (k - 1) % len(blocks)
        for b in blocks[turn:] + blocks[:turn]:
            out += b
        if k == BLOCKS // 2:
            out.append(ref(REFS[1], 2))
    out.append(ref(REFS[2], 3))
    print("\n".join(out))


if __name__ == "__main__":
    main()
