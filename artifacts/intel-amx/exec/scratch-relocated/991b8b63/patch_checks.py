import io
HERE = "/home/jhan/workspace/ai-runs/gated-deltanet-page/"


def patch(name, reps):
    s = io.open(HERE + name, encoding="utf-8").read()
    for a, b in reps:
        assert s.count(a) == 1, (name, s.count(a), a[:60])
        s = s.replace(a, b)
    io.open(HERE + name, "w", encoding="utf-8").write(s)
    print("patched", name, len(reps))


patch("check.py", [
    ('''R["doc_linear_first_line"] = [l.strip() for l in nn.Linear.__doc__.strip().split("\\n") if l.strip()][0]
''',
     '''R["doc_linear_first_line"] = [l.strip() for l in nn.Linear.__doc__.strip().split("\\n") if l.strip()][0]
check("L7", "The same Linear layer accepts 6 tokens and 6,000 tokens (the token count is not in its parameters)",
      tuple(lin_nb(torch.randn(1, 6, D_IN)).shape) == (1, 6, D_OUT)
      and tuple(lin_nb(torch.randn(1, 6000, D_IN)).shape) == (1, 6000, D_OUT),
      f"(1, 6, {D_IN}) -> (1, 6, {D_OUT}) and (1, 6000, {D_IN}) -> (1, 6000, {D_OUT})")
doc_lin = " ".join(nn.Linear.__doc__.split())
check("L8", "The documentation text of nn.Linear says 'affine linear transformation' and gives the rule y = xA^T + b",
      "affine linear transformation" in doc_lin and "y = xA^T + b" in doc_lin, R["doc_linear_first_line"])
'''),
    ('''      and torch.allclose(torch.sigmoid(-u), 1 - torch.sigmoid(u), atol=1e-6))
''',
     '''      and torch.allclose(torch.sigmoid(-u), 1 - torch.sigmoid(u), atol=1e-6))
zz64 = torch.linspace(-12, 12, 4801, dtype=torch.float64)
check("A7", "sigmoid and softplus grow with z: on [-12, 12] a larger z always gives a larger result",
      bool((torch.sigmoid(zz64)[1:] > torch.sigmoid(zz64)[:-1]).all() and (F.softplus(zz64)[1:] > F.softplus(zz64)[:-1]).all()),
      "4801 values of z, 64-bit numbers")
'''),
    ('''      f"mean size {R.get('gd_equal_mean', float('nan')):.3f}")
''',
     '''      f"mean size {R.get('gd_equal_mean', float('nan')):.3f}")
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
'''),
    ('''          torch.allclose(l2(xx), torch.tensor([0.6, 0.8]), atol=1e-6), str(l2(xx).tolist()))
''',
     '''          torch.allclose(l2(xx), torch.tensor([0.6, 0.8]), atol=1e-6), str(l2(xx).tolist()))
    z0 = l2(torch.zeros(4))
    check("D41", "l2norm of a vector of zeros gives zeros (eps avoids a division by 0)",
          bool(torch.isfinite(z0).all() and (z0 == 0).all()), str(z0.tolist()))
'''),
    ('''      str(r2(trace[0]["y"])))
# a mixed key
''',
     '''      str(r2(trace[0]["y"])))
check("T12", "Example: rows 2 and 3 of the memory hold only zeros after every token",
      all(v == 0 for s_ in trace for row in s_["S_write"][2:] for v in row) and len(trace) == 3,
      "3 tokens")
# a mixed key
'''),
])

patch("text_25.py", [
    ("The same layer works for 6 tokens and for 6,000 tokens.</li>", "The same layer works for 6 tokens and for 6,000 tokens. {{chk:L7}}</li>"),
    ("<li>A larger z always gives a larger result.</li>", "<li>A larger z always gives a larger result. {{chk:A7}}</li>"),
])
patch("text_fwd.py", [
    ("This avoids a division by 0 for a vector of zeros.</li>", "This avoids a division by 0 for a vector of zeros. {{chk:D41}}</li>"),
])

patch("text_25.py", [
    ("The PyTorch documentation says “affine linear transformation”.\n{{ref:torch}}</li>",
     "The PyTorch documentation says “affine linear transformation”.\n{{ref:torch}} {{chk:L8}}</li>"),
])
patch("text_26.py", [
    ("Rows 2 and 3 of S stay at 0 in the whole\nexample. {{ref:checks}}</p>", "Rows 2 and 3 of S stay at 0 in the whole\nexample. {{chk:T12}}</p>"),
    ("It multiplies the output of token t in head h by the gate of\ntoken h in head t. In a run",
     "It multiplies the output of token t in head h by the gate of\ntoken h in head t. {{chk:D40}} In a run"),
])
