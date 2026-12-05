"""Checks behind ~/tmp/GatedDeltaNet.html.

Runs the two code listings of the article exactly as printed (code/*.py),
records the tensor shape that each line of forward() produces, and checks
every claim that the page makes about the code.

Usage:  <venv>/bin/python check.py
Output: out/results.json (read by gen_page.py), out/check_output.txt
"""
import ast
import json
import math
import os
import sys

import torch
import torch.nn.functional as F
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

R = {"checks": [], "torch": torch.__version__, "python": sys.version.split()[0]}
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s)


def check(cid, text, ok, detail=""):
    R["checks"].append({"id": cid, "text": text, "ok": bool(ok), "detail": detail})
    log(("PASS " if ok else "FAIL ") + cid + ": " + text + ((" | " + detail) if detail else ""))
    return ok


def load(path, patch=None):
    """Compile a listing. patch = {lineno: replacement text} keeps the line count."""
    lines = open(path).read().split("\n")
    if patch:
        for ln, txt in patch.items():
            lines[ln - 1] = txt
    src = "\n".join(lines)
    ns = {}
    exec(compile(src, path, "exec"), ns)
    return ns, src


def stmt_start_map(src):
    """Map every line of a multi-line simple statement to its first line."""
    m = {}
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.stmt) and not isinstance(
            node, (ast.FunctionDef, ast.ClassDef, ast.For, ast.If, ast.While, ast.With)
        ):
            for ln in range(node.lineno, node.end_lineno + 1):
                m[ln] = node.lineno
    return m


def trace_forward(module, x, src):
    """Run module.forward(x). Return (records, out, error).

    records = list of (statement line, {name: description}) in execution order.
    A description is a shape tuple for a tensor, ("list", n) or ("int", v).
    """
    smap = stmt_start_map(src)
    code = type(module).forward.__code__
    st = {"prev_line": None, "prev": {}}
    records = []

    def snap(frame):
        s = {}
        for k, v in frame.f_locals.items():
            if k in ("self",):
                continue
            if torch.is_tensor(v):
                s[k] = ("tensor", tuple(v.shape), id(v))
            elif isinstance(v, list):
                s[k] = ("list", len(v))
            elif isinstance(v, bool):
                pass
            elif isinstance(v, int):
                s[k] = ("int", v)
        return s

    def flush(frame):
        cur = snap(frame)
        if st["prev_line"] is not None:
            changed = {}
            for k, v in cur.items():
                if st["prev"].get(k) != v:
                    changed[k] = list(v[1]) if v[0] == "tensor" else [v[0], v[1]]
            ln = smap.get(st["prev_line"], st["prev_line"])
            if records and records[-1][0] == ln and not changed:
                pass
            else:
                records.append((ln, changed))
        st["prev"] = cur

    def local(frame, event, arg):
        if event in ("line", "return", "exception"):
            flush(frame)
            st["prev_line"] = frame.f_lineno
        return local

    def tracer(frame, event, arg):
        if frame.f_code is code and event == "call":
            st["prev"] = snap(frame)
            st["prev_line"] = None
            return local
        return None

    out, err = None, None
    sys.settrace(tracer)
    try:
        out = module.forward(x)
    except Exception as e:  # noqa: BLE001
        err = type(e).__name__ + ": " + str(e)
        err_line = e.__traceback__
        while err_line.tb_next is not None:
            err_line = err_line.tb_next
        # deepest frame inside forward()
        tb = e.__traceback__
        fl = None
        while tb is not None:
            if tb.tb_frame.f_code is code:
                fl = tb.tb_lineno
            tb = tb.tb_next
        err = {"message": err, "line": fl}
    finally:
        sys.settrace(None)
    # merge consecutive duplicates of multi-line statements
    merged = []
    for ln, ch in records:
        if merged and merged[-1][0] == ln:
            merged[-1][1].update(ch)
        else:
            merged.append([ln, dict(ch)])
    return merged, out, err


def shapes_by_line(records, first_only=True):
    """{line: {name: desc}}. For loop bodies keep the first pass; verify the others agree."""
    d, same = {}, True
    for ln, ch in records:
        if ln in d:
            for k, v in ch.items():
                if k in d[ln] and d[ln][k] != v and not (isinstance(v, list) and v and v[0] in ("list", "int")):
                    same = False
            continue
        d[ln] = ch
    return d, same


torch.manual_seed(0)
B, N, D_IN, D_OUT, H = 2, 6, 10, 12, 3
HD = D_OUT // H
R["sizes"] = {"b": B, "num_tokens": N, "d_in": D_IN, "d_out": D_OUT, "num_heads": H, "head_dim": HD,
              "context_length": 8}

# ---------------------------------------------------------------- Linear
log("== Linear")
lin = nn.Linear(3, 2, bias=True)
with torch.no_grad():
    lin.weight.copy_(torch.tensor([[1.0, 0.0, 2.0], [0.0, 1.0, -1.0]]))
    lin.bias.copy_(torch.tensor([0.5, -0.5]))
xv = torch.tensor([1.0, 2.0, 3.0])
yv = lin(xv)
R["linear_example"] = {"W": lin.weight.tolist(), "b": lin.bias.tolist(), "x": xv.tolist(), "y": yv.tolist()}
check("L1", "nn.Linear(3, 2) stores a weight of shape (2, 3) = (d_out, d_in) and a bias of shape (2,)",
      tuple(lin.weight.shape) == (2, 3) and tuple(lin.bias.shape) == (2,),
      f"weight {tuple(lin.weight.shape)}, bias {tuple(lin.bias.shape)}")
manual = [sum(lin.weight[j, i].item() * xv[i].item() for i in range(3)) + lin.bias[j].item() for j in range(2)]
check("L2", "Linear(x)[j] = sum over i of W[j][i]*x[i] + b[j]. The example gives [7.5, -1.5]",
      torch.allclose(yv, torch.tensor(manual)) and yv.tolist() == [7.5, -1.5], f"y = {yv.tolist()}")
xb = torch.randn(B, N, 3)
yb = lin(xb)
ok = tuple(yb.shape) == (B, N, 2) and all(
    torch.allclose(yb[i, t], lin(xb[i, t])) for i in range(B) for t in range(N))
check("L3", "On a tensor of shape (b, num_tokens, d_in) Linear changes only the last dimension and treats "
            "every token vector separately with the same weights", ok, f"{tuple(xb.shape)} -> {tuple(yb.shape)}")
check("L4", "Linear(x) equals x @ W.T + b", torch.allclose(yb, xb @ lin.weight.T + lin.bias, atol=1e-6))
lin_nb = nn.Linear(D_IN, D_OUT, bias=False)
check("L5", "With bias=False the layer has no bias", lin_nb.bias is None,
      f"Linear({D_IN}, {D_OUT}, bias=False): weight {tuple(lin_nb.weight.shape)} = {lin_nb.weight.numel()} numbers")
