"""Added text of section 2.6: the new picture of Gated DeltaNet and the note about line 67."""
from pagelib import fixed, numtxt, vec


def _r(values):
    return [round(v, 4) for v in values]


def _figure8_table(C):
    rows = [
        ("Two stacked “Linear” boxes under Q and K", "Linear `W_query` and Linear `W_key`", "45 and 46"),
        ("“Conv” boxes (red)", "not shown", "not in the listing. The article leaves the convolution out."),
        ("“L2 Norm” boxes (yellow)", "the two boxes “L2 norm”", "71 and 72"),
        ("“Linear” box under V", "Linear `W_value`", "47"),
        ("Circle with σ on the path of V", "not shown",
         "not in the listing. The listing uses the value as the Linear layer returns it."),
        ("Two stacked “Linear” boxes under α and β", "Linear `W_alpha` and Linear `W_beta`", "52 and 50"),
        ("Circle with φ (softplus), then α", "the box “softplus, sign change, then exp” and the decay gate α",
         "51 to 53, 85 and 87"),
        ("Circle with σ (sigmoid), then β", "the box “sigmoid” and the update gate β", "50"),
        ("The box “Gated Delta Rule”", "the blue memory panel with the steps Decay, Correct and Read", "75 to 93"),
        ("The box “RMSNorm”", "RMSNorm", "100"),
        ("“Linear” box, circle with ψ (SiLU) and the ⊗ circle: the output gate",
         "Linear `W_gate`, the box “SiLU”, the output gate and the multiply circle", "54 and 101"),
        ("“Linear” box at the top", "Linear `out_proj`", "106"),
    ]
    return C.table(["In Figure 8 (lower diagram)", "In Figure D", "Lines of Listing 2"],
                   [[C.t(a), C.t(b), C.t(c)] for a, b, c in rows])


def _example_table(C):
    steps = C.R["toy"]["steps"]
    assert len(steps) == 3
    cols = []
    for s in steps:
        beta = _r(s["beta"])
        assert len(set(beta)) == 1
        sw = [_r(r) for r in s["S_write"]]
        assert sw[2] == [0, 0, 0, 0] and sw[3] == [0, 0, 0, 0]
        cols.append([vec(_r(s["k"])), vec(_r(s["v"])), numtxt(round(s["keep"], 4)), numtxt(beta[0]),
                     vec(_r(s["q"])), vec(sw[0]), vec(sw[1]), vec(_r(s["y"]))])
    names = ["Key k", "Value v", "Decay gate α", "Update gate β", "Query q", "Row 0 of S after the token",
             "Row 1 of S after the token", "Output y of the token"]
    rows = [["<b>%s</b>" % nm] + [c[i] for c in cols] for i, nm in enumerate(names)]
    return C.table(["", "Token 0", "Token 1", "Token 2 (Figure F)"], rows, cls="vec")


def _functions_table(C):
    t = C.R["act_table"]
    head = ["Function", "Formula"] + ["z = %s" % numtxt(z) for z in t["z"]]
    spec = [("sigmoid (σ)", "1 / (1 + e<sup>−z</sup>)", "sigmoid"),
            ("SiLU (ψ)", "z × sigmoid(z)", "silu"),
            ("softplus (φ)", "ln(1 + e<sup>z</sup>)", "softplus")]
    rows = [[a, b] + [fixed(v, 3) for v in t[key]] for a, b, key in spec]
    return C.table(head, rows, num_cols=tuple(range(2, 2 + len(t["z"]))), nowrap_cols=(0, 1))


