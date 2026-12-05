"""Figures of the page. Every number comes from out/results.json (written by check.py)."""
import math

from svgkit import (AMBER, AMBER_T, AQUA, AXIS, BLUE, BLUE_T, BLUE_T2, GRAY_B, GRAY_T, GRID, HAIR, INK, INK2, LINE,
                    MUTED, ORANGE, ORANGE_T, WHITE, Svg, f, num)

CODE_BG = "#f1f3f6"


# ------------------------------------------------------------------ Figure A: Linear
def fig_linear(R):
    ex = R["linear_example"]
    W, b, x, y = ex["W"], ex["b"], ex["x"], ex["y"]
    s = Svg("fig-linear", 860, 272, "One vector of 3 numbers goes through a Linear layer with a 2 by 3 weight table "
            "and gives a vector of 2 numbers", min_width=720)
    s.text(16, 22, "(a) One vector through nn.Linear(3, 2)", weight="bold")
    cw, ch = 58, 32
    gx = 160
    # input row
    s.text(150, 58, "input x", anchor="end", weight="bold", size=12.5)
    s.text(150, 73, "d_in = 3 numbers", anchor="end", size=11.5, fill=INK2)
    s.grid(gx, 44, [x], cw=cw, ch=ch, zero_muted=False)
    for i in range(3):
        cx = gx + i * cw + cw / 2
        s.line(cx, 78, cx, 96, arrow=True)
    # the layer
    s.rect(152, 98, 284, 98, fill=GRAY_T, stroke=GRAY_B)
    s.text(160, 114, "Linear", weight="bold", size=12)
    s.text(gx + 1.5 * cw + 30, 114, "weight W", anchor="middle", size=11.5, fill=INK2)
    s.text(370 + cw / 2, 114, "bias b", anchor="middle", size=11.5, fill=INK2)
    s.grid(gx, 124, W, cw=cw, ch=ch, zero_muted=False)
    s.text(352, 124 + ch + 6, "+", anchor="middle", size=17)
    s.grid(370, 124, [[b[0]], [b[1]]], cw=cw, ch=ch, zero_muted=False)
    s.text(150, 124 + 20, "row 0 of W", anchor="end", size=11.5, fill=INK2)
    s.text(150, 124 + ch + 20, "row 1 of W", anchor="end", size=11.5, fill=INK2)
    # output
    s.text(508, 100, "output y", anchor="middle", weight="bold", size=12.5)
    s.text(508, 115, "d_out = 2 numbers", anchor="middle", size=11.5, fill=INK2)
    for j in range(2):
        cy = 124 + j * ch + ch / 2
        s.line(438, cy, 474, cy, arrow=True)
    s.grid(476, 124, [[y[0]], [y[1]]], cw=64, ch=ch, hl_rows=(0, 1), zero_muted=False)
    # arithmetic
    t0 = "y[0] = 1×1 + 0×2 + 2×3 + 0.5 = %s" % num(y[0])
    t1 = "y[1] = 0×1 + 1×2 + (−1)×3 + (−0.5) = %s" % num(y[1])
    s.text(160, 226, t0, mono=True, size=12.5)
    s.text(160, 248, t1, mono=True, size=12.5)
    # panel b
    s.line(572, 14, 572, 258, stroke=HAIR, sw=1)
    s.text(590, 22, "(b) Many token vectors at once", weight="bold")
    lx, ly, c2 = 606, 62, 22
    s.grid(lx, ly, [[""] * 3] * 4, cw=c2, ch=20, hl_rows=(), stroke=GRAY_B)
    s.grid(lx, ly + 20, [[""] * 3], cw=c2, ch=20, hl_rows=(0,), stroke=GRAY_B)
    s.line(lx + 3 * c2 + 12, ly + 30, 742, ly + 30, arrow=True)
    s.text((lx + 3 * c2 + 12 + 742) / 2, ly + 20, "same W, b", anchor="middle", size=11.5)
    s.text((lx + 3 * c2 + 12 + 742) / 2, ly + 46, "row by row", anchor="middle", size=11.5, fill=INK2)
    rx = 752
    s.grid(rx, ly, [[""] * 2] * 4, cw=c2, ch=20, stroke=GRAY_B)
    s.grid(rx, ly + 20, [[""] * 2], cw=c2, ch=20, hl_rows=(0,), hl_fill=BLUE_T, stroke=GRAY_B)
    s.text(lx + 1.5 * c2, ly + 100, "(4, 3)", anchor="middle", mono=True, size=11.5)
    s.text(rx + c2, ly + 100, "(4, 2)", anchor="middle", mono=True, size=11.5)
    s.text(lx + 1.5 * c2, ly + 116, "4 tokens", anchor="middle", size=11, fill=INK2)
    s.text(rx + c2, ly + 116, "4 tokens", anchor="middle", size=11, fill=INK2)
    for i, t in enumerate(["Linear changes the last dimension", "only. Each row (one token) is",
                           "handled alone, with the same W and b."]):
        s.text(590, 214 + i * 16, t, size=11.5, fill=INK2)
    return s.render()