R["linear_param_count"] = lin_nb.weight.numel()
bound = 1 / math.sqrt(D_IN)
check("L6", "A new Linear(10, 12) starts with random weights between -1/sqrt(10) and +1/sqrt(10) (about -0.316 to 0.316)",
      float(lin_nb.weight.abs().max()) <= bound + 1e-6 and float(lin_nb.weight.std()) > 0.05,
      f"largest size {float(lin_nb.weight.abs().max()):.3f}, bound {bound:.3f}")
R["doc_linear_first_line"] = [l.strip() for l in nn.Linear.__doc__.strip().split("\n") if l.strip()][0]
check("L7", "The same Linear layer accepts 6 tokens and 6,000 tokens (the token count is not in its parameters)",
      tuple(lin_nb(torch.randn(1, 6, D_IN)).shape) == (1, 6, D_OUT)
      and tuple(lin_nb(torch.randn(1, 6000, D_IN)).shape) == (1, 6000, D_OUT),
      f"(1, 6, {D_IN}) -> (1, 6, {D_OUT}) and (1, 6000, {D_IN}) -> (1, 6000, {D_OUT})")
doc_lin = " ".join(nn.Linear.__doc__.split())
check("L8", "The documentation text of nn.Linear says 'affine linear transformation' and gives the rule y = xA^T + b",
      "affine linear transformation" in doc_lin and "y = xA^T + b" in doc_lin, "both phrases are in the text")

# ---------------------------------------------------------------- activation functions
log("== sigmoid, SiLU, softplus")
zs = [-6.0, -4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 4.0, 6.0]
zt = torch.tensor(zs)
R["act_table"] = {
    "z": zs,
    "sigmoid": torch.sigmoid(zt).tolist(),
    "silu": F.silu(zt).tolist(),
    "softplus": F.softplus(zt).tolist(),
}
check("A1", "torch.sigmoid(z) = 1 / (1 + exp(-z))",
      torch.allclose(torch.sigmoid(zt), 1 / (1 + torch.exp(-zt))))
check("A2", "F.silu(z) = z * sigmoid(z)", torch.allclose(F.silu(zt), zt * torch.sigmoid(zt)))
check("A3", "F.softplus(z) = ln(1 + exp(z))", torch.allclose(F.softplus(zt), torch.log(1 + torch.exp(zt))))
zz = torch.linspace(-12, 12, 4801)
smin = F.silu(zz).min().item()
zmin = zz[F.silu(zz).argmin()].item()
R["silu_min"] = {"z": zmin, "value": smin}
check("A4", "The lowest value of SiLU is about -0.278, near z = -1.28", abs(smin + 0.2785) < 1e-3 and abs(zmin + 1.28) < 0.01,
      f"min {smin:.4f} at z = {zmin:.3f}")
check("A5", "sigmoid stays strictly between 0 and 1 on [-12, 12], and softplus stays above 0",
      bool((torch.sigmoid(zz) > 0).all() and (torch.sigmoid(zz) < 1).all() and (F.softplus(zz) > 0).all()))
u = torch.linspace(-8, 8, 161)
check("A6", "exp(-softplus(u)) = sigmoid(-u) = 1 - sigmoid(u)",
      torch.allclose(torch.exp(-F.softplus(u)), torch.sigmoid(-u), atol=1e-6)
      and torch.allclose(torch.sigmoid(-u), 1 - torch.sigmoid(u), atol=1e-6))
zz64 = torch.linspace(-12, 12, 4801, dtype=torch.float64)
check("A7", "sigmoid and softplus grow with z: on [-12, 12] a larger z always gives a larger result",
      bool((torch.sigmoid(zz64)[1:] > torch.sigmoid(zz64)[:-1]).all() and (F.softplus(zz64)[1:] > F.softplus(zz64)[:-1]).all()),
      "4801 values of z, 64-bit numbers")
ctx_ex = torch.tensor([0.80, -1.20, 0.50, 2.00])
gate_ex = torch.tensor([4.0, 0.0, -4.0, 1.0])
R["gate_example"] = {"context": ctx_ex.tolist(), "gate": gate_ex.tolist(),
                     "sigmoid": torch.sigmoid(gate_ex).tolist(),
                     "product": (ctx_ex * torch.sigmoid(gate_ex)).tolist()}

# ---------------------------------------------------------------- gated attention
log("== Gated attention (listing of section 2.5)")
ns_a, src_a = load(os.path.join(HERE, "code", "gated_attention.py"))
torch.manual_seed(1)
ga = ns_a["GatedMultiHeadAttention"](D_IN, D_OUT, context_length=8, dropout=0.0, num_heads=H)
ga.eval()
x = torch.randn(B, N, D_IN)
rec, out, err = trace_forward(ga, x, src_a)
check("G1", "The gated attention listing runs as printed", err is None and out is not None, str(err))
sa, same = shapes_by_line(rec)
R["ga_shapes"] = {str(k): v for k, v in sa.items()}
check("G2", f"x has shape (b, num_tokens, d_in) = ({B}, {N}, {D_IN}), and out has shape (b, num_tokens, d_out) = ({B}, {N}, {D_OUT})",
      tuple(x.shape) == (B, N, D_IN) and tuple(out.shape) == (B, N, D_OUT), f"out {tuple(out.shape)}")
check("G3", "gate (line 37) has shape (b, num_tokens, d_out)", sa[37]["gate"] == [B, N, D_OUT], str(sa[37]))
check("G4", "queries, keys, values after view (lines 42-44) are (b, num_tokens, num_heads, head_dim), "
            "after transpose (lines 46-48) (b, num_heads, num_tokens, head_dim)",
      sa[42]["keys"] == [B, N, H, HD] and sa[46]["keys"] == [B, H, N, HD] and sa[47]["queries"] == [B, H, N, HD],
      f"{sa[42]} {sa[46]}")
check("G5", "attn_scores (line 50) and attn_weights (line 57) are (b, num_heads, num_tokens, num_tokens)",
      sa[50]["attn_scores"] == [B, H, N, N] and sa[57]["attn_weights"] == [B, H, N, N], f"{sa[50]} {sa[57]}")
check("G6", "context after line 63 is (b, num_tokens, d_out), the same shape as gate, so line 67 multiplies entry by entry",
      sa[63]["context"] == [B, N, D_OUT] and sa[67]["context"] == [B, N, D_OUT], f"{sa[63]} {sa[67]}")
with torch.no_grad():
    g0 = ga.W_gate(x)
    x2 = x.clone()
    x2[:, 3] += 1.0
    g1 = ga.W_gate(x2)
    o0, o1 = ga(x), ga(x2)
    gate_changed = [bool((g0[:, t] != g1[:, t]).any()) for t in range(N)]
    out_changed = [not torch.allclose(o0[:, t], o1[:, t], atol=1e-6) for t in range(N)]
R["ga_gate_changed"] = gate_changed
R["ga_out_changed"] = out_changed
check("G7", "Changing the input of token 3 changes the gate of token 3 only (the gate of a token depends on that token alone)",
      gate_changed == [False, False, False, True, False, False], str(gate_changed))