def picture_section(C):
    R = C.R
    assert R["gd_out_changed"] == [False, False, False, True, True, True]
    m = R["silu_min"]
    mixed = R["toy_mixed"]
    assert mixed["k"] == [0.6, 0.8, 0.0, 0.0] and [round(v, 2) for v in mixed["recall"]] == [3.1, 3.4, 3.7, 4.0]
    out = [C.t("""<section class="added" id="picture">
<p class="addtag">Added explanation</p>
<h2>A more intuitive picture of Gated DeltaNet</h2>
<ul>
<li>The lower diagram of Figure 8 shows which boxes the layer has. It draws the “Gated Delta Rule” as one closed box.</li>
<li>It does not show what that box does. It does not show what passes from one token to the next token.</li>
<li>The figures of this section show both. They follow <a href="#listing2">Listing 2</a>, which comes after this
section. They use the code without line 67.</li>
</ul>

<h3>The idea in four points</h3>
<ol>
<li><b>Each head keeps a memory.</b> The memory is a table S with `head_dim` rows and `head_dim` columns. In the
examples that is 4 × 4 = 16 numbers. It starts with zeros.</li>
<li><b>The layer handles the tokens one after the other.</b> Each token changes the table and then reads from it.</li>
<li><b>Each token does three things with the table.</b>
  <ul>
  <li><b>Decay.</b> All numbers of the table are multiplied by the same factor between 0 and 1.</li>
  <li><b>Correct.</b> The token reads the table with its key. It compares the result with
  its value. It adds a share of the difference to the table.</li>
  <li><b>Read.</b> The token reads the table with its query. The result is the output of the token.</li>
  </ul></li>
<li><b>The table is the only path between tokens.</b> A token affects later tokens only through S. It never affects
earlier tokens. {{chk:D9}} The size of S does not depend on the number of tokens. {{chk:D10}}</li>
</ol>
<p>The words key, value and query come from attention. Here their roles are these:</p>
<ul>
<li>The key decides which rows of the table receive the value.</li>
<li>The value is what the table should return for this key.</li>
<li>The query decides which rows of the table the token reads.</li>
</ul>

<h3>One token, from its input to its output</h3>
""")]
    out.append(C.fig("fig-layer", C.t(
        "Gated DeltaNet for one token and one head, as Listing 2 computes it. Six Linear layers read the input vector "
        "of the token. Three results are gates (amber). The blue panel is the memory with its three steps. The small "
        "grey numbers are the lines of Listing 2."),
        take="One token: decay the table, correct it, read from it. The table then stays for the next token."))
    out.append(C.t("""
<ul>
<li>Read the figure from left to right. The input vector of one token goes into six Linear layers. Each layer has
its own weights.</li>
<li>Three of the six results are gates. Each gate scales one thing:
  <ul>
  <li>the decay gate α scales the whole table,</li>
  <li>the update gate β scales the correction,</li>
  <li>the output gate scales the output.</li>
  </ul></li>
<li>In this page α is the share of the table that stays: a number between 0 and 1. In Listing 2 the variable `alpha`
holds the logarithm of that share. Line 87 applies `exp` to it.</li>
<li>The blue panel is the memory of one head. The three steps run from top to bottom.</li>
<li>The blue arrow on the right shows that the table stays. The next token starts with the table that this token leaves.</li>
<li>Below the panel the result of the read step passes three more steps: RMSNorm (a layer that scales the 4 numbers of
each head to a standard size), the output gate and the last Linear layer.</li>
<li>The figure leaves out Dropout (line 105). Dropout changes nothing when the model is used. {{chk:D31}}</li>
</ul>
<p>The table below lists where each part of Figure 8 is in Figure D and in Listing 2.</p>
""") + _figure8_table(C) + C.t("""
<h3>The memory passes from token to token</h3>
"""))
    out.append(C.fig("fig-tokens", C.t(
        "Three tokens in a row. Each token receives the table S from the token before it, runs the three steps, gives "
        "one output and passes the table to the next token."),
        take="The table S is the only thing that passes from one token to the next."))
    out.append(C.t("""
<ul>
<li>Token 0 starts with a table of zeros (line 75).</li>
<li>The loop of Listing 2 runs its body one time for each token. {{chk:D5}} Every pass works with tensors of the same
shapes. {{chk:D4}}</li>
<li>So the work for one token does not grow with the number of earlier tokens. Twice as many tokens need twice as
much work. The article says “scales linearly” for this.</li>
<li>Attention is different. It compares each token with every earlier token. The table of weights has 6 × 6 entries
for 6 tokens and 12 × 12 entries for 12 tokens. {{chk:G10}}</li>
<li>The disadvantage: the table S has a fixed size. It cannot hold every detail of a long text. All information from
earlier tokens must pass through this one table. The article calls this the “memory (S) bottleneck”.</li>
</ul>

<h3>One token with numbers</h3>
<ul>
<li>{{fig:fig-step}} follows one head with `head_dim` = 4 through lines 87 to 91 of Listing 2. Steps 2a, 2b and 2c
are the three lines of the step “Correct” in {{fig:fig-layer}}.</li>
<li>The example has 3 tokens. Figure F shows token 2, the last one. The table under the figure lists all three.</li>
<li>The keys, values, queries and gates of the example are chosen numbers. The numbers are then easy to follow. In a real
layer the six Linear layers produce them.</li>
<li>The check run sent these inputs through the loop of Listing 2. {{chk:T10,T7}}</li>
</ul>
"""))
    out.append(C.fig("fig-step", C.t(
        "Token 2 of the example. Left: the line of Listing 2 and what it does. Right: the numbers before and after the "
        "line. Blue marks the row that the key or the query selects. Amber marks the numbers that the line produced "
        "or changed."),
        take="Decay halves the table. Correct moves row 0 half of the way toward the value. Read returns half of row 1."))
    out.append(C.t("""<p>The three tokens of the example. Read each column from top to bottom. Rows 2 and 3 of S stay at 0 in the whole
example. {{chk:T12}}</p>""") + _example_table(C) + C.t("""
<p><b>What the example shows.</b></p>
<ul>
<li><b>Token 0 stores a value and reads it.</b>
  <ul>
  <li>The key selects row 0. The table holds only zeros. So the error is the whole value. With β = 1 the token writes all of
  it. Row 0 now holds [2, 4, 6, 8].</li>
  <li>The query selects row 0 with the weight 0.5. The output is half of row 0: [1, 2, 3, 4]. {{chk:T11}}</li>
  <li>The read comes after the write. So a token can read the value that it wrote itself.</li>
  </ul></li>
<li><b>Token 1 stores a second value and reads the first one.</b>
  <ul>
  <li>Its key selects row 1. Row 0 does not change. {{chk:T6}}</li>
  <li>Its query selects row 0. So token 1 reads the value that token 0 stored: [1, 2, 3, 4]. {{chk:T9}}</li>
  <li>This is how information from an earlier token reaches a later token.</li>
  </ul></li>
<li><b>Token 2 corrects an old value (Figure F).</b>
  <ul>
  <li>The decay gate α = 0.5 halves every number of the table. {{chk:T1}}</li>
  <li>The key of token 2 is the key of token 0. The table returns [1, 2, 3, 4] for it. {{chk:T2}}</li>
  <li>The value of token 2 is [8, 8, 8, 8]. The error is [7, 6, 5, 4]. With β = 0.5 the token writes half of the error.
  {{chk:T3}}</li>
  <li>Row 0 becomes [4.5, 5, 5.5, 6]. That is the middle between the old recall and the value of token 2. {{chk:T4}}</li>
  <li>The query selects row 1 with the weight 0.5. The output is [0.25, 0.25, 0.25, 0.25]. {{chk:T5}}</li>
  </ul></li>
<li><b>What the two gates of the memory do.</b>
  <ul>
  <li>α = 1 keeps the table. α = 0 clears it. A value between them reduces the old content at every token.</li>
  <li>β = 1 replaces the old recall by the new value. β = 0 writes nothing. A value between them moves the recall
  a part of the way toward the new value. {{chk:D24}}</li>
  </ul></li>
<li><b>Why the memory is not exact.</b>
  <ul>
  <li>The keys of this example select single rows. Such keys are at right angles to each other. Values stored
  under them do not change each other. {{chk:D25}}</li>
  <li>A real key has several numbers that are not 0. It writes its value into several rows.</li>
  <li>Example: the key [0.6, 0.8, 0, 0] reads 0.6 × row 0 + 0.8 × row 1 = {{mixed}}. It receives a mix of the two
  stored values. {{chk:T8}}</li>
  <li>At most `head_dim` keys can be at right angles to each other. So a head with `head_dim` = 4 holds at most 4
  values that do not mix.</li>
  </ul></li>
</ul>

<h3>The three gate functions of Figure 8</h3>
<ul>
<li>The legend of Figure 8 names three functions: σ (sigmoid), ψ (SiLU) and φ (softplus).</li>
<li>Each of them turns the raw result of a Linear layer into a gate. The raw result can be any number.</li>
</ul>
""", mixed=vec([round(v, 2) for v in mixed["recall"]])))
    out.append(C.fig("fig-three", C.t(
        "The three functions on the same scale. Move the pointer over a plot to read values. With the keyboard: move "
        "the focus to a plot, then use the left and right arrow keys."),
        take="Sigmoid stays between 0 and 1. SiLU and softplus grow with their input."))
    out.append(_functions_table(C))
    out.append(C.t("""
<ul>
<li><b>Sigmoid (σ)</b> makes the update gate β (line 50). Its result is a share between 0 and 1. {{chk:A1}}</li>
<li><b>SiLU (ψ)</b> makes the output gate (line 101).
  <ul>
  <li>SiLU(z) is z × sigmoid(z). {{chk:A2}}</li>
  <li>For z far above 0 the result is close to z. For z far below 0 the result is close to 0.</li>
  <li>Its lowest value is {{smin}}, near z = {{sminz}}. {{chk:A4}}</li>
  <li>So the output gate is not a share between 0 and 1. It can also move a number away from 0, and it can change the sign of
  a number. {{chk:D38}} This is a difference from the sigmoid gate of Listing 1.</li>
  </ul></li>
<li><b>Softplus (φ)</b> is inside the decay gate (lines 51 to 53).
  <ul>
  <li>softplus(z) is ln(1 + e<sup>z</sup>). Its result is always above 0. {{chk:A3,A5}}</li>
  <li>The code puts a minus sign in front of it. Line 87 then applies `exp`. The result is the share α between
  0 and 1. {{chk:D12}}</li>
  </ul></li>
</ul>
</section>
""", smin=fixed(m["value"], 3), sminz=fixed(m["z"], 2)))
    return "".join(out)