# ------------------------------------------------------------------ Figure B: x and gate
def fig_x(R):
    z = R["sizes"]
    s = Svg("fig-x", 860, 296, "The input x drawn as 2 sheets of 6 rows and 10 columns. A Linear layer turns each row "
            "into a row of 12 numbers, the gate", min_width=720)
    cw, ch = 22, 20

    def block(x0, y0, cols, hl, title, shape, notes):
        s.rect(x0 + 12, y0 - 12, cols * cw, 6 * ch, fill="#f3f5f8", stroke=GRAY_B, sw=1, rx=0)
        fills = {(2, c): hl for c in range(cols)}
        s.grid(x0, y0, [[""] * cols] * 6, cw=cw, ch=ch, fills=fills, stroke=GRAY_B)
        s.text(x0, y0 - 46, title, weight="bold", size=13.5)
        s.text(x0, y0 - 28, shape, mono=True, size=11.5)
        for i, t in enumerate(notes):
            s.text(x0, y0 + 6 * ch + 22 + i * 16, t, size=11.5, fill=INK2)

    xa, ya = 150, 80
    block(xa, ya, z["d_in"], BLUE_T2, "x: the input of the layer", "shape (b, num_tokens, d_in) = (2, 6, 10)",
          ["rows: num_tokens = 6 (one row for each token)", "columns: d_in = 10 numbers for each token",
           "sheets: b = 2 sequences (the second sheet lies behind)"])
    for r in range(6):
        s.text(xa - 8, ya + r * ch + 14, "token %d" % r, anchor="end", size=11, fill=(INK if r == 2 else INK2),
               weight=("bold" if r == 2 else "normal"))
    xb = 520
    block(xb, ya, z["d_out"], AMBER_T, "gate: the raw gate values", "shape (b, num_tokens, d_out) = (2, 6, 12)",
          ["columns: d_out = 12 numbers for each token", "rows and sheets: the same as x"])
    ay = ya + 2 * ch + ch / 2
    x1 = xa + z["d_in"] * cw + 14
    s.line(x1, ay, xb - 6, ay, arrow=True)
    mid = (x1 + xb - 6) / 2
    s.text(mid, ay - 9, "Linear", anchor="middle", weight="bold", size=12)
    s.text(mid, ay + 17, "W_gate", anchor="middle", mono=True, size=11)
    s.text(mid, ay + 32, "(line 37)", anchor="middle", size=10.5, fill=INK2)
    s.text(xa, 286, "Highlighted row: x[0, 2], the 10 numbers of token 2 in sequence 0. It alone gives gate[0, 2], 12 numbers.",
           size=11.5, fill=INK)
    return s.render()


# ------------------------------------------------------------------ function plots
def _fn(name):
    if name == "sigmoid":
        return lambda z: 1 / (1 + math.exp(-z))
    if name == "silu":
        return lambda z: z / (1 + math.exp(-z))
    return lambda z: math.log1p(math.exp(z))


def _panel(s, pid, name, label, color, px0, px1, py0, py1, v0, v1, yticks, xticks, zmin=-6.0, zmax=6.0):
    """One plot panel with its hover layer. py0 is the pixel row of value v0 (bottom)."""
    fn = _fn(name)
    X = lambda z: px0 + (z - zmin) / (zmax - zmin) * (px1 - px0)
    Y = lambda v: py0 - (v - v0) / (v1 - v0) * (py0 - py1)
    for v in yticks:
        s.line(px0, Y(v), px1, Y(v), stroke=(AXIS if abs(v) < 1e-9 else GRID), sw=1)
        s.text(px0 - 8, Y(v) + 4, num(v), anchor="end", size=11, fill="#666666")
    for z in xticks:
        s.line(X(z), py0, X(z), py0 + 4, stroke=AXIS, sw=1)
        s.text(X(z), py0 + 18, num(z), anchor="middle", size=11, fill="#666666")
    pts = [(X(zmin + i * (zmax - zmin) / 240), Y(fn(zmin + i * (zmax - zmin) / 240))) for i in range(241)]
    s.poly(pts, stroke=color, sw=2)
    hov = (
        '<g class="fnpanel" data-fn="%s" data-label="%s" data-zmin="%s" data-zmax="%s" data-px0="%s" data-px1="%s" '
        'data-py0="%s" data-py1="%s" data-v0="%s" data-v1="%s">'
        '<g class="hov" visibility="hidden" pointer-events="none">'
        '<line class="xh" x1="0" x2="0" y1="%s" y2="%s" stroke="#8a8f98" stroke-width="1"/>'
        '<circle class="dot" r="4.5" fill="%s" stroke="#ffffff" stroke-width="2"/>'
        '<g class="tip"><rect width="150" height="42" rx="4" fill="#ffffff" stroke="#c2c2c2"/>'
        '<text class="t1" x="10" y="17" font-family="Helvetica,Arial,sans-serif" font-size="11.5" style="fill:#666666"></text>'
        '<text class="t2" x="10" y="33" font-family="Helvetica,Arial,sans-serif" font-size="12.5" font-weight="bold" style="fill:#191919"></text>'
        '</g></g>'
        '<rect class="hit" x="%s" y="%s" width="%s" height="%s" fill="#ffffff" fill-opacity="0" tabindex="0" '
        'aria-label="%s: move the pointer or use the left and right arrow keys to read values"/></g>'
    ) % (name, label, f(zmin), f(zmax), f(px0), f(px1), f(py0), f(py1), f(v0), f(v1), f(py1), f(py0), color,
         f(px0), f(py1 - 6), f(px1 - px0), f(py0 - py1 + 12), label)
    return X, Y, hov


def fig_sigmoid(R):
    t = R["act_table"]
    s = Svg("fig-sigmoid", 680, 322, "Curve of the sigmoid function for inputs from minus 6 to 6: it rises from near 0 "
            "to near 1 and passes 0.5 at input 0", min_width=560, cls="fnplot")
    X, Y, hov = _panel(s, "sig", "sigmoid", "sigmoid(z)", BLUE, 70, 640, 262, 42, 0.0, 1.0,
                       [0, 0.25, 0.5, 0.75, 1], [-6, -4, -2, 0, 2, 4, 6])
    s.text(70, 26, "sigmoid(z)", size=12, fill="#666666")
    s.text(355, 306, "z (the input, any number)", anchor="middle", size=12, fill="#666666")
    val = dict(zip(t["z"], t["sigmoid"]))
    place = {-4: (0, -11, "middle"), -2: (-9, -9, "end"), 0: (-10, -8, "end"), 2: (10, 17, "start"), 4: (0, 21, "middle")}
    for z, (dx, dy, anc) in place.items():
        v = val[float(z)]
        s.circle(X(z), Y(v), 4.5, fill=BLUE, stroke=WHITE, sw=2)
        s.text(X(z) + dx, Y(v) + dy, "%.3f" % v if z != 0 else "0.5", anchor=anc, size=12)
    s.text(84, 196, "z far below 0:", size=12, fill=INK2)
    s.text(84, 212, "result close to 0", size=12, fill=INK2)
    s.text(628, 92, "z far above 0:", anchor="end", size=12, fill=INK2)
    s.text(628, 108, "result close to 1", anchor="end", size=12, fill=INK2)
    s.raw(hov)
    return s.render()