check("G8", "Changing the input of token 3 changes the layer output of tokens 3, 4 and 5 only (a token reads itself and earlier tokens, never later tokens)",
      out_changed == [False, False, False, True, True, True], str(out_changed))
with torch.no_grad():
    sg = torch.sigmoid(g0)
check("G9", "sigmoid(gate) lies strictly between 0 and 1", bool((sg > 0).all() and (sg < 1).all()),
      f"min {sg.min().item():.3f}, max {sg.max().item():.3f}")
with torch.no_grad():
    q_ = ga.W_query(x).view(B, N, H, HD).transpose(1, 2)
    k_ = ga.W_key(x).view(B, N, H, HD).transpose(1, 2)
    sc = q_ @ k_.transpose(2, 3)
    sc.masked_fill_(ga.mask.bool()[:N, :N], torch.finfo(sc.dtype).min)
    w_ = torch.softmax(sc / (HD ** 0.5), dim=-1)
    later = torch.triu(torch.ones(N, N), diagonal=1).bool()
check("G11", "Each row of attn_weights adds up to 1, and the weights for later tokens are 0",
      torch.allclose(w_.sum(-1), torch.ones(B, H, N), atol=1e-5) and bool((w_[:, :, later] == 0).all()),
      f"row sums {w_.sum(-1).min().item():.4f}..{w_.sum(-1).max().item():.4f}")
check("G12", "The mask (line 28) has 1 above the diagonal and 0 elsewhere",
      torch.equal(ga.mask[:4, :4], torch.tensor([[0., 1, 1, 1], [0, 0, 1, 1], [0, 0, 0, 1], [0, 0, 0, 0]])))
R["ga_params"] = {n: list(p.shape) for n, p in ga.named_parameters()}
R["ga_mask"] = ga.mask[:4, :4].tolist()
x12 = torch.randn(B, 12, D_IN)
ga12 = ns_a["GatedMultiHeadAttention"](D_IN, D_OUT, context_length=16, dropout=0.0, num_heads=H).eval()
rec12, _, _ = trace_forward(ga12, x12, src_a)
sa12, _ = shapes_by_line(rec12)
R["ga_attn_shape_n6"] = sa[57]["attn_weights"]
R["ga_attn_shape_n12"] = sa12[57]["attn_weights"]
check("G10", "The attention weight table grows with the token count: 6 tokens -> 6 x 6, 12 tokens -> 12 x 12 for each head",
      sa[57]["attn_weights"] == [B, H, 6, 6] and sa12[57]["attn_weights"] == [B, H, 12, 12])

# ---------------------------------------------------------------- Gated DeltaNet as printed
log("== Gated DeltaNet (listing of section 2.6, as printed)")
p_d = os.path.join(HERE, "code", "gated_deltanet.py")
ns_d, src_d = load(p_d)
torch.manual_seed(2)
gd = ns_d["GatedDeltaNet"](D_IN, D_OUT, dropout=0.0, num_heads=H).eval()
rec, out, err = trace_forward(gd, x, src_d)
sd_printed, _ = shapes_by_line(rec)
R["gd_printed_shapes"] = {str(k): v for k, v in sd_printed.items()}
R["gd_printed_error"] = err
check("D1", f"As printed, forward() fails at line 101 with {N} tokens and {H} heads",
      err is not None and err["line"] == 101, str(err))
check("D2", "At line 101 context is (b, num_tokens, num_heads, head_dim) and gate is (b, num_heads, num_tokens, head_dim)",
      sd_printed[100]["context"] == [B, N, H, HD] and sd_printed[67]["gate"] == [B, H, N, HD],
      f"context {sd_printed[100]['context']}, gate {sd_printed[67]['gate']}")

# ---------------------------------------------------------------- Gated DeltaNet without line 67
log("== Gated DeltaNet with line 67 removed (as in the author's repository)")
ns_f, src_f = load(p_d, patch={67: "        # (line 67 removed)"})
torch.manual_seed(2)
gf = ns_f["GatedDeltaNet"](D_IN, D_OUT, dropout=0.0, num_heads=H).eval()
gf.load_state_dict(gd.state_dict())
rec, out, err = trace_forward(gf, x, src_f)
sd, same = shapes_by_line(rec)
R["gd_shapes"] = {str(k): v for k, v in sd.items()}
check("D3", f"With line 67 removed forward() runs, and out has shape (b, num_tokens, d_out) = ({B}, {N}, {D_OUT})",
      err is None and tuple(out.shape) == (B, N, D_OUT), str(err))
check("D4", "Every pass of the loop produces the same shapes", same)
n_iter = sum(1 for ln, _ in rec if ln == 87)
check("D5", "The loop body runs one time for each token", n_iter == N, f"{n_iter} passes for {N} tokens")
exp = {
    45: ("queries", [B, N, D_OUT]), 46: ("keys", [B, N, D_OUT]), 47: ("values", [B, N, D_OUT]),
    50: ("beta", [B, N, D_OUT]), 51: ("alpha", [B, N, H]), 54: ("gate", [B, N, D_OUT]),
    57: ("keys", [B, N, H, HD]), 60: ("beta", [B, N, H, HD]), 61: ("gate", [B, N, H, HD]),
    63: ("keys", [B, H, N, HD]), 66: ("beta", [B, H, N, HD]),
    71: ("queries", [B, H, N, HD]), 72: ("keys", [B, H, N, HD]),
    75: ("S", [B, H, HD, HD]),
    81: ("k_t", [B, H, HD]), 82: ("q_t", [B, H, HD]), 83: ("v_t", [B, H, HD]), 84: ("b_t", [B, H, HD]),
    85: ("a_t", [B, H, 1, 1]), 87: ("S", [B, H, HD, HD]), 88: ("kv_mem", [B, H, HD]),
    89: ("delta", [B, H, HD]), 90: ("S", [B, H, HD, HD]), 91: ("y_t", [B, H, HD]),
    95: ("context", [B, N, H, HD]), 100: ("context", [B, N, H, HD]),
    101: ("context", [B, N, H, HD]), 104: ("context", [B, N, D_OUT]), 106: ("out", [B, N, D_OUT]),
}
bad = [(ln, nm, sd.get(ln, {}).get(nm)) for ln, (nm, shp) in exp.items() if sd.get(ln, {}).get(nm) != shp]
check("D6", "The shape after each line of forward() is the one the page lists", not bad, str(bad))
check("D7", "Line 96 does not change the shape of context (it is already (b, num_tokens, num_heads, head_dim))",
      sd[95]["context"] == [B, N, H, HD] and (96 not in sd or sd[96].get("context", [B, N, H, HD]) == [B, N, H, HD]),
      f"after line 95: {sd[95]['context']}, after line 96: {sd.get(96, {}).get('context', 'no change recorded')}")
R["gd_params"] = {n: list(p.shape) for n, p in gf.named_parameters()}

