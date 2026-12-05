#!/usr/bin/env python3
"""kvmini4_objcheck.py - compare the compiled softmax step of kvmini4 with that of kvhello.h4 (level 4).

It reads a listing made with: objdump -d --no-show-raw-insn -M intel <binary>

  kvmini4_objcheck.py mem LISTING FIRST LAST SLOTREG SLOTBASE
      Print the instructions of the address range FIRST..LAST (hex) that access memory, in address order.
      The slot block is written as [slot+0x..]: SLOTREG is the register that the code uses for it, SLOTBASE
      (hex) is the offset of the slot block from that register. Accesses through rsp or rbp are marked STACK,
      constants of the program are marked const.
  kvmini4_objcheck.py ins LISTING FIRST LAST
      Print all instructions of the range with register names replaced by their class (Z, Y, X: vector
      registers; G: general registers; SP: rsp and rbp), so that diff can compare two programs.

Ranges used on 2026-12-04 (kvmini4 sha256 44319ca7aa79cd14, kvhello.h4 sha256 2fcfa3ff7ebd835f):
  code of one query row, main path:    kvmini4 batch 1fcc..265e (slot: r13, 5c0)   kvhello.h4 visit_l4 4900..4f75 (r13, 0)
  the same, parts placed out of line:  kvmini4 batch 2724..28d4                   kvhello.h4 visit_l4 505f..5206
  loop over the pairs of V rows:       kvmini4 batch 2400..2491                   kvhello.h4 visit_l4 4d20..4db1
  inner body of the row loop:          kvmini4 batch 1ef8..1f8e                   kvhello.h4 visit_l4 4730..47d4
Results of that day:
  - loop over the pairs of V rows: 25 instructions in both, equal one by one ("ins"); no access through rsp
    or rbp; the 8 sums stay in zmm registers.
  - one query row, main path ("mem"): 82 instructions with a memory operand and the call of the lookup in
    kvmini4, 85 and the call in kvhello.h4 (of 293 and 295 instructions). All accesses to S, W, Q, the slots,
    the records, the results and the V rows are equal in order and width. The difference is in the stack
    frame: kvmini4 has 1 load of 8 bytes there, kvhello.h4 has 3 loads and 1 store of 8 bytes.
  - parts out of line: equal (both save and load one general register around the call of expf).
  - lookup() of kvmini4 and slot_page() of kvhello.h4: equal instruction by instruction.
  - row loop: the same 8 loads in the same order, 4 VDPBF16PS, 1 store of 4 bytes; no stack access.
  - the only vector instructions of batch() with a stack operand are the 8-byte load and store of the check
    sum (once per visit). No ymm or zmm register is stored to the stack or loaded from it.
"""
import re
import sys


def lines(path, first, last):
    for line in open(path):
        m = re.match(r'\s+([0-9a-f]+):\t(\S+)\s*(.*)', line)
        if m and first <= int(m.group(1), 16) <= last:
            yield int(m.group(1), 16), m.group(2), m.group(3).split('#')[0].strip()


def mem(path, first, last, slotreg, slotbase):
    n = 0
    for addr, op, args in lines(path, first, last):
        n += 1
        if op in ('call', 'ret'):
            print('%5x  %-14s %s' % (addr, op, args))
            continue
        if '[' not in args or op in ('lea', 'nop', 'data16'):
            continue

        def norm(m):
            off = int(m.group(3), 16)
            return '[slot+0x%x]' % (slotbase + (off if m.group(2) == '+' else -off))

        args = re.sub(r'\[(%s)([+-])0x([0-9a-f]+)\]' % slotreg, norm, args)
        kind = 'STACK ' if re.search(r'\[(rbp|rsp)', args) else ('const ' if 'rip' in args else '      ')
        print('%5x  %s%-14s %s' % (addr, kind, op, args))
    print('instructions in the range:', n)


def ins(path, first, last):
    for _, op, args in lines(path, first, last):
        if op in ('nop', 'data16', 'xchg'):
            continue
        args = re.sub(r'\b[0-9a-f]+ <[^>]+>', 'TARGET', args)
        args = re.sub(r'\[rip\+0x[0-9a-f]+\]', '[CONST]', args)
        args = re.sub(r'\b(rbp|rsp)\b', 'SP', args)
        args = re.sub(r'\bzmm\d+\b', 'Z', args)
        args = re.sub(r'\bymm\d+\b', 'Y', args)
        args = re.sub(r'\bxmm\d+\b', 'X', args)
        args = re.sub(r'\b(r(ax|bx|cx|dx|si|di)|r\d+)\b', 'G', args)
        args = re.sub(r'\b(e(ax|bx|cx|dx|si|di)|r\d+d)\b', 'G32', args)
        args = re.sub(r'\b(r\d+b|[abcd]l|sil|dil)\b', 'G8', args)
        print({'vmovdqa64': 'vmovdqa', 'vmovdqa32': 'vmovdqa'}.get(op, op), args)


if __name__ == '__main__':
    if len(sys.argv) == 7 and sys.argv[1] == 'mem':
        mem(sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16), sys.argv[5], int(sys.argv[6], 16))
    elif len(sys.argv) == 5 and sys.argv[1] == 'ins':
        ins(sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16))
    else:
        sys.exit(__doc__)
