# kprefetch-pr-20261204, queue kq5 on andoria-b1a3: cell G, pilot runs, block passes 9 to 12: exploring builds at the slow and at the fast place
# Design: README.md of exec/kprefetch-pr-20261204. Written by make-explore.py. Format of queue-extra.sh:
# <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
85096|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||exploring run, cell G, block pass 9, exploring build s (8 rows ahead plus the V rows), setting 2176 (fast place)
81093|G|f|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||pilot run, cell G, block pass 9, fix build copy 1, setting 3968 (slow place)
81095|G|b|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||pilot run, cell G, block pass 9, base build copy 1, setting 2176 (fast place)
85091|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||exploring run, cell G, block pass 9, exploring build s (8 rows ahead plus the V rows), setting 3968 (slow place)
81105|G|b|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||pilot run, cell G, block pass 10, base build copy 1, setting 2176 (fast place)
81103|G|f|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||pilot run, cell G, block pass 10, fix build copy 1, setting 3968 (slow place)
85106|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||exploring run, cell G, block pass 10, exploring build s (8 rows ahead plus the V rows), setting 2176 (fast place)
85101|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||exploring run, cell G, block pass 10, exploring build s (8 rows ahead plus the V rows), setting 3968 (slow place)
85111|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||exploring run, cell G, block pass 11, exploring build s (8 rows ahead plus the V rows), setting 3968 (slow place)
81113|G|f|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||pilot run, cell G, block pass 11, fix build copy 1, setting 3968 (slow place)
85116|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||exploring run, cell G, block pass 11, exploring build s (8 rows ahead plus the V rows), setting 2176 (fast place)
81115|G|b|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||pilot run, cell G, block pass 11, base build copy 1, setting 2176 (fast place)
81125|G|b|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||pilot run, cell G, block pass 12, base build copy 1, setting 2176 (fast place)
85126|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=2176||exploring run, cell G, block pass 12, exploring build s (8 rows ahead plus the V rows), setting 2176 (fast place)
85121|G|s|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||exploring run, cell G, block pass 12, exploring build s (8 rows ahead plus the V rows), setting 3968 (slow place)
81123|G|f|1|TRON_ATTN_STATS=1 GLIBC_TUNABLES=glibc.rtld.optional_static_tls=3968||pilot run, cell G, block pass 12, fix build copy 1, setting 3968 (slow place)