# as printed with num_tokens == num_heads: runs, but pairs the wrong entries
torch.manual_seed(3)
x33 = torch.randn(B, H, D_IN)
with torch.no_grad():
    try:
        o_printed = gd(x33)
        o_fixed = gf(x33)
        runs = True
        differ = not torch.allclose(o_printed, o_fixed, atol=1e-5)
        maxdiff = (o_printed - o_fixed).abs().max().item()
        R["gd_equal_scale"] = o_fixed.abs().max().item()
        R["gd_equal_mean"] = o_fixed.abs().mean().item()
    except Exception as e:  # noqa: BLE001
        runs, differ, maxdiff = False, False, float("nan")
        log("error", e)
R["gd_equal_case"] = {"runs": runs, "differ": differ, "maxdiff": maxdiff}
check("D8", f"As printed, with num_tokens = num_heads = {H} the code runs without an error, and its output differs from "
            "the output without line 67", runs and differ, f"largest difference {maxdiff:.3f}. The outputs without line 67 have sizes up to {R.get('gd_equal_scale', float('nan')):.3f}, "
      f"mean size {R.get('gd_equal_mean', float('nan')):.3f}")
# which entries line 101 pairs in that case: rebuild the output from the pieces
with torch.no_grad():
    cap = {}
    hk = gf.norm.register_forward_hook(lambda mod, inp, outp: cap.__setitem__("ctx", outp))
    gf(x33)
    hk.remove()
    ctx33 = cap["ctx"]                                        # after line 100: [sequence, token, head, number]
    g33 = F.silu(gf.W_gate(x33).view(B, H, H, HD))            # the gate as line 61 leaves it: [sequence, token, head, number]
    exp33 = torch.empty_like(ctx33)
    for t_ in range(H):
        for h_ in range(H):
            exp33[:, t_, h_] = ctx33[:, t_, h_] * g33[:, h_, t_]   # the gate of token h in head t
    o_exp33 = gf.out_proj(exp33.reshape(B, H, D_OUT))
gap33 = (o_printed - o_exp33).abs().max().item() if runs else float("nan")
check("D40", f"As printed, with num_tokens = num_heads = {H}: line 101 multiplies the output of token t in head h by the "
             "gate of token h in head t", runs and gap33 < 1e-6, f"largest gap to an output built that way: {gap33:.2e}")

# causality and the state size
with torch.no_grad():
    o0 = gf(x)
    x2 = x.clone()
    x2[:, 3] += 1.0
    o1 = gf(x2)
    ch = [not torch.allclose(o0[:, t], o1[:, t], atol=1e-6) for t in range(N)]
R["gd_out_changed"] = ch
check("D9", "Changing the input of token 3 changes the outputs of tokens 3, 4 and 5 only (the memory passes "
            "information forward only)", ch == [False, False, False, True, True, True], str(ch))
rec12, o12, e12 = trace_forward(gf, x12, src_f)
sd12, _ = shapes_by_line(rec12)
check("D10", "The memory S has the same shape for 6 tokens and for 12 tokens: (b, num_heads, head_dim, head_dim)",
      sd[75]["S"] == [B, H, HD, HD] and sd12[75]["S"] == [B, H, HD, HD] and sd12[90]["S"] == [B, H, HD, HD],
      f"{sd[75]['S']} and {sd12[75]['S']}")

