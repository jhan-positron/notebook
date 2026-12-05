#!/usr/bin/env python3
"""Verifier of q1-gate-asm, step 7: search EVERY section of a build for the byte strings of the gate
function names. Compressed sections (flag SHF_COMPRESSED) are decompressed first. This is a substring
search over all bytes, not a count of exact entries of one table.

For .debug_str it also lists the entries (NUL-separated strings) that contain a name, and control names.

Usage: v7_bytes.py <builds.txt> <out.json>
"""
import collections
import json
import struct
import sys
import zlib

NEEDLES = [b"group_heads_ok", b"shape_ok", b"eligible", b"is_dense_amx_page", b"apply_dense_amx_page",
           b"packed_amx_query", b"detect_and_request", b"query_scalar_ok", b"amx_eligible", b"amx_on"]


def sections(f):
    f.seek(0)
    eh = f.read(64)
    shoff, = struct.unpack_from("<Q", eh, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", eh, 0x3A)
    f.seek(shoff)
    raw = f.read(shentsize * shnum)
    secs = []
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from("<IIQQQQIIQQ", raw, i * shentsize)
        secs.append(dict(name_off=name, type=typ, flags=flags, addr=addr, off=off, size=size))
    f.seek(secs[shstrndx]["off"])
    strs = f.read(secs[shstrndx]["size"])
    for s in secs:
        s["name"] = strs[s["name_off"]:strs.index(b"\0", s["name_off"])].decode()
    return secs


def content(f, s):
    if s["type"] == 8:      # SHT_NOBITS
        return b"", "nobits"
    f.seek(s["off"])
    raw = f.read(s["size"])
    if s["flags"] & 0x800:
        ch_type, _, ch_size, _ = struct.unpack_from("<IIQQ", raw, 0)
        if ch_type != 1:
            return None, "compression type %d not handled" % ch_type
        data = zlib.decompress(raw[24:])
        assert len(data) == ch_size
        return data, "zlib %d -> %d" % (s["size"], ch_size)
    return raw, "plain"


def count(data, needle):
    n = 0
    i = data.find(needle)
    while i >= 0:
        n += 1
        i = data.find(needle, i + 1)
    return n


def main():
    res = {}
    for line in open(sys.argv[1]):
        tag, path = line.split()
        row = {"sections": {}, "not_searched": []}
        with open(path, "rb") as f:
            secs = sections(f)
            covered = 0
            for s in secs:
                data, how = content(f, s)
                if data is None:
                    row["not_searched"].append((s["name"], how))
                    continue
                covered += s["size"] if s["type"] != 8 else 0
                hits = {n.decode(): count(data, n) for n in NEEDLES}
                hits = {k: v for k, v in hits.items() if v}
                if hits:
                    row["sections"][s["name"]] = hits
                if s["name"] == ".debug_str":
                    ents = data.split(b"\0")
                    row["debug_str_bytes"] = len(data)
                    row["debug_str_entries"] = len(ents) - 1
                    row["debug_str_how"] = how
                    sel = {}
                    for key in (b"group_heads_ok", b"shape_ok", b"eligible", b"is_dense_amx_page", b"apply_dense_amx_page",
                                b"packed_amx_query", b"detect_and_request", b"query_scalar_ok"):
                        sel[key.decode()] = sorted(set(e.decode("utf-8", "replace")[:300] for e in ents if key in e))
                    row["debug_str_selected"] = sel
            row["file_bytes_in_sections"] = covered
        res[tag] = row
        gs = sum(v.get("group_heads_ok", 0) for v in row["sections"].values())
        print("== build %s: sections with a hit: %s" % (tag, json.dumps(row["sections"])))
        print("   not searched: %s" % row["not_searched"])
        d = row["debug_str_selected"]
        print("   .debug_str (%s, %d entries): entries with group_heads_ok %d, with shape_ok %d, exact 'eligible' %d, starting 'eligible<' %d" % (
            row["debug_str_how"], row["debug_str_entries"], len(d["group_heads_ok"]), len(d["shape_ok"]),
            sum(1 for e in d["eligible"] if e == "eligible"), sum(1 for e in d["eligible"] if e.startswith("eligible<"))))
        print("   entries that contain 'eligible': %s" % [e[:90] for e in d["eligible"]])
        print("   controls: is_dense_amx_page %d, detect_and_request %d, query_scalar_ok %s" % (
            len(d["is_dense_amx_page"]), len(d["detect_and_request"]), [e[:60] for e in d["query_scalar_ok"]]))
        print("   apply_dense_amx_page entries: %s" % [e[:110] for e in d["apply_dense_amx_page"] if e.startswith("apply_dense_amx_page")])
        print("   packed_amx_query entries: %s" % [e[:110] for e in d["packed_amx_query"] if e.startswith("packed_amx_query")], flush=True)
    json.dump(res, open(sys.argv[2], "w"), indent=1)


main()