def fig_three(R):
    t = R["act_table"]
    s = Svg("fig-three", 860, 300, "Three small plots on the same scale: sigmoid stays between 0 and 1, SiLU and "
            "softplus grow like their input for large inputs", min_width=760, cls="fnplot")
    specs = [("sigmoid", "sigmoid(z)", "sigmoid   σ", "1 / (1 + e^(−z))", "update gate β (line 50)", BLUE),
             ("silu", "SiLU(z)", "SiLU   ψ", "z × sigmoid(z)", "output gate (line 101)", ORANGE),
             ("softplus", "softplus(z)", "softplus   φ", "ln(1 + e^z)", "inside the decay gate (lines 51 to 53)", AQUA)]
    hovs = []
    for i, (name, label, title, formula, role, color) in enumerate(specs):
        px0 = 50 + i * 282
        px1 = px0 + 226
        s.text(px0, 22, title, weight="bold", size=13.5)
        s.line(px0 + 92 if name != "softplus" else px0 + 98, 17.5, (px0 + 92 if name != "softplus" else px0 + 98) + 22, 17.5,
               stroke=color, sw=2)
        s.text(px0, 40, formula, mono=True, size=11.5)
        s.text(px0, 57, role, size=11.5, fill=INK2)
        X, Y, hov = _panel(s, name, name, label, color, px0, px1, 252, 78, -1.0, 6.0, [0, 2, 4, 6], [-6, -3, 0, 3, 6])
        hovs.append(hov)
        val = dict(zip(t["z"], t[name]))
        if name == "sigmoid":
            s.text(px1 - 2, Y(1.0) - 9, "always between 0 and 1", anchor="end", size=11.5)
        elif name == "silu":
            m = R["silu_min"]
            s.circle(X(m["z"]), Y(m["value"]), 4.5, fill=color, stroke=WHITE, sw=2)
            s.text(X(m["z"]) - 4, Y(m["value"]) + 17, "lowest: %s" % num(round(m["value"], 3)), anchor="middle", size=11.5)
            s.text(px1 - 34, Y(val[6.0]) + 10, "%.3f at z = 6" % val[6.0], anchor="end", size=11.5)
        else:
            s.text(px0 + 6, Y(0) - 9, "always above 0", size=11.5)
            s.text(px1 - 34, Y(val[6.0]) + 10, "%.3f at z = 6" % val[6.0], anchor="end", size=11.5)
    s.text(430, 290, "z (the input), same scale in all three plots", anchor="middle", size=12, fill="#666666")
    for h in hovs:
        s.raw(h)
    return s.render()


