#!/usr/bin/env python3
"""amd-regress-20261127: on which NUMA node are the page-cache pages of a file?

Words: page cache = the kernel's memory copy of file content. A program that runs from a file reads its code and its
constant data from these pages. NUMA node = the memory of one CPU socket.

Usage: filepages.py [--sections] [--evict | --load] FILE...
Per file: the pages that are in the page cache, and how many of them sit on each NUMA node. With --sections also the
same count for the ELF sections .text (code) and .rodata (constant data).

Without --evict and --load the tool changes nothing. It maps the file, touches only pages that are already in the
page cache (mincore), and asks the kernel for the node of each page (the move_pages system call without target
nodes). A page that is not in the page cache is counted as "absent" and is not read.
--evict first asks the kernel to drop the cached pages of the file (posix_fadvise with POSIX_FADV_DONTNEED). The
kernel drops only pages that no process has mapped. --load first reads the whole file, so every page is in the
page cache afterwards (new pages come from the NUMA node of the CPU that runs this tool).
"""
import collections
import ctypes
import os
import struct
import sys

PAGE = 4096
libc = ctypes.CDLL(None, use_errno=True)
libc.mmap.restype = ctypes.c_void_p
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
SYS_move_pages = 279  # x86_64


def page_nodes(path):
    """Returns a list with one entry per page of the file: the node number, or None when the page is absent."""
    fd = os.open(path, os.O_RDONLY)
    size = os.fstat(fd).st_size
    n = (size + PAGE - 1) // PAGE
    addr = libc.mmap(None, size, 1, 1, fd, 0)  # PROT_READ, MAP_SHARED
    os.close(fd)
    if addr in (None, ctypes.c_void_p(-1).value):
        raise OSError(ctypes.get_errno(), "mmap failed for " + path)
    vec = (ctypes.c_ubyte * n)()
    if libc.mincore(addr, size, vec) != 0:
        raise OSError(ctypes.get_errno(), "mincore failed for " + path)
    for i in range(n):
        if vec[i] & 1:
            ctypes.c_ubyte.from_address(addr + i * PAGE).value  # a read fault maps the page that is already cached
    pages = (ctypes.c_void_p * n)(*[addr + i * PAGE for i in range(n)])
    status = (ctypes.c_int * n)()
    rc = libc.syscall(SYS_move_pages, 0, ctypes.c_ulong(n), pages, None, status, 0)
    if rc != 0:
        raise OSError(ctypes.get_errno(), "move_pages failed for " + path)
    out = [status[i] if (vec[i] & 1 and status[i] >= 0) else None for i in range(n)]
    libc.munmap(addr, size)
    return out


def sections(path):
    """ELF64 section table: name -> (file offset, size)."""
    with open(path, "rb") as f:
        head = f.read(64)
        if head[:4] != b"\x7fELF" or head[4] != 2:
            return {}
        shoff, = struct.unpack_from("<Q", head, 0x28)
        shentsize, shnum, shstrndx = struct.unpack_from("<HHH", head, 0x3A)
        f.seek(shoff)
        table = f.read(shentsize * shnum)
        rows = []
        for k in range(shnum):
            name, typ, _flags, _addr, off, size = struct.unpack_from("<IIQQQQ", table, k * shentsize)
            rows.append((name, typ, off, size))
        f.seek(rows[shstrndx][2])
        names = f.read(rows[shstrndx][3])
    out = {}
    for name, typ, off, size in rows:
        text = names[name:names.index(b"\0", name)].decode()
        if typ != 8:  # SHT_NOBITS has no file content
            out[text] = (off, size)
    return out


def count(nodes):
    c = collections.Counter("absent" if v is None else "node%d" % v for v in nodes)
    total = len(nodes)
    return " ".join("%s=%d (%.1f %%)" % (k, c[k], 100.0 * c[k] / total) for k in sorted(c)) if total else "no pages"


def main():
    args = sys.argv[1:]
    want_sections = "--sections" in args
    for path in [a for a in args if not a.startswith("--")]:
        try:
            if "--evict" in args:
                fd = os.open(path, os.O_RDONLY)
                os.fsync(fd)  # a page that is not written to the disk yet cannot be dropped
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                os.close(fd)
            if "--load" in args:
                with open(path, "rb") as f:
                    while f.read(1 << 22):
                        pass
            nodes = page_nodes(path)
        except OSError as err:
            print("%s: NOT READ (%s)" % (path, err))
            continue
        print("%s: %d pages of 4 KiB: %s" % (path, len(nodes), count(nodes)))
        if want_sections:
            for name in (".text", ".rodata"):
                sec = sections(path).get(name)
                if sec:
                    first, last = sec[0] // PAGE, (sec[0] + sec[1] - 1) // PAGE
                    print("   %-8s %d pages: %s" % (name, last - first + 1, count(nodes[first:last + 1])))
            runs, start = [], 0
            for i in range(1, len(nodes) + 1):
                if i == len(nodes) or nodes[i] != nodes[start]:
                    runs.append((start, i - start, nodes[start]))
                    start = i
            print("   runs of pages on one node: %d; the 8 longest: %s" % (len(runs), ", ".join(
                "%s x %d at page %d" % ("absent" if n is None else "node%d" % n, length, s)
                for s, length, n in sorted(runs, key=lambda r: -r[1])[:8])))


if __name__ == "__main__":
    main()
