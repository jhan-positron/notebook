# pr5022-bisect-20261202: two extra runs with the stack pointer sampler (hook PERFSP of l2-run.sh), before the
# counted passes 601 to 604 of the test of jhan of 2026-12-04. They are never counted. sp-check.py reads the stack
# pointer inside the attention kernel from them. The predicted values stand in the README (section "Gate-off test:
# predicted places"). TRON_ATTN_STATS=1 adds tron's own layer times to the record.
# <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
9601|G|o|2|TRON_ATTN_STATS=1|PERFSP=29:4|cell G, PR 5022 with return false in shape_ok, setting 3968, stack pointer sampler
9602|G|l|2|TRON_ATTN_STATS=1|PERFSP=29:4|cell G, PR 5022 with return false in shape_ok and without the 16-head instantiations, setting 3968, stack pointer sampler
