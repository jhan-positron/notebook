#!/usr/bin/env bash
# pr5022-amxoff-ab-20261126: compare the compiled attention function of two builds (default: a = last commit before
# tron PR 5022, b = the merge of PR 5022). Runs ON delphi-3b35, on our CPUs only. Read-only on the build trees.
#
# Words: tron = the inference program. runtron = its command-line tool. AMX, AVX = CPU instruction sets.
# vdpbf16ps = the AVX-512 instruction that multiplies and adds bf16 pairs. The attention code that does not use AMX
# (the AVX path) scores keys with it, so the instructions around it are the hot loops of that path.
#
# What it writes to $OUT (default exec/results/pr5022-amxoff-ab-20261126/objcmp):
#   <model>-<build>.dis   objdump listing of the largest self_attention function of the model
#   <model>-<build>.hot   the instructions around every group of vdpbf16ps, without addresses
#   summary.txt           size, instruction count, stack frame, call count and the diff of the hot instructions
# Models: glm = Muse Glimmer 30B on 4 cards, l8b = llama-3.1-8b on 2 cards (the two nightly series that got slower
# on the AMD machine).
#
# Usage: bash attn-objcmp.sh [build tag 1] [build tag 2]      (tags a b x y; the trees are /var/tmp/jhan/b35-amxoff-<tag>)
set -u
A=${1:-a}; B=${2:-b}
OUT=${OUT:-/home/jhan/workspace/intel-AMX/exec/results/pr5022-amxoff-ab-20261126/objcmp}
RUN="nice -n10 taskset -c 96-143"
mkdir -p "$OUT" || exit 1
cat > "$OUT/norm.py" <<'PY'
import re, sys
# Print the instructions around each group of vdpbf16ps of one objdump listing. Addresses are dropped, jump targets
# and stack offsets are replaced by N, so two builds can be compared line by line.
ins = []
for line in open(sys.argv[1]):
    m = re.match(r'^\s+([0-9a-f]+):\s+(.*)$', line)
    if m:
        ins.append((int(m.group(1), 16), re.sub(r'\s+', ' ', m.group(2).strip())))
base = ins[0][0]
def norm(t):
    t = re.sub(r'^(j[a-z]+|call) [0-9a-f]+ <([^>]*)>', lambda m: m.group(1) + ' <' + re.sub(r'\+0x[0-9a-f]+$', '+N', m.group(2))[:60] + '>', t)
    t = re.sub(r'\[(rsp|rbp)([+-])0x[0-9a-f]+\]', r'[\1\2N]', t)
    t = re.sub(r'# [0-9a-f]+ <.*$', '# <data>', t)
    return re.sub(r'\[rip\+0x[0-9a-f]+\]', '[rip+N]', t)
groups = []
for i, (a, t) in enumerate(ins):
    if t.startswith('vdpbf16ps'):
        if groups and i - groups[-1][-1] <= 40:
            groups[-1].append(i)
        else:
            groups.append([i])
for g in groups:
    lo, hi = max(0, g[0] - 30), min(len(ins), g[-1] + 30)
    print('@@ group of %d vdpbf16ps, %d instructions, function offset 0x%x, address mod 64 = %d' % (len(g), hi - lo, ins[lo][0] - base, ins[lo][0] % 64))
    for a, t in ins[lo:hi]:
        print(norm(t))
PY
{
echo "attn-objcmp $(date -u +%FT%TZ) on $(hostname): build $A against build $B"
for m in glm l8b; do
  key=$([ $m = glm ] && echo 'Muse_Glimmer.*tp4_min512_tensor' || echo 'llm_configuration.*4096ul, 14336ul.*tp2_min1k_tensor')
  for t in $A $B; do
    R=/var/tmp/jhan/b35-amxoff-$t/gen/runtron
    [ -x "$R" ] || { echo "missing $R"; exit 1; }
    line=$($RUN nm -S --size-sort -C "$R" | grep -E "self_attention<.*($key)" | tail -1)
    addr=$(echo "$line" | awk '{print $1}'); size=$(echo "$line" | awk '{print $2}')
    start=$((16#$addr)); stop=$((start + 16#$size))
    $RUN objdump -d --no-show-raw-insn -M intel --start-address=$start --stop-address=$stop "$R" > "$OUT/$m-$t.dis" 2>/dev/null
    python3 -B "$OUT/norm.py" "$OUT/$m-$t.dis" > "$OUT/$m-$t.hot"
    echo "== $m build $t: runtron sha256 $(sha256sum "$R" | cut -c1-16), function size $((16#$size)) bytes," \
         "$(grep -c -E '^\s+[0-9a-f]+:' "$OUT/$m-$t.dis") instructions, start address mod 64 = $((start % 64))"
    echo "   stack frame: $(grep -E 'sub\s+rsp|and\s+rsp' "$OUT/$m-$t.dis" | sed -E 's/^\s+[0-9a-f]+:\s+//' | tr -s ' ' | tr '\n' ';')"
    echo "   counts: vdpbf16ps $(grep -c -w vdpbf16ps "$OUT/$m-$t.dis"), call $(grep -c -E '\scall\s' "$OUT/$m-$t.dis")," \
         "instructions with zmm $(grep -c zmm "$OUT/$m-$t.dis")"
    grep '^@@' "$OUT/$m-$t.hot" | sed 's/^/   /'
  done
  echo "-- $m: hot instructions of build $A against build $B (lines that differ: $(diff <(grep -v '^@@' "$OUT/$m-$A.hot") <(grep -v '^@@' "$OUT/$m-$B.hot") | grep -c '^[<>]') of $(grep -vc '^@@' "$OUT/$m-$A.hot"))"
  diff <(grep -v '^@@' "$OUT/$m-$A.hot") <(grep -v '^@@' "$OUT/$m-$B.hot")
done
} > "$OUT/summary-$A-$B.txt" 2>&1
echo "wrote $OUT/summary-$A-$B.txt ($(wc -l < "$OUT/summary-$A-$B.txt") lines)"