# ------------------------------------------------------------------ Figure: the layer for one token
def fig_layer(R):
    s = Svg("fig-layer", 900, 760, "Gated DeltaNet for one token: six Linear layers read the input vector. The results "
            "go into three memory steps named decay, correct and read. The output passes RMSNorm, the output gate and a "
            "last Linear layer", min_width=820)
    BUS = 24
    LX, LW = 52, 140            # Linear boxes
    TX, TW = 224, 148           # fixed-function boxes
    CX, CW = 404, 180           # signal chips
    MX, MW = 616, 256           # memory panel
    SX, SW_ = MX + 12, MW - 24  # step boxes
    BH = 46
    rows = {"alpha": 148, "k": 248, "v": 310, "beta": 372, "q": 466, "gate": 616}
    # column heads
    s.text(LX + LW / 2, 38, "Linear layer", anchor="middle", size=11.5, fill=INK2)
    s.text(LX + LW / 2, 53, "(name in the code)", anchor="middle", size=11.5, fill=INK2)
    s.text(TX + TW / 2, 46, "then a fixed function", anchor="middle", size=11.5, fill=INK2)
    s.text(CX + CW / 2, 46, "result and its job", anchor="middle", size=11.5, fill=INK2)
    # bus
    s.text(BUS, 92, "x", anchor="middle", weight="bold", size=14)
    s.text(BUS + 6, 96, "t", anchor="start", size=10, weight="bold")
    s.line(BUS, 106, BUS, rows["gate"], stroke=LINE, sw=2.2, cap="round")
    s.text(42, 80, "input vector of token t", size=11.5, fill=INK2)
    s.text(42, 95, "(d_in numbers)", size=11.5, fill=INK2)

    def lane(key, lin, tf, chip1, chip2, gatechip=False, tsize=12):
        y = rows[key]
        s.circle(BUS, y, 3.2, fill=LINE, stroke=None)
        s.line(BUS, y, LX - 2, y, arrow=True)
        s.box(LX, y - BH / 2, LW, BH, ["Linear", lin], fill=GRAY_T, stroke=GRAY_B, weights=["bold", "normal"],
              monos=[False, True], sizes=[12.5, 11.5], gap=17)
        if tf:
            s.line(LX + LW, y, TX - 2, y, arrow=True)
            s.box(TX, y - BH / 2, TW, BH, tf, fill=WHITE, stroke=GRAY_B, sizes=[tsize] * len(tf), gap=16)
            s.line(TX + TW, y, CX - 2, y, arrow=True)
        else:
            s.line(LX + LW, y, CX - 2, y, arrow=True)
        s.box(CX, y - BH / 2, CW, BH, [chip1, chip2], fill=(AMBER_T if gatechip else WHITE),
              stroke=(AMBER if gatechip else LINE), weights=["bold", "normal"], sizes=[12.5, 11.5],
              fills=[INK, INK2], gap=17)

    lane("alpha", "W_alpha", ["softplus, sign change,", "then exp *"], "decay gate α", "share of S to keep, 0 to 1", True)
    lane("k", "W_key", ["L2 norm", "(length becomes 1)"], "key k", "which rows to correct")
    lane("v", "W_value", None, "value v", "what the rows should hold")
    lane("beta", "W_beta", ["sigmoid"], "update gate β", "share of the error to write", True)
    lane("q", "W_query", ["L2 norm, then", "÷ √head_dim"], "query q", "which rows to read")
    lane("gate", "W_gate", ["SiLU"], "output gate", "scales each output number", True)

    # memory panel
    PY0, PY1 = 70, 508
    s.rect(MX, PY0, MW, PY1 - PY0, fill=BLUE_T, stroke=BLUE, sw=1.4, rx=10)
    s.text(MX + MW / 2, PY0 + 22, "Memory S of one head", anchor="middle", weight="bold", size=13)
    s.text(MX + MW / 2, PY0 + 38, "head_dim × head_dim numbers", anchor="middle", size=11.5, fill=INK2)

    def step(y0, y1, n, title, lines):
        s.rect(SX, y0, SW_, y1 - y0, fill=WHITE, stroke=BLUE, sw=1.2, rx=6)
        s.badge(SX + 18, y0 + 18, str(n))
        s.text(SX + 36, y0 + 22.5, title, weight="bold", size=13)
        for yy, txt, ln in lines:
            s.rect(SX + 6, yy - 13, SW_ - 12, 26, fill="#f5f9fe", stroke="#b9d2f3", sw=1, rx=4)
            s.text(SX + 13, yy + 4, txt, size=11.5)
            s.text(SX + SW_ - 11, yy + 4, ln, size=10, fill=MUTED, anchor="end", mono=True)

    ya = rows["alpha"]
    step(ya - 32, ya + 32, 1, "Decay", [(ya + 14, "multiply S by α", "87")])
    s.line(CX + CW, ya, SX - 2, ya, arrow=True)
    yk, yv, yb = rows["k"], rows["v"], rows["beta"]
    step(yk - 48, yb + 22, 2, "Correct", [(yk, "recall = what S returns for k", "88"),
                                           (yv, "error = v − recall", "89"),
                                           (yb, "add β × error to the rows of k", "90")])
    for yy in (yk, yv, yb):
        s.line(CX + CW, yy, SX - 2, yy, arrow=True)
    yq = rows["q"]
    step(yq - 32, yq + 32, 3, "Read", [(yq + 14, "y = what S returns for q", "91")])
    s.line(CX + CW, yq, SX - 2, yq, arrow=True)
    midx = SX + SW_ / 2
    s.line(midx, ya + 32, midx, yk - 50, stroke=BLUE, sw=1.6, arrow=True)
    s.line(midx, yb + 22, midx, yq - 34, stroke=BLUE, sw=1.6, arrow=True)
    # the table stays for the next token
    lx = MX + MW + 14
    s.poly([(MX + MW, 400), (lx, 400), (lx, 46), (MX + MW - 40, 46), (MX + MW - 40, PY0 - 2)], stroke=BLUE, sw=1.6,
           arrow=True)
    s.text(MX + MW - 50, 40, "S stays for the next token", anchor="end", size=11.5, fill=INK)
    # output path
    ox = midx
    s.line(ox, yq + 32, ox, 538, arrow=True)
    s.text(ox + 8, 527, "y of token t", size=11.5, fill=INK2)
    s.box(ox - 70, 540, 140, 38, ["RMSNorm"], fill=GRAY_T, stroke=GRAY_B, size=12.5, weights=["bold"])
    yg = rows["gate"]
    s.line(ox, 578, ox, yg - 15, arrow=True)
    s.circle(ox, yg, 13, fill=WHITE, stroke=LINE, sw=1.4)
    s.line(ox - 6.5, yg - 6.5, ox + 6.5, yg + 6.5, sw=1.6)
    s.line(ox - 6.5, yg + 6.5, ox + 6.5, yg - 6.5, sw=1.6)
    s.text(ox + 21, yg - 3, "multiply,", size=11.5, fill=INK2)
    s.text(ox + 21, yg + 12, "number by number", size=11.5, fill=INK2)
    s.line(CX + CW, yg, ox - 15, yg, arrow=True)
    s.line(ox, yg + 13, ox, 654, arrow=True)
    s.box(ox - 71, 656, 142, BH, ["Linear", "out_proj"], fill=GRAY_T, stroke=GRAY_B, weights=["bold", "normal"],
          monos=[False, True], sizes=[12.5, 11.5], gap=17)
    s.line(ox, 656 + BH, ox, 726, arrow=True)
    s.text(ox, 744, "output vector of token t (d_out numbers)", anchor="middle", size=11.5, fill=INK2)
    # legend
    lx0, ly0 = 52, 690
    s.rect(lx0, ly0 - 11, 16, 14, fill=AMBER_T, stroke=AMBER, rx=3)
    s.text(lx0 + 22, ly0, "gate", size=11.5)
    s.rect(lx0 + 62, ly0 - 11, 16, 14, fill=GRAY_T, stroke=GRAY_B, rx=3)
    s.text(lx0 + 84, ly0, "learned layer", size=11.5)
    s.rect(lx0 + 172, ly0 - 11, 16, 14, fill=BLUE_T, stroke=BLUE, rx=3)
    s.text(lx0 + 194, ly0, "memory", size=11.5)
    s.text(lx0, ly0 + 22, "Small grey numbers: line of Listing 2", size=11, fill=INK2)
    s.text(lx0, ly0 + 40, "* this box also holds 2 learned numbers for each head:", size=11, fill=INK2)
    s.text(lx0 + 9, ly0 + 55, "dt_bias and A_log", size=11, fill=INK2)
    return s.render()


# ------------------------------------------------------------------ Figure: the memory over tokens
def fig_tokens(R):
    s = Svg("fig-tokens", 880, 232, "The memory table S passes from token 0 to token 1 to token 2. Each token runs "
            "decay, correct and read and gives one output", min_width=760)
    s.box(16, 86, 112, 48, ["S = all zeros", "(line 75)"], fill=BLUE_T, stroke=BLUE, sizes=[12.5, 11], fills=[INK, INK2],
          weights=["bold", "normal"], gap=17)
    xs = [176, 404, 632]
    prev = 128
    for i, x0 in enumerate(xs):
        s.line(prev, 110, x0 - 2, 110, stroke=BLUE, sw=3, arrow=True)
        s.text((prev + x0) / 2, 101, "S", anchor="middle", weight="bold", size=12.5)
        s.rect(x0, 70, 172, 80, fill=WHITE, stroke=LINE, sw=1.3, rx=8)
        s.text(x0 + 86, 92, "token %d" % i, anchor="middle", weight="bold", size=13)
        for j, w in enumerate(["decay", "correct", "read"]):
            bx = x0 + 34 + j * 52
            s.badge(bx, 116, str(j + 1), r=9, size=11)
            s.text(bx, 140, w, anchor="middle", size=11, fill=INK2)
        s.line(x0 + 86, 70, x0 + 86, 46, arrow=True)
        s.text(x0 + 86, 36, "y of token %d" % i, anchor="middle", size=12)
        s.line(x0 + 86, 186, x0 + 86, 152, arrow=True)
        s.text(x0 + 86, 202, "α, k, v, β, q", anchor="middle", size=12)
        s.text(x0 + 86, 218, "from the input of token %d" % i, anchor="middle", size=11, fill=INK2)
        prev = x0 + 172
    s.line(prev, 110, 858, 110, stroke=BLUE, sw=3, arrow=True)
    s.text((prev + 858) / 2, 101, "S", anchor="middle", weight="bold", size=12.5)
    s.text(868, 130, "next", anchor="end", size=11, fill=INK2)
    s.text(868, 144, "token", anchor="end", size=11, fill=INK2)
    return s.render()


