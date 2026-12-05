#!/usr/bin/env python3
"""Facts of the attention functions (Muse Glimmer and llama-3.1-8b, three executor copies each) in the builds
named on the command line. Own tool of the verify step."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vdis
res = {}
for tag in sys.argv[1:]:
    for model in ("G", "L"):
        for ex in ("tp4", "tp2", "third"):
            sym = vdis.attention(tag, model, ex)
            ins = vdis.disasm(tag, sym["value"], sym["size"])
            f = vdis.facts(tag, sym, ins)
            res[f"{tag}.{model}.{ex}"] = {k: (dict(v) if hasattr(v, "items") else v) for k, v in f.items()}
            lp = f["loop"]
            print(f"build {tag} model {'Muse Glimmer' if model=='G' else 'llama-3.1-8b'} copy {ex}: address 0x{f['address']:x} (mod 64: {f['mod64']}, mod 4096: {f['mod4096']}), "
                  f"{f['bytes']} bytes, {f['instructions']} instructions, frame sub rsp {f['frame']} bytes (and rsp: {f['frame_align']}), "
                  f"direct calls {f['direct_calls']} ({f['direct_call_targets']} targets), indirect calls or jumps {len(f['indirect'])}, jumps out {len(f['jumps_out'])}, "
                  f"calls into tron::amx_attn_h128g4 {f['ns_calls_n']} {dict(f['ns_calls'])}, jumps into it {f['ns_jumps_n']}, AMX instructions {f['amx_insn']}, "
                  f"operands [rsp+0x240] {f['rsp_0x240']}, [rsp+0x1480] {f['rsp_0x1480']}, dot products with memory operand {f['dot_products_mem']}, "
                  + (f"loop per key token +0x{lp['head_off']:x}..+0x{lp['end_off']:x}: {lp['instructions']} instructions, head address mod 64: {lp['head_mod64']}" if lp else "loop: not found"))
            if f["sub_rsp_all"]:
                print(f"      stack pointer changes: {f['sub_rsp_all'][:6]}")
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "04-attention-facts-" + "".join(sys.argv[1:]) + ".json"), "w"), indent=1, default=str)
