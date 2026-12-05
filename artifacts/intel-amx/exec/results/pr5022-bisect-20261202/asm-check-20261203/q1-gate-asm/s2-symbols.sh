#!/bin/bash
# q1-gate-asm step 2: symbols of group_heads_ok, shape_ok, eligible in .symtab and .dynsym of the 11 builds.
# One build at a time. The full symbol lists go to the cache folder $SCR (large), the filtered lines to $OUT.
OUT=$1; SCR=$2
source $OUT/builds.sh
for k in $ORDER; do
  f=${BUILD[$k]}
  [ -s $SCR/nm-symtab-$k.txt ] || nm --print-size $f > $SCR/nm-symtab-$k.txt 2> $SCR/nm-symtab-$k.err
  [ -s $SCR/nm-dynsym-$k.txt ] || nm -D --print-size $f > $SCR/nm-dynsym-$k.txt 2> $SCR/nm-dynsym-$k.err
  grep -E "group_heads_ok|shape_ok|8eligibleI|amx_attn_h128g4" $SCR/nm-symtab-$k.txt > $OUT/s2-symtab-$k-filtered.txt
  grep -E "group_heads_ok|shape_ok|8eligibleI|amx_attn_h128g4" $SCR/nm-dynsym-$k.txt > $OUT/s2-dynsym-$k-filtered.txt
  echo "$k symtab_lines=$(wc -l < $SCR/nm-symtab-$k.txt) dynsym_lines=$(wc -l < $SCR/nm-dynsym-$k.txt) sha256=$(sha256sum $f | cut -c1-16)"
done