# individual statements of forward(), re-run by hand on the same module
with torch.no_grad():
    b, num_tokens = B, N
    queries, keys, values = gf.W_query(x), gf.W_key(x), gf.W_value(x)
    beta = torch.sigmoid(gf.W_beta(x))
    alpha = -gf.A_log.exp().view(1, 1, -1) * F.softplus(gf.W_alpha(x) + gf.dt_bias)
    gate = gf.W_gate(x)
    check("D11", "beta lies strictly between 0 and 1", bool((beta > 0).all() and (beta < 1).all()),
          f"min {beta.min().item():.3f}, max {beta.max().item():.3f}")
    check("D12", "alpha is below 0, so exp(alpha) lies strictly between 0 and 1",
          bool((alpha < 0).all() and (alpha.exp() > 0).all() and (alpha.exp() < 1).all()),
          f"alpha from {alpha.min().item():.3f} to {alpha.max().item():.3f}, "
          f"exp(alpha) from {alpha.exp().min().item():.3f} to {alpha.exp().max().item():.3f}")
    check("D13", "With A_log = 0 (line 31), exp(alpha) = sigmoid(-(W_alpha(x) + dt_bias))",
          bool((gf.A_log == 0).all()) and torch.allclose(alpha.exp(), torch.sigmoid(-(gf.W_alpha(x) + gf.dt_bias)), atol=1e-6))
    keep0 = math.exp(-F.softplus(torch.tensor(0.0 + 1.0)).item())
    R["keep_at_zero"] = keep0
    check("D14", "When W_alpha(x) = 0, A_log = 0 and dt_bias = 1: alpha = -1.3133 and exp(alpha) = 0.2689",
          abs(-F.softplus(torch.tensor(1.0)).item() + 1.3133) < 1e-4 and abs(keep0 - 0.2689) < 1e-4,
          f"alpha {-F.softplus(torch.tensor(1.0)).item():.4f}, exp(alpha) {keep0:.4f}")
    x3 = x.clone()
    x3[:, 3] += 1.0
    names = ["queries", "keys", "values", "beta", "alpha", "gate"]
    first = [queries, keys, values, beta, alpha, gate]
    second = [gf.W_query(x3), gf.W_key(x3), gf.W_value(x3), torch.sigmoid(gf.W_beta(x3)),
              -gf.A_log.exp().view(1, 1, -1) * F.softplus(gf.W_alpha(x3) + gf.dt_bias), gf.W_gate(x3)]
    only3 = all([bool((u[:, t] != w[:, t]).any()) for t in range(N)] == [False, False, False, True, False, False]
                for u, w in zip(first, second))
    check("D36", "Lines 45 to 54: changing the input of token 3 changes queries, keys, values, beta, alpha and gate "
                 "of token 3 only", only3)
    kv = keys.view(b, num_tokens, H, HD)
    ok = all(kv[i, t, h, j] == keys[i, t, h * HD + j] for i in range(B) for t in range(N) for h in range(H) for j in range(HD))
    check("D15", "view(b, num_tokens, num_heads, head_dim) cuts the d_out numbers of each token into num_heads "
                 "groups of head_dim numbers. Entry [i, t, h, j] is entry [i, t, h*head_dim + j] of the input", ok)
    kt = kv.transpose(1, 2)
    ok = all(kt[i, h, t, j] == kv[i, t, h, j] for i in range(B) for t in range(N) for h in range(H) for j in range(HD))
    check("D16", "transpose(1, 2) swaps the token and head positions of the index: entry [i, h, t, j] is entry [i, t, h, j] "
                 "of the input", ok and tuple(kt.shape) == (B, H, N, HD))
    check("D17", "view and transpose share the storage of their input (they copy no number)",
          kv.data_ptr() == keys.data_ptr() and kt.data_ptr() == keys.data_ptr())
    vt = values.view(b, num_tokens, H, HD).transpose(1, 2)
    bt = beta.view(b, num_tokens, H, HD).transpose(1, 2)
    qt = queries.view(b, num_tokens, H, HD).transpose(1, 2)
    l2 = ns_f["l2norm"]
    qn = l2(qt, dim=-1) / (HD ** 0.5)
    kn = l2(kt, dim=-1)
    klen = kn.norm(dim=-1)
    qlen = qn.norm(dim=-1)
    R["len_keys"] = [klen.min().item(), klen.max().item()]
    R["len_queries"] = [qlen.min().item(), qlen.max().item()]
    check("D18", f"After line 72 every key vector has length 1, and after line 71 every query vector has length "
                 f"1/sqrt(head_dim) = {1 / HD ** 0.5:.3f}",
          bool(((klen - 1).abs() < 1e-4).all() and ((qlen - 1 / HD ** 0.5).abs() < 1e-4).all()),
          f"key length {klen.min().item():.6f}..{klen.max().item():.6f}, query length {qlen.min().item():.6f}..{qlen.max().item():.6f}")
    # one pass of the loop by hand, t = 2, starting from a random state
    S = torch.randn(B, H, HD, HD)
    t = 2
    k_t, q_t, v_t, b_t = kn[:, :, t], qn[:, :, t], vt[:, :, t], bt[:, :, t]
    check("D19", "keys[:, :, t] has shape (b, num_heads, head_dim) and equals entry t of the token dimension",
          tuple(k_t.shape) == (B, H, HD) and all(torch.equal(k_t[i, h], kn[i, h, t]) for i in range(B) for h in range(H)))
    a_t = alpha[:, t].unsqueeze(-1).unsqueeze(-1)
    check("D20", "alpha[:, t] is (b, num_heads), and the two unsqueeze(-1) calls make it (b, num_heads, 1, 1)",
          tuple(alpha[:, t].shape) == (B, H) and tuple(alpha[:, t].unsqueeze(-1).shape) == (B, H, 1)
          and tuple(a_t.shape) == (B, H, 1, 1))
    S1 = S * a_t.exp()
    ok = all(torch.allclose(S1[i, h], S[i, h] * math.exp(alpha[i, t, h].item())) for i in range(B) for h in range(H))
    check("D21", "Line 87 multiplies all head_dim x head_dim entries of one head by that head's single number exp(a_t)", ok)
    kv_mem = (S1 * k_t.unsqueeze(-1)).sum(dim=-2)
    check("D22", "Line 88: kv_mem[j] = sum over i of S[i][j] * k[i]",
          torch.allclose(kv_mem, torch.einsum("bhij,bhi->bhj", S1, k_t), atol=1e-6)
          and tuple(k_t.unsqueeze(-1).shape) == (B, H, HD, 1))
    delta = (v_t - kv_mem) * b_t
    outer = k_t.unsqueeze(-1) * delta.unsqueeze(-2)
    check("D23", "Line 90: k_t.unsqueeze(-1) * delta.unsqueeze(-2) has shape (b, num_heads, head_dim, head_dim) and "
                 "entry [i][j] = k[i] * delta[j]",
          tuple(outer.shape) == (B, H, HD, HD) and tuple(delta.unsqueeze(-2).shape) == (B, H, 1, HD)
          and torch.allclose(outer, torch.einsum("bhi,bhj->bhij", k_t, delta), atol=1e-6))
    S2 = S1 + outer
    recall_after = (S2 * k_t.unsqueeze(-1)).sum(dim=-2)
    check("D24", "After the write, a recall with the same key returns (1 - beta) * old recall + beta * v (the key has length 1)",
          torch.allclose(recall_after, (1 - b_t) * kv_mem + b_t * v_t, atol=1e-4),
          f"largest gap {(recall_after - ((1 - b_t) * kv_mem + b_t * v_t)).abs().max().item():.2e}")
    # a key at a right angle to k_t is not disturbed
    r = torch.randn(B, H, HD)
    r = r - (r * k_t).sum(-1, keepdim=True) * k_t / (k_t * k_t).sum(-1, keepdim=True)
    before = (S1 * r.unsqueeze(-1)).sum(dim=-2)
    after = (S2 * r.unsqueeze(-1)).sum(dim=-2)
    check("D25", "A recall with a key at a right angle to k_t returns the same result before and after the write",
          torch.allclose(before, after, atol=1e-5), f"largest gap {(before - after).abs().max().item():.2e}")
    y_t = (S2 * q_t.unsqueeze(-1)).sum(dim=-2)
    check("D26", "Line 91: y_t[j] = sum over i of S[i][j] * q[i]",
          torch.allclose(y_t, torch.einsum("bhij,bhi->bhj", S2, q_t), atol=1e-6))
    # stack / contiguous / view
    outs = [torch.randn(B, H, HD) for _ in range(N)]
    st_ = torch.stack(outs, dim=2)
    tr_ = st_.transpose(1, 2)
    check("D27", "torch.stack(outs, dim=2) gives (b, num_heads, num_tokens, head_dim), and transpose(1, 2) gives "
                 "(b, num_tokens, num_heads, head_dim)",
          tuple(st_.shape) == (B, H, N, HD) and tuple(tr_.shape) == (B, N, H, HD)
          and all(torch.equal(st_[:, :, t], outs[t]) for t in range(N)))
    failed = False
    try:
        tr_.view(B, N, D_OUT)
    except RuntimeError as e:
        failed = True
        R["view_error"] = str(e)
    check("D28", "Without contiguous(), view(b, num_tokens, d_out) fails on the transposed tensor. With contiguous(), view works",
          failed and (not tr_.is_contiguous()) and tr_.contiguous().is_contiguous()
          and tuple(tr_.contiguous().view(B, N, D_OUT).shape) == (B, N, D_OUT), R.get("view_error", ""))
    # the whole listing with .contiguous() removed from line 95 (line 67 removed as before)
    l95 = open(p_d).read().split("\n")[94]
    assert l95.strip() == "context = torch.stack(outs, dim=2).transpose(1, 2).contiguous()", l95
    ns_nc, _ = load(p_d, patch={67: "        # (line 67 removed)", 95: l95.replace(".contiguous()", "")})
    gnc = ns_nc["GatedDeltaNet"](D_IN, D_OUT, dropout=0.0, num_heads=H).eval()
    gnc.load_state_dict(gf.state_dict())
    try:
        o_nc = gnc(x)
        nc_runs, nc_same = True, bool(torch.equal(o_nc, gf(x)))
    except RuntimeError as e:
        nc_runs, nc_same = False, False
        log("error", e)
    v96 = tr_.view(B, N, H, HD)
    n100 = gf.norm(v96)
    R["no_contiguous"] = {"runs": nc_runs, "same_output": nc_same, "in_order_after_96": v96.is_contiguous(),
                          "in_order_after_100": n100.is_contiguous()}
    check("D39", "In this PyTorch version the listing also runs with .contiguous() removed from line 95, and it gives the "
                 "same output. Line 100 (RMSNorm) returns a tensor that is stored in order, so view at line 104 works",
          nc_runs and nc_same and (not v96.is_contiguous()) and n100.is_contiguous(),
          f"runs: {nc_runs}, same output: {nc_same}, stored in order after line 96: {v96.is_contiguous()}, "
          f"after line 100: {n100.is_contiguous()}")
    c = tr_.contiguous()
    nrm = gf.norm(c)
    check("D29", "nn.RMSNorm(head_dim) divides each vector of head_dim numbers by sqrt(mean of squares + eps), then multiplies "
                 "by a learned weight (all 1 at the start)",
          torch.allclose(nrm, c * torch.rsqrt((c * c).mean(-1, keepdim=True) + 1e-6) * gf.norm.weight, atol=1e-5)
          and bool((gf.norm.weight == 1).all()) and tuple(gf.norm.weight.shape) == (HD,))
    rms = (gf.norm(c) ** 2).mean(-1).sqrt()
    check("D37", "After RMSNorm (weights still 1) each vector of head_dim numbers has a root mean square of 1",
          bool(((rms - 1).abs() < 1e-3).all()), f"{rms.min().item():.5f}..{rms.max().item():.5f}")
    sg_ = F.silu(gate)
    R["silu_gate_range"] = [sg_.min().item(), sg_.max().item()]
    check("D38", "The SiLU gate of line 101 is not limited to the range 0 to 1: in the example run it has values "
                 "below 0 and values above 1",
          sg_.min().item() < 0 and sg_.max().item() > 1,
          f"lowest {sg_.min().item():.3f}, highest {sg_.max().item():.3f}")
    merged = c.view(B, N, D_OUT)
    ok = all(torch.equal(merged[i, t, h * HD:(h + 1) * HD], c[i, t, h]) for i in range(B) for t in range(N) for h in range(H))
    check("D30", "Line 104 joins the num_heads vectors of each token into one vector again: (b, num_tokens, d_out)", ok)
    dr = nn.Dropout(0.5)
    dr.eval()
    check("D31", "nn.Dropout changes nothing in evaluation mode", torch.equal(dr(c), c))
    dr.train()
    torch.manual_seed(5)
    big = torch.ones(100000)
    dd = dr(big)
    frac0 = (dd == 0).float().mean().item()
    R["dropout_demo"] = {"p": 0.5, "zero_fraction": frac0, "kept_value": dd.max().item()}
    check("D32", "In training mode Dropout(0.5) sets about half of the entries to 0 and multiplies the others by 2",
          abs(frac0 - 0.5) < 0.01 and dd.max().item() == 2.0, f"zero fraction {frac0:.3f}, kept value {dd.max().item()}")
    Sz = x.new_zeros(B, H, HD, HD)
    check("D33", "x.new_zeros(...) gives zeros with the data type and device of x",
          Sz.dtype == x.dtype and Sz.device == x.device and bool((Sz == 0).all()))
    check("D34", "A_log.exp().view(1, 1, -1) has shape (1, 1, num_heads), and W_alpha(x) has shape (b, num_tokens, num_heads)",
          tuple(gf.A_log.exp().view(1, 1, -1).shape) == (1, 1, H) and tuple(gf.W_alpha(x).shape) == (B, N, H)
          and tuple(gf.dt_bias.shape) == (H,))
    xx = torch.tensor([3.0, 4.0])
    check("D35", "l2norm([3, 4]) = [0.6, 0.8] (length 5 becomes length 1)",
          torch.allclose(l2(xx), torch.tensor([0.6, 0.8]), atol=1e-6), str(l2(xx).tolist()))
    z0 = l2(torch.zeros(4))
    check("D41", "l2norm of a vector of zeros gives zeros (eps avoids a division by 0)",
          bool(torch.isfinite(z0).all() and (z0 == 0).all()), str(z0.tolist()))

