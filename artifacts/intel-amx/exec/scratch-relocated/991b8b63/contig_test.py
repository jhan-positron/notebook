import io, sys, traceback
import torch
src = io.open("/home/jhan/workspace/ai-runs/gated-deltanet-page/code/gated_deltanet.py", encoding="utf-8").read().split("\n")
assert src[66].strip() == "gate = gate.transpose(1, 2)", src[66]
assert ".contiguous()" in src[94], src[94]
for drop_norm in (False,):
    lines = list(src)
    lines[66] = ""                       # line 67 removed (the defect)
    lines[94] = lines[94].replace(".contiguous()", "")
    ns = {}
    code = compile("\n".join(lines), "gated_deltanet_nocontig.py", "exec")
    exec(code, ns)
    torch.manual_seed(0)
    m = ns["GatedDeltaNet"](d_in=10, d_out=12, dropout=0.0, num_heads=3).eval()
    x = torch.randn(2, 6, 10)
    try:
        out = m(x)
        print("ran without an error, out", tuple(out.shape))
    except Exception as e:
        tb = traceback.extract_tb(sys.exc_info()[2])
        ln = [f.lineno for f in tb if f.filename == "gated_deltanet_nocontig.py"][-1]
        print("failed at line", ln, "::", type(e).__name__, str(e)[:160])