def line67_note(C):
    R = C.R
    err = R["gd_printed_error"]
    assert err["line"] == 101
    eq = R["gd_equal_case"]
    assert eq["runs"] and eq["differ"]
    assert R["gd_printed_shapes"]["67"]["gate"] == [2, 3, 6, 4] and R["gd_printed_shapes"]["100"]["context"] == [2, 6, 3, 4]
    return C.t("""<section class="added" id="line67">
<p class="addtag">Added note</p>
<div class="warn">
<h3>Line 67 of Listing 2 is a defect</h3>
<ul>
<li><b>What happens.</b> As the article prints it, `forward()` stops at line 101 with an error. With the example
sizes (6 tokens, 3 heads) the message is: {{chk:D1}}
<pre class="code">{{msg}}</pre></li>
<li><b>The cause.</b> Line 67 swaps the token dimension and the head dimension of `gate`. Its shape becomes
(b, num_heads, num_tokens, head_dim) = (2, 3, 6, 4). At line 101 `context` has the shape
(b, num_tokens, num_heads, head_dim) = (2, 6, 3, 4). The two shapes do not fit. {{chk:D2}}</li>
<li><b>A case without an error message.</b> When the number of tokens equals the number of heads, the two shapes are
equal. The code then runs and gives a wrong result. It multiplies the output of token t in head h by the gate of
token h in head t. {{chk:D40}} In a run with 3 tokens and 3 heads the largest difference from the correct output was
{{maxdiff}}. The largest correct output number was {{scale}} (as an absolute value). So the error is as large
as the outputs. {{chk:D8}}</li>
<li><b>The fix.</b> Remove line 67. `gate` then keeps the shape (2, 6, 3, 4), and line 101 works. {{chk:D3}}
The repository of the author no longer has this line. A change of 2026-06-02 removed it. {{ref:repo}}</li>
<li><b>In this page.</b> Listing 2 shows the line as the article prints it, with a mark. All explanations, shapes
and checks use the code without line 67. No other line is changed.</li>
</ul>
</div>
</section>
""", msg=err["message"], maxdiff=fixed(eq["maxdiff"], 3), scale=fixed(R["gd_equal_scale"], 3))