# ------------------------------------------------------------------ Figure: one token with numbers
def fig_step(R):
    st = R["toy"]["steps"][2]
    r2 = lambda v: [round(a, 4) for a in v]
    Sb = [r2(r) for r in st["S_before"]]
    Sf = [r2(r) for r in st["S_fade"]]
    Sw = [r2(r) for r in st["S_write"]]
    k, q, v, beta = r2(st["k"]), r2(st["q"]), r2(st["v"]), r2(st["beta"])
    keep = round(st["keep"], 4)
    kvm, diff, delta, y = r2(st["kv_mem"]), r2(st["diff"]), r2(st["delta"]), r2(st["y"])
    s = Svg("fig-step", 880, 1050, "One token passes through a 4 by 4 memory table in five lines of code: decay, recall, "
            "error, write and read, with the numbers of each line", min_width=800)
    cw, ch = 46, 28
    TXT = 20
    GX = 500   # x of the S grids in the picture column
    KX = 420   # x of the weight column

    # inputs strip
    s.rect(12, 10, 856, 84, fill="#f7f8fa", stroke=HAIR, sw=1, rx=8)
    s.text(24, 34, "Inputs of this token", weight="bold", size=13)
    s.text(24, 54, "(token 2 of the example,", size=11.5, fill=INK2)
    s.text(24, 70, "one head, head_dim = 4)", size=11.5, fill=INK2)
    c3 = 34

    def vec(x0, label, vals, y0=22):
        s.text(x0 - 6, y0 + 17, label, anchor="end", size=12, weight="bold")
        s.grid(x0, y0, [vals], cw=c3, ch=24, size=12, zero_muted=True)

    vec(250, "key k", k)
    vec(470, "value v", v)
    vec(690, "query q", q)
    s.text(210, 76, "decay gate α = %s" % num(keep), size=12, weight="bold")
    s.text(416, 76, "update gate β = %s" % num(beta[0]), size=12, weight="bold")
    s.text(416 + 152, 76, "(the same for all 4 numbers)", size=11.5, fill=INK2)

    def head(y0, n, title, code, lines):
        s.badge(TXT + 13, y0 + 16, str(n), r=13, size=12)
        s.text(TXT + 34, y0 + 21, title, weight="bold", size=14)
        s.rect(TXT, y0 + 34, 356, 24, fill=CODE_BG, stroke=None, rx=4)
        s.text(TXT + 8, y0 + 50.5, code, mono=True, size=10.8)
        for i, t in enumerate(lines):
            s.text(TXT, y0 + 80 + i * 17, t, size=12, fill=INK2)

    def rowlabels(x0, y0):
        for r in range(4):
            s.text(x0 - 6, y0 + r * ch + 18, "row %d" % r, anchor="end", size=10.5, fill=MUTED)

    def sep(y0):
        s.line(12, y0, 868, y0, stroke=HAIR, sw=1)

    # 1 decay
    y0 = 112
    head(y0, 1, "Decay", "87  S = S * a_t.exp()",
         ["Every number of the table is multiplied by", "α = %s. Old content becomes smaller." % num(keep)])
    g1 = 430
    s.text(g1 + 2 * cw, y0 + 12, "S before", anchor="middle", size=11.5, fill=INK2)
    rowlabels(g1, y0 + 20)
    s.grid(g1, y0 + 20, Sb, cw=cw, ch=ch)
    ax0, ax1 = g1 + 4 * cw + 8, 684 - 8
    s.line(ax0, y0 + 20 + 2 * ch, ax1, y0 + 20 + 2 * ch, arrow=True)
    s.text((ax0 + ax1) / 2, y0 + 20 + 2 * ch - 8, "× %s" % num(keep), anchor="middle", size=12, weight="bold")
    s.text(684 + 2 * cw, y0 + 12, "S after the decay", anchor="middle", size=11.5, fill=INK2)
    ch_cells = {(r, c): AMBER_T for r in range(4) for c in range(4) if abs(Sf[r][c] - Sb[r][c]) > 1e-9}
    s.grid(684, y0 + 20, Sf, cw=cw, ch=ch, fills=ch_cells)
    sep(y0 + 152)

    # 2 recall
    y0 = 276
    head(y0, "2a", "Correct: recall", "88  kv_mem = (S * k_t.unsqueeze(-1)).sum(dim=-2)",
         ["Row i of S is multiplied by k[i]. Then the rows", "are added. Here k selects row 0 alone, so the",
          "recall is row 0: what the table holds for this key."])
    gy = y0 + 20
    s.text(KX + cw / 2, gy - 8, "k", anchor="middle", size=12, weight="bold")
    s.grid(KX, gy, [[a] for a in k], cw=cw, ch=ch, fills={(0, 0): BLUE_T})
    s.text(KX + cw + 17, gy + 2 * ch + 5, "×", anchor="middle", size=15)
    s.text(GX + 2 * cw, gy - 8, "S (after the decay)", anchor="middle", size=11.5, fill=INK2)
    s.grid(GX, gy, Sf, cw=cw, ch=ch, hl_rows=(0,), dim_rows=(1, 2, 3))
    s.line(GX + 2 * cw, gy + 4 * ch + 3, GX + 2 * cw, gy + 4 * ch + 19, arrow=True)
    s.text(GX + 2 * cw + 10, gy + 4 * ch + 15, "add the weighted rows", size=11, fill=INK2)
    s.text(GX - 6, gy + 4 * ch + 41, "kv_mem", anchor="end", size=11.5, mono=True)
    s.grid(GX, gy + 4 * ch + 22, [kvm], cw=cw, ch=ch, fills={(0, c): AMBER_T for c in range(4)})
    s.text(GX + 4 * cw + 12, gy + 18, "weight 1", size=11, fill=INK2)
    s.text(GX + 4 * cw + 12, gy + ch + 18 + ch, "weight 0", size=11, fill=MUTED)
    sep(y0 + 190)

    # 3 error
    y0 = 478
    head(y0, "2b", "Correct: error", "89  delta = (v_t - kv_mem) * b_t",
         ["The table should return v for this key. It", "returns kv_mem now. The difference is the",
          "error. The update gate β scales it."])
    gy = y0 + 14
    labs = [("v", v, {}), ("− kv_mem", kvm, {}), ("= error", diff, {}),
            ("× β = delta", delta, {(0, c): AMBER_T for c in range(4)})]
    for i, (lab, vals, fl) in enumerate(labs):
        yy = gy + i * (ch + 6)
        s.text(GX - 8, yy + 18.5, lab, anchor="end", size=12, weight=("bold" if i in (0, 3) else "normal"))
        s.grid(GX, yy, [vals], cw=cw, ch=ch, fills=fl, zero_muted=False)
    s.text(GX + 4 * cw + 12, gy + 18, "wanted", size=11, fill=INK2)
    s.text(GX + 4 * cw + 12, gy + (ch + 6) + 18, "returned now (recall)", size=11, fill=INK2)
    s.text(GX + 4 * cw + 12, gy + 3 * (ch + 6) + 18, "β = %s" % num(beta[0]), size=11, fill=INK2)
    sep(y0 + 164)

    # 4 write
    y0 = 654
    head(y0, "2c", "Correct: write", "90  S = S + k_t.unsqueeze(-1) * delta.unsqueeze(-2)",
         ["Row i of S receives k[i] × delta. Here only", "row 0 changes. A recall with the same key",
          "now returns (1 − β) × old recall + β × v."])
    gy = y0 + 20
    s.text(KX + cw / 2, gy - 8, "k", anchor="middle", size=12, weight="bold")
    s.grid(KX, gy, [[a] for a in k], cw=cw, ch=ch, fills={(0, 0): BLUE_T})
    s.text(GX + 2 * cw, gy - 8, "S after the write", anchor="middle", size=11.5, fill=INK2)
    ch_cells = {(r, c): AMBER_T for r in range(4) for c in range(4) if abs(Sw[r][c] - Sf[r][c]) > 1e-9}
    s.grid(GX, gy, Sw, cw=cw, ch=ch, fills=ch_cells)
    s.text(GX + 4 * cw + 12, gy + 13, "row 0 + 1 × delta", size=11, fill=INK)
    s.text(GX + 4 * cw + 12, gy + 27, "[1, 2, 3, 4] + [3.5, 3, 2.5, 2]", size=10.5, fill=INK2)
    s.text(GX + 4 * cw + 12, gy + 2 * ch + 18, "rows 1 to 3: + 0 × delta,", size=11, fill=MUTED)
    s.text(GX + 4 * cw + 12, gy + 2 * ch + 33, "unchanged", size=11, fill=MUTED)
    sep(y0 + 152)

    # 5 read
    y0 = 818
    head(y0, 3, "Read", "91  y_t = (S * q_t.unsqueeze(-1)).sum(dim=-2)",
         ["The same arithmetic as the recall, with the", "query q in place of the key. Here q selects",
          "row 1 with weight 0.5. y is this token's output."])
    gy = y0 + 20
    s.text(KX + cw / 2, gy - 8, "q", anchor="middle", size=12, weight="bold")
    s.grid(KX, gy, [[a] for a in q], cw=cw, ch=ch, fills={(1, 0): BLUE_T})
    s.text(KX + cw + 17, gy + 2 * ch + 5, "×", anchor="middle", size=15)
    s.text(GX + 2 * cw, gy - 8, "S (after the write)", anchor="middle", size=11.5, fill=INK2)
    s.grid(GX, gy, Sw, cw=cw, ch=ch, hl_rows=(1,), dim_rows=(0, 2, 3))
    s.line(GX + 2 * cw, gy + 4 * ch + 3, GX + 2 * cw, gy + 4 * ch + 19, arrow=True)
    s.text(GX + 2 * cw + 10, gy + 4 * ch + 15, "add the weighted rows", size=11, fill=INK2)
    s.text(GX - 6, gy + 4 * ch + 41, "y_t", anchor="end", size=11.5, mono=True)
    s.grid(GX, gy + 4 * ch + 22, [y], cw=cw, ch=ch, fills={(0, c): AMBER_T for c in range(4)})
    s.text(GX + 4 * cw + 12, gy + ch + 18, "weight 0.5", size=11, fill=INK2)
    # legend
    ly = 1032
    s.rect(20, ly - 11, 16, 14, fill=BLUE_T, stroke=GRAY_B, rx=0, sw=1)
    s.text(42, ly, "row selected by the key or the query", size=11.5)
    s.rect(290, ly - 11, 16, 14, fill=AMBER_T, stroke=GRAY_B, rx=0, sw=1)
    s.text(312, ly, "numbers that this line produced or changed", size=11.5)
    return s.render()


