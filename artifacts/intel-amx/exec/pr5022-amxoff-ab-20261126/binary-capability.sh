#!/usr/bin/env bash
# pr5022-amxoff-ab-20261126: what a machine needs to run one of our runtron builds. Runs ON delphi-3b35, on our CPUs
# only, read-only on the build tree.
#
# Words: runtron = the command-line tool of tron (the inference program). An instruction-set extension is a group of
# CPU instructions that only some CPUs have. A binary that executes an instruction of a missing extension stops with
# "illegal instruction". The script counts the instructions of each extension in the whole binary. A count above 0
# does not prove that the instructions are executed: tron guards AMX and TSX at run time.
#
# Output: $OUT/binary-capability-<tag>.txt with the shared libraries, the OS version of the build machine and the
# counts per extension.
#
# Usage: bash binary-capability.sh [build tag]       (tags a b x y; the tree is /var/tmp/jhan/b35-amxoff-<tag>)
set -u
TAG=${1:-y}
R=/var/tmp/jhan/b35-amxoff-$TAG/gen/runtron
OUT=${OUT:-/home/jhan/workspace/intel-AMX/exec/results/pr5022-amxoff-ab-20261126}
RUN="nice -n10 taskset -c 96-143"
[ -x "$R" ] || { echo "missing $R"; exit 1; }
T=$(mktemp /var/tmp/jhan/mnemonics.XXXXXX)
$RUN objdump -d --no-show-raw-insn "$R" 2>/dev/null | awk -F'\t' 'NF>=2 {split($2,a," "); print a[1]}' | sort | uniq -c > "$T"
cnt() { awk -v re="$1" '$2 ~ re {s+=$1} END{print s+0}' "$T"; }
{
echo "binary-capability $(date -u +%FT%TZ) on $(hostname): build $TAG"
echo "binary: $R, $(stat -c %s "$R") bytes, sha256 $(sha256sum "$R" | cut -d' ' -f1)"
echo "build machine: $(. /etc/os-release; echo "$PRETTY_NAME"), glibc $(ldd --version | head -1 | awk '{print $NF}')"
echo "shared libraries: $(ldd "$R" 2>/dev/null | awk '{print $1}' | tr '\n' ' ')"
echo "instruction counts per extension, whole binary:"
echo "  AVX-512 instructions with zmm registers:        $($RUN objdump -d --no-show-raw-insn "$R" 2>/dev/null | grep -c zmm)"
echo "  AVX512_BF16 (vdpbf16ps, vcvtne2ps2bf16, vcvtneps2bf16): $(cnt '^(vdpbf16ps|vcvtne2ps2bf16|vcvtneps2bf16)$')"
echo "  AVX512_VPOPCNTDQ (vpopcntd, vpopcntq):          $(cnt '^vpopcnt[dq]$')"
echo "  AVX512_BITALG (vpopcntb, vpopcntw, vpshufbitqmb): $(cnt '^(vpopcnt[bw]|vpshufbitqmb)$')"
echo "  AVX512_VP2INTERSECT (vp2intersect*):            $(cnt '^vp2intersect')"
echo "  AVX512_VBMI2 (vpcompressb/w, vpexpandb/w, vpshld*, vpshrd*): $(cnt '^(vpcompress[bw]|vpexpand[bw]|vpshld|vpshrd)')"
echo "  AVX512_VNNI (vpdpbusd*, vpdpwssd*):             $(cnt '^vpdp(busd|wssd)')"
echo "  AVX512_VBMI (vpermb, vpermi2b, vpermt2b, vpmultishiftqb): $(cnt '^(vpermb|vpermi2b|vpermt2b|vpmultishiftqb)$')"
echo "  AVX512_IFMA (vpmadd52*):                        $(cnt '^vpmadd52')"
echo "  GFNI, VAES, VPCLMULQDQ:                         $(cnt '^(vgf2p8|gf2p8|vaes|vpclmul)')"
echo "  BMI2 (pdep, pext, mulx, shlx, sarx, shrx, rorx, bzhi): $(cnt '^(pdep|pext|mulx|shlx|sarx|shrx|rorx|bzhi)$')"
echo "  CLFLUSHOPT:                                     $(cnt '^clflushopt$')"
echo "  TSX (xbegin, xend, xtest, xabort; guarded at run time): $(cnt '^(xbegin|xend|xtest|xabort)$')"
echo "  AMX (tdp*, tile*, ldtilecfg, sttilecfg; guarded at run time): $(cnt '^(tdp|tile|ldtilecfg|sttilecfg)')"
} > "$OUT/binary-capability-$TAG.txt" 2>&1
rm -f "$T"
cat "$OUT/binary-capability-$TAG.txt"