# ---------------------------------------------------------------- toy run of lines 75-93 (b=1, one head, head_dim 4)
log("== Toy run of the loop, lines 75 to 93, copied from the listing")
loop_src = "\n".join(l[8:] for l in open(p_d).read().split("\n")[74:93])  # lines 75..93, de-indented
R["toy_loop_src"] = loop_src


def toy_loop(x, keys, queries, values, beta, alpha, b, num_tokens, num_heads, head_dim):
    """Lines 75-93 of the listing, unchanged except that every step is recorded."""
    trace = []
    S = x.new_zeros(b, num_heads, head_dim, head_dim)
    outs = []
    for t in range(num_tokens):
        k_t = keys[:, :, t]
        q_t = queries[:, :, t]
        v_t = values[:, :, t]
        b_t = beta[:, :, t]
        a_t = alpha[:, t].unsqueeze(-1).unsqueeze(-1)
        step = {"t": t, "S_before": S[0, 0].tolist(), "k": k_t[0, 0].tolist(), "q": q_t[0, 0].tolist(),
                "v": v_t[0, 0].tolist(), "beta": b_t[0, 0].tolist(), "keep": a_t.exp()[0, 0, 0, 0].item()}
        S = S * a_t.exp()
        step["S_fade"] = S[0, 0].tolist()
        kv_mem = (S * k_t.unsqueeze(-1)).sum(dim=-2)
        step["kv_mem"] = kv_mem[0, 0].tolist()
        delta = (v_t - kv_mem) * b_t
        step["diff"] = (v_t - kv_mem)[0, 0].tolist()
        step["delta"] = delta[0, 0].tolist()
        S = S + k_t.unsqueeze(-1) * delta.unsqueeze(-2)
        step["S_write"] = S[0, 0].tolist()
        y_t = (S * q_t.unsqueeze(-1)).sum(dim=-2)
        step["y"] = y_t[0, 0].tolist()
        outs.append(y_t)
        trace.append(step)
    return trace, outs


l2 = ns_f["l2norm"]
hd = 4
raw_k = torch.tensor([[1.0, 0, 0, 0], [0, 1.0, 0, 0], [1.0, 0, 0, 0]])
raw_q = torch.tensor([[1.0, 0, 0, 0], [1.0, 0, 0, 0], [0, 1.0, 0, 0]])
vals = torch.tensor([[2.0, 4.0, 6.0, 8.0], [1.0, 1.0, 1.0, 1.0], [8.0, 8.0, 8.0, 8.0]])
bet = torch.tensor([[1.0] * 4, [1.0] * 4, [0.5] * 4])
keep = torch.tensor([1.0, 1.0, 0.5])
T = 3
keys_t = l2(raw_k.view(1, 1, T, hd), dim=-1)
queries_t = l2(raw_q.view(1, 1, T, hd), dim=-1) / (hd ** 0.5)
alpha_t = torch.log(keep).view(1, T, 1)
trace, outs = toy_loop(torch.zeros(1), keys_t, queries_t, vals.view(1, 1, T, hd), bet.view(1, 1, T, hd), alpha_t,
                       1, T, 1, hd)