# ------------------------------------------------------------------ Figure: view, transpose, index
def fig_view(R):
    d = R["viewdemo"]
    rows = d["rows"]
    T = d["transpose"][0]
    idx = d["index_t1"][0]
    s = Svg("fig-view", 880, 560, "A table of 3 tokens with 4 numbers each is cut into 2 heads by view, regrouped by "
            "head with transpose, and indexed to take token 1 of every head", min_width=780)
    cw, ch = 44, 28
    TXT = 20
    PX = 470
    H0, H1 = BLUE_T, ORANGE_T

    def head(y0, n, code, lines, shape, shape_words):
        s.badge(TXT + 12, y0 + 16, str(n))
        s.rect(TXT + 32, y0 + 3, 340, 26, fill=CODE_BG, stroke=None, rx=4)
        s.text(TXT + 40, y0 + 20.5, code, mono=True, size=11.5)
        for i, t in enumerate(lines):
            s.text(TXT, y0 + 50 + i * 17, t, size=12, fill=INK2)
        yy = y0 + 50 + len(lines) * 17 + 6
        s.text(TXT, yy, "shape " + shape, mono=True, size=11.5)
        s.text(TXT, yy + 16, shape_words, size=11.5, fill=INK2)

    def toklabels(x0, y0):
        for r in range(3):
            s.text(x0 - 8, y0 + r * ch + 18, "token %d" % r, anchor="end", size=11, fill=INK2)

    def sep(y0):
        s.line(12, y0, 868, y0, stroke=HAIR, sw=1)

    # 1
    y0 = 14
    head(y0, 1, "keys = self.W_key(x)", ["Each token has d_out = 4 numbers", "(one sequence, 3 tokens)."],
         "(1, 3, 4)", "1 sequence × 3 tokens × 4 numbers")
    toklabels(PX, y0 + 14)
    s.grid(PX, y0 + 14, rows, cw=cw, ch=ch, zero_muted=False)
    sep(y0 + 124)
    # 2
    y0 = 152
    head(y0, 2, "keys = keys.view(1, 3, 2, 2)", ["The 4 numbers of each token are cut into",
                                                   "2 heads of 2 numbers. No number moves."],
         "(1, 3, 2, 2)", "1 sequence × 3 tokens × 2 heads × 2 numbers")
    gy = y0 + 24
    toklabels(PX, gy)
    s.text(PX + cw, gy - 8, "head 0", anchor="middle", size=11.5, weight="bold")
    s.text(PX + 2 * cw + 14 + cw, gy - 8, "head 1", anchor="middle", size=11.5, weight="bold")
    s.grid(PX, gy, [r[:2] for r in rows], cw=cw, ch=ch, fills={(r, c): H0 for r in range(3) for c in range(2)},
           zero_muted=False)
    s.grid(PX + 2 * cw + 14, gy, [r[2:] for r in rows], cw=cw, ch=ch,
           fills={(r, c): H1 for r in range(3) for c in range(2)}, zero_muted=False)
    sep(y0 + 132)
    # 3
    y0 = 298
    head(y0, 3, "keys = keys.transpose(1, 2)", ["Dimensions 1 (tokens) and 2 (heads) are",
                                                  "swapped. Each head now has its own table",
                                                  "with one row for each token."],
         "(1, 2, 3, 2)", "1 sequence × 2 heads × 3 tokens × 2 numbers")
    gy = y0 + 24
    toklabels(PX, gy)
    s.text(PX + cw, gy - 8, "head 0", anchor="middle", size=11.5, weight="bold")
    s.grid(PX, gy, T[0], cw=cw, ch=ch, fills={(r, c): H0 for r in range(3) for c in range(2)}, zero_muted=False)
    hx = PX + 2 * cw + 110
    toklabels(hx, gy)
    s.text(hx + cw, gy - 8, "head 1", anchor="middle", size=11.5, weight="bold")
    s.grid(hx, gy, T[1], cw=cw, ch=ch, fills={(r, c): H1 for r in range(3) for c in range(2)}, zero_muted=False)
    # mark token 1 rows
    s.rect(PX - 2, gy + ch - 2, 2 * cw + 4, ch + 4, fill="none", stroke=INK, sw=2, rx=2)
    s.rect(hx - 2, gy + ch - 2, 2 * cw + 4, ch + 4, fill="none", stroke=INK, sw=2, rx=2)
    sep(y0 + 132)
    # 4
    y0 = 444
    head(y0, 4, "k_t = keys[:, :, 1]", ["Every sequence, every head, token 1 only.",
                                         "The result has no token dimension."],
         "(1, 2, 2)", "1 sequence × 2 heads × 2 numbers")
    gy = y0 + 30
    s.text(PX - 8, gy + 18, "head 0", anchor="end", size=11, fill=INK2)
    s.grid(PX, gy, [idx[0]], cw=cw, ch=ch, fills={(0, c): H0 for c in range(2)}, zero_muted=False)
    s.text(hx - 8, gy + 18, "head 1", anchor="end", size=11, fill=INK2)
    s.grid(hx, gy, [idx[1]], cw=cw, ch=ch, fills={(0, c): H1 for c in range(2)}, zero_muted=False)
    s.line(PX + cw, y0 - 32, PX + cw, gy - 4, arrow=True)
    s.line(hx + cw, y0 - 32, hx + cw, gy - 4, arrow=True)
    s.text(PX + cw + 10, y0 + 12, "the marked rows", size=11, fill=INK2)
    return s.render()