R["toy"] = {"head_dim": hd, "steps": trace, "raw_k": raw_k.tolist(), "raw_q": raw_q.tolist()}
for s in trace:
    log(" token", s["t"], "keep", round(s["keep"], 4), "k", [round(v, 3) for v in s["k"]],
        "v", s["v"], "beta", s["beta"][0], "q", [round(v, 3) for v in s["q"]])
    for nm in ("S_before", "S_fade"):
        log("   ", nm, [[round(v, 3) for v in row] for row in s[nm]])
    log("    kv_mem", [round(v, 3) for v in s["kv_mem"]], "diff", [round(v, 3) for v in s["diff"]],
        "delta", [round(v, 3) for v in s["delta"]])
    log("    S_write", [[round(v, 3) for v in row] for row in s["S_write"]])
    log("    y", [round(v, 3) for v in s["y"]])


def r2(v):
    return [round(a, 2) for a in v]


s2 = trace[2]
check("T1", "Example, token 2: the decay with the factor 0.5 halves every entry of the memory",
      all(abs(a - 0.5 * b_) < 1e-5 for ra, rb in zip(s2["S_fade"], s2["S_before"]) for a, b_ in zip(ra, rb)))
check("T2", "Example, token 2: the recall with key [1, 0, 0, 0] returns row 0 of the memory, [1, 2, 3, 4]",
      r2(s2["kv_mem"]) == [1.0, 2.0, 3.0, 4.0], str(r2(s2["kv_mem"])))
check("T3", "Example, token 2: delta = ([8, 8, 8, 8] - [1, 2, 3, 4]) * 0.5 = [3.5, 3, 2.5, 2]",
      r2(s2["delta"]) == [3.5, 3.0, 2.5, 2.0], str(r2(s2["delta"])))
check("T4", "Example, token 2: the write changes row 0 only. Row 0 becomes [4.5, 5, 5.5, 6]",
      r2(s2["S_write"][0]) == [4.5, 5.0, 5.5, 6.0]
      and all(r2(s2["S_write"][i]) == r2(s2["S_fade"][i]) for i in (1, 2, 3)), str([r2(r_) for r_ in s2["S_write"]]))
check("T5", "Example, token 2: reading with query [0, 0.5, 0, 0] returns half of row 1: [0.25, 0.25, 0.25, 0.25]",
      r2(s2["y"]) == [0.25, 0.25, 0.25, 0.25], str(r2(s2["y"])))
check("T6", "Example, token 1: writing under key [0, 1, 0, 0] leaves row 0 unchanged",
      r2(trace[1]["S_write"][0]) == r2(trace[0]["S_write"][0]) == [2.0, 4.0, 6.0, 8.0])
check("T9", "Example, token 1: reading with the key direction of token 0 returns token 0's value times 0.5: [1, 2, 3, 4]",
      r2(trace[1]["y"]) == [1.0, 2.0, 3.0, 4.0] and r2(trace[0]["v"]) == [2.0, 4.0, 6.0, 8.0], str(r2(trace[1]["y"])))
# toy loop equals the module loop: run the real module code path on the same tensors via a tiny subclass-free check
S = torch.zeros(1, 1, hd, hd)
ok = True
for t in range(T):
    g_t = alpha_t[:, t].exp().unsqueeze(-1).unsqueeze(-1)
    S = S * g_t
    kvm = torch.einsum("bhij,bhi->bhj", S, keys_t[:, :, t])
    dl = (vals.view(1, 1, T, hd)[:, :, t] - kvm) * bet.view(1, 1, T, hd)[:, :, t]
    S = S + torch.einsum("bhi,bhj->bhij", keys_t[:, :, t], dl)
    yy = torch.einsum("bhij,bhi->bhj", S, queries_t[:, :, t])
    ok = ok and torch.allclose(yy, outs[t], atol=1e-6)
check("T7", "The numbers of the example agree with the same five steps written with explicit index sums (einsum)", ok)
import inspect  # noqa: E402
toy_src = inspect.getsource(toy_loop)
want = [l.strip().replace("self.", "") for l in loop_src.split("\n") if l.strip() and not l.strip().startswith("#")]
pos, in_order = 0, True
for stmt in want:
    found = toy_src.find(stmt, pos)
    in_order = in_order and found >= 0
    pos = found + len(stmt) if found >= 0 else pos
check("T10", "The loop of the example holds every statement of lines 75 to 93 of Listing 2, unchanged and in the "
             "same order (only self. is removed)", in_order and len(want) == 14, f"{len(want)} statements")
check("T11", "Example, token 0: the memory is all zeros before the token. The token reads half of its own value, "
             "[1, 2, 3, 4] (the read comes after the write)",
      all(v == 0 for row in trace[0]["S_before"] for v in row) and r2(trace[0]["y"]) == [1.0, 2.0, 3.0, 4.0],
      str(r2(trace[0]["y"])))
check("T12", "Example: rows 2 and 3 of the memory hold only zeros after every token",
      all(v == 0 for s_ in trace for row in s_["S_write"][2:] for v in row) and len(trace) == 3,
      "3 tokens")
# a mixed key
mk = l2(torch.tensor([0.6, 0.8, 0.0, 0.0]).view(1, 1, 1, hd), dim=-1)
S_end = torch.tensor(trace[2]["S_write"]).view(1, 1, hd, hd)
mixed = (S_end * mk[:, :, 0].unsqueeze(-1)).sum(dim=-2)[0, 0].tolist()
R["toy_mixed"] = {"k": [0.6, 0.8, 0.0, 0.0], "recall": mixed}
check("T8", "Example: a recall with key [0.6, 0.8, 0, 0] returns 0.6 * row 0 + 0.8 * row 1 = [3.1, 3.4, 3.7, 4.0]",
      r2(mixed) == [3.1, 3.4, 3.7, 4.0], str(r2(mixed)))

# ---------------------------------------------------------------- small notation examples
log("== Notation examples")
S3 = torch.tensor([[1.0, 2, 3], [4, 5, 6], [7, 8, 9]])
k3 = torch.tensor([2.0, 0, 1])
d3 = torch.tensor([10.0, 20, 30])
R["note"] = {
    "S": S3.tolist(), "k": k3.tolist(), "delta": d3.tolist(),
    "k_unsq_shape": list(k3.unsqueeze(-1).shape), "k_unsq": k3.unsqueeze(-1).tolist(),
    "S_times_k_unsq": (S3 * k3.unsqueeze(-1)).tolist(),
    "sum_dim_m2": (S3 * k3.unsqueeze(-1)).sum(dim=-2).tolist(),
    "S_times_k_plain": (S3 * k3).tolist(),
    "d_unsq_shape": list(d3.unsqueeze(-2).shape), "d_unsq": d3.unsqueeze(-2).tolist(),
    "outer": (k3.unsqueeze(-1) * d3.unsqueeze(-2)).tolist(),
    "sum_dim_m1": S3.sum(dim=-1).tolist(), "sum_dim_m2_S": S3.sum(dim=-2).tolist(),
    "unsq0_shape": list(k3.unsqueeze(0).shape),
    "unsq_m2_shape": list(k3.unsqueeze(-2).shape),
}
check("N10", "unsqueeze(-2) turns shape (3,) into (1, 3), and unsqueeze(0) gives (1, 3) too",
      R["note"]["unsq_m2_shape"] == [1, 3] and R["note"]["unsq0_shape"] == [1, 3])
check("N1", "k.unsqueeze(-1) turns shape (3,) into (3, 1), and S * k.unsqueeze(-1) multiplies row i of S by k[i]",
      R["note"]["k_unsq_shape"] == [3, 1] and R["note"]["S_times_k_unsq"] == [[2, 4, 6], [0, 0, 0], [7, 8, 9]])
check("N2", "sum(dim=-2) adds the rows together: [9, 12, 15]", R["note"]["sum_dim_m2"] == [9, 12, 15])
check("N3", "Without unsqueeze, S * k multiplies column j of S by k[j] instead",
      R["note"]["S_times_k_plain"] == [[2, 0, 3], [8, 0, 6], [14, 0, 9]])
check("N4", "k.unsqueeze(-1) * delta.unsqueeze(-2): shapes (3, 1) and (1, 3) give (3, 3) with entry [i][j] = k[i] * delta[j]",
      R["note"]["d_unsq_shape"] == [1, 3] and R["note"]["outer"] == [[20, 40, 60], [0, 0, 0], [10, 20, 30]])
tk = torch.arange(1 * 2 * 3 * 2).view(1, 2, 3, 2)  # (b=1, heads=2, tokens=3, head_dim=2)
R["slice"] = {"shape": list(tk.shape), "tensor": tk.tolist(), "t": 1,
              "result": tk[:, :, 1].tolist(), "result_shape": list(tk[:, :, 1].shape),
              "alt_shape": list(tk[:, :, 1:2].shape), "ellipsis_equal": bool(torch.equal(tk[:, :, 1], tk[:, :, 1, :]))}
check("N5", "On a tensor of shape (1, 2, 3, 2), [:, :, 1] keeps dimensions 0 and 1 whole, takes entry 1 of dimension 2, "
            "keeps dimension 3 whole: shape (1, 2, 2)",
      R["slice"]["result_shape"] == [1, 2, 2] and R["slice"]["result"] == [[[2, 3], [8, 9]]]
      and R["slice"]["ellipsis_equal"] and R["slice"]["alt_shape"] == [1, 2, 1, 2])
row = torch.tensor([[10.0, 11, 12, 13], [20, 21, 22, 23], [30, 31, 32, 33]])  # 3 tokens, d_out 4
v4 = row.view(1, 3, 2, 2)
t4 = v4.transpose(1, 2)
R["viewdemo"] = {"rows": row.tolist(), "view": v4.tolist(), "transpose": t4.tolist(),
                 "view_shape": list(v4.shape), "transpose_shape": list(t4.shape)}
check("N6", "view example: 3 tokens with 4 numbers each become 3 tokens x 2 heads x 2 numbers, and transpose(1, 2) gives "
            "2 heads x 3 tokens x 2 numbers",
      R["viewdemo"]["view"] == [[[[10, 11], [12, 13]], [[20, 21], [22, 23]], [[30, 31], [32, 33]]]]
      and R["viewdemo"]["transpose"] == [[[[10, 11], [20, 21], [30, 31]], [[12, 13], [22, 23], [32, 33]]]])
R["viewdemo"]["index_t1"] = t4[:, :, 1].tolist()
R["viewdemo"]["index_shape"] = list(t4[:, :, 1].shape)
R["viewdemo"]["keep_shape"] = list(t4[:, :, 1:2].shape)
check("N6b", "view example, continued: [:, :, 1] takes token 1 from every head: [[20, 21], [22, 23]], shape (1, 2, 2). "
             "The range [:, :, 1:2] keeps the dimension with size 1: (1, 2, 1, 2)",
      R["viewdemo"]["index_t1"] == [[[20, 21], [22, 23]]] and R["viewdemo"]["index_shape"] == [1, 2, 2]
      and R["viewdemo"]["keep_shape"] == [1, 2, 1, 2])
a = torch.zeros(2, 3, 4, 4)
bb = torch.ones(2, 3, 1, 1) * 2
check("N7", "Broadcasting: (2, 3, 4, 4) * (2, 3, 1, 1) gives (2, 3, 4, 4)", tuple((a * bb).shape) == (2, 3, 4, 4))
x_un = torch.tensor([5.0, 6.0, 7.0])
bb_, nn_, rest = torch.zeros(2, 6, 10).shape
check("N8", "b, num_tokens, _ = x.shape unpacks the three sizes", (bb_, nn_, rest) == (2, 6, 10))
check("N9", "x ** 0.5 is the square root: 4 ** 0.5 = 2", 4 ** 0.5 == 2.0)
kd = torch.ones(2, 3, 6, 4)
check("N11", "sum(dim=-1, keepdim=True) keeps the summed dimension with size 1: (2, 3, 6, 4) gives (2, 3, 6, 1). "
             "Without keepdim it gives (2, 3, 6)",
      tuple((kd * kd).sum(dim=-1, keepdim=True).shape) == (2, 3, 6, 1) and tuple((kd * kd).sum(dim=-1).shape) == (2, 3, 6))

# docs (first line of each documentation string, for the reference list)
R["docs"] = {}
for name, obj in [("torch.nn.Linear", nn.Linear), ("torch.sigmoid", torch.sigmoid), ("torch.nn.functional.silu", F.silu),
                  ("torch.nn.functional.softplus", F.softplus), ("torch.Tensor.unsqueeze", torch.Tensor.unsqueeze),
                  ("torch.unsqueeze", torch.unsqueeze),
                  ("torch.Tensor.view", torch.Tensor.view), ("torch.transpose", torch.transpose),
                  ("torch.stack", torch.stack), ("torch.nn.RMSNorm", nn.RMSNorm), ("torch.nn.Dropout", nn.Dropout),
                  ("torch.Tensor.contiguous", torch.Tensor.contiguous), ("torch.Tensor.new_zeros", torch.Tensor.new_zeros),
                  ("torch.rsqrt", torch.rsqrt)]:
    doc = (obj.__doc__ or "").strip().split("\n\n")
    R["docs"][name] = " ".join(" ".join(doc[:2]).split())[:600]

n_ok = sum(1 for c in R["checks"] if c["ok"])
log(f"== {n_ok} of {len(R['checks'])} checks passed; torch {torch.__version__}, python {R['python']}")
json.dump(R, open(os.path.join(OUT, "results.json"), "w"), indent=1)
open(os.path.join(OUT, "check_output.txt"), "w").write("\n".join(LOG) + "\n")
sys.exit(0 if n_ok == len(R["checks"]) else 1)