# ------------------------------------------------------------------ Figure: unsqueeze and broadcasting
def fig_unsq(R):
    n = R["note"]
    S, k, d = n["S"], n["k"], n["delta"]
    s = Svg("fig-unsq", 880, 712, "unsqueeze turns a vector of 3 numbers into a column or a row. Multiplying a 3 by 3 "
            "table by the column scales its rows. Multiplying by the plain vector scales its columns", min_width=800)
    cw, ch = 40, 28
    TXT = 20
    PX = 430

    def head(y0, n_, code, lines):
        s.badge(TXT + 12, y0 + 16, str(n_))
        s.rect(TXT + 32, y0 + 3, 352, 26, fill=CODE_BG, stroke=None, rx=4)
        s.text(TXT + 40, y0 + 20.5, code, mono=True, size=11.5)
        for i, t in enumerate(lines):
            s.text(TXT, y0 + 50 + i * 17, t, size=12, fill=INK2)

    def sep(y0):
        s.line(12, y0, 868, y0, stroke=HAIR, sw=1)

    def sign(x0, y0, t):
        s.text(x0, y0, t, anchor="middle", size=15)

    # 1 the shapes
    y0 = 14
    head(y0, 1, "k.unsqueeze(-1)   delta.unsqueeze(-2)",
         ["unsqueeze inserts a dimension of size 1.", "−1: at the last position. A row of 3 becomes a",
          "column of 3. −2: before the last position.", "No number changes."])
    gy = y0 + 22
    s.text(PX + 1.5 * cw, gy - 8, "k", anchor="middle", size=12, weight="bold")
    s.grid(PX, gy, [k], cw=cw, ch=ch, zero_muted=False)
    s.text(PX + 1.5 * cw, gy + ch + 16, "shape (3,)", anchor="middle", size=11, mono=True)
    s.line(PX + 3 * cw + 10, gy + ch / 2, PX + 3 * cw + 66, gy + ch / 2, arrow=True)
    cx = PX + 3 * cw + 78
    s.text(cx + cw / 2, gy - 8, "k.unsqueeze(-1)", anchor="middle", size=11, mono=True)
    s.grid(cx, gy, [[a] for a in k], cw=cw, ch=ch, fills={(r, 0): BLUE_T for r in range(3)}, zero_muted=False)
    s.text(cx + cw / 2, gy + 3 * ch + 16, "shape (3, 1)", anchor="middle", size=11, mono=True)
    dx = cx + cw + 82
    s.text(dx + 1.5 * cw, gy - 8, "delta.unsqueeze(-2)", anchor="middle", size=11, mono=True)
    s.grid(dx, gy, [d], cw=cw, ch=ch, fills={(0, c): ORANGE_T for c in range(3)}, zero_muted=False)
    s.text(dx + 1.5 * cw, gy + ch + 16, "shape (1, 3)", anchor="middle", size=11, mono=True)
    sep(y0 + 136)

    def triple(y0, left, lfill, right, res, rfill=None, ghost=None, gy_off=22, ltitle="", rtitle="", restitle=""):
        gy = y0 + gy_off
        x0 = PX
        if ltitle:
            s.text(x0 + len(left[0]) * cw / 2, gy - 8, ltitle, anchor="middle", size=11.5, fill=INK2)
        s.grid(x0, gy, left, cw=cw, ch=ch, fills=lfill, zero_muted=False)
        x1 = x0 + len(left[0]) * cw
        sign(x1 + 16, gy + len(left) * ch / 2 + 5, "×")
        x2 = x1 + 32
        if rtitle:
            s.text(x2 + len(right[0]) * cw / 2, gy - 8, rtitle, anchor="middle", size=11.5, fill=INK2)
        s.grid(x2, gy, right, cw=cw, ch=ch, fills=rfill or {}, zero_muted=False)
        x3 = x2 + len(right[0]) * cw
        sign(x3 + 16, gy + len(left) * ch / 2 + 5, "=")
        x4 = x3 + 32
        if restitle:
            s.text(x4 + len(res[0]) * cw / 2, gy - 8, restitle, anchor="middle", size=11.5, fill=INK2)
        s.grid(x4, gy, res, cw=cw, ch=ch, fills={(r, c): AMBER_T for r in range(len(res)) for c in range(len(res[0]))},
               zero_muted=False)
        return gy, x4

    # 2 column times table
    y0 = 166
    head(y0, 2, "S * k.unsqueeze(-1)", ["Shapes (3, 3) and (3, 1). The column is repeated", "across the 3 columns of S (broadcasting).",
                                         "Row i of S is multiplied by k[i]."])
    kcol = [[a, a, a] for a in k]
    gy, x4 = triple(y0, S, {}, kcol, n["S_times_k_unsq"],
                    rfill={(r, c): (BLUE_T if c == 0 else "#f3f7fd") for r in range(3) for c in range(3)},
                    ltitle="S", rtitle="column, repeated", restitle="result")
    sep(y0 + 124)

    # 3 sum of the rows
    y0 = 306
    head(y0, 3, "(S * k.unsqueeze(-1)).sum(dim=-2)", ["sum(dim=-2) adds along dimension −2, the rows.",
                                                       "The 3 rows are added into one row. The",
                                                       "result has no row dimension: shape (3,)."])
    gy = y0 + 22
    s.text(PX + 1.5 * cw, gy - 8, "result of step 2", anchor="middle", size=11.5, fill=INK2)
    s.grid(PX, gy, n["S_times_k_unsq"], cw=cw, ch=ch, zero_muted=False)
    s.line(PX + 3 * cw + 10, gy + 1.5 * ch, PX + 3 * cw + 66, gy + 1.5 * ch, arrow=True)
    s.text(PX + 3 * cw + 38, gy + 1.5 * ch - 8, "add rows", anchor="middle", size=11, fill=INK2)
    rx = PX + 3 * cw + 78
    s.grid(rx, gy + ch, [n["sum_dim_m2"]], cw=cw, ch=ch, fills={(0, c): AMBER_T for c in range(3)}, zero_muted=False)
    s.text(rx + 1.5 * cw, gy + 2 * ch + 16, "shape (3,)", anchor="middle", size=11, mono=True)
    sep(y0 + 124)

    # 4 without unsqueeze
    y0 = 446
    head(y0, 4, "S * k      (no unsqueeze)", ["Shapes (3, 3) and (3,). PyTorch matches k with", "the last dimension. It repeats k down the 3 rows.",
                                               "Column j of S is multiplied by k[j]: another result."])
    krow = [list(k), list(k), list(k)]
    triple(y0, S, {}, krow, n["S_times_k_plain"],
           rfill={(r, c): (BLUE_T if r == 0 else "#f3f7fd") for r in range(3) for c in range(3)},
           ltitle="S", rtitle="row, repeated", restitle="result")
    sep(y0 + 124)

    # 5 outer product
    y0 = 586
    head(y0, 5, "k.unsqueeze(-1) * delta.unsqueeze(-2)", ["Shapes (3, 1) and (1, 3) give (3, 3). The column",
                                                           "is repeated across, the row is repeated down.",
                                                           "Entry [i][j] = k[i] × delta[j]."])
    gy = y0 + 22
    s.text(PX + cw / 2, gy - 8, "(3, 1)", anchor="middle", size=11, mono=True)
    s.grid(PX, gy, [[a] for a in k], cw=cw, ch=ch, fills={(r, 0): BLUE_T for r in range(3)}, zero_muted=False)
    sign(PX + cw + 16, gy + 1.5 * ch + 5, "×")
    x2 = PX + cw + 32
    s.text(x2 + 1.5 * cw, gy + ch - 8, "(1, 3)", anchor="middle", size=11, mono=True)
    s.grid(x2, gy + ch, [d], cw=cw, ch=ch, fills={(0, c): ORANGE_T for c in range(3)}, zero_muted=False)
    sign(x2 + 3 * cw + 16, gy + 1.5 * ch + 5, "=")
    x4 = x2 + 3 * cw + 32
    s.text(x4 + 1.5 * cw, gy - 8, "(3, 3)", anchor="middle", size=11, mono=True)
    s.grid(x4, gy, n["outer"], cw=cw, ch=ch, fills={(r, c): AMBER_T for r in range(3) for c in range(3)},
           zero_muted=False)
    return s.render()
