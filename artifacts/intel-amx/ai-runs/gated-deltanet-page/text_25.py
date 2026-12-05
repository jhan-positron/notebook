"""Added text: the section about Linear and the explanation of Listing 1 (gated attention)."""
from pagelib import fixed, numtxt, vec


def _linear_table(C):
    R = C.R
    ga, gd = R["ga_params"], R["gd_params"]

    def wt(p, name):
        w = p[name + ".weight"]
        return "%d × %d" % (w[0], w[1])

    def bias(p, name, fixed_false=False):
        if name + ".bias" in p:
            return "yes, %d numbers" % p[name + ".bias"][0]
        return "no (<code>bias=False</code>)" if fixed_false else "no, unless <code>qkv_bias=True</code>"

    rows = []

    def grp(title):
        rows.append('<tr class="grp"><th colspan="8">%s</th></tr>' % title)

    def row(p, name, made, used, sizes, result, box, fixed_false=False):
        rows.append("<tr><td><code>%s</code></td><td class=\"n\">%d</td><td class=\"n\">%d</td><td>%s</td>"
                    "<td class=\"c\">%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                        name, made, used, sizes, wt(p, name), bias(p, name, fixed_false), result, box))

    io = "d_in → d_out (10 → 12)"
    oo = "d_out → d_out (12 → 12)"
    grp("Listing 1, gated attention (upper diagram of Figure 8: 5 “Linear” boxes)")
    row(ga, "W_query", 15, 34, io, "the query of each token", "the box under Q")
    row(ga, "W_key", 20, 39, io, "the key of each token", "the box under K")
    row(ga, "W_value", 21, 40, io, "the value of each token", "the box under V")
    row(ga, "W_gate", 18, 37, io, "the raw gate values", "the box under the σ circle")
    row(ga, "out_proj", 23, 69, oo, "the output of the layer", "the box at the top")
    grp("Listing 2, Gated DeltaNet (lower diagram of Figure 8: 7 “Linear” boxes)")
    row(gd, "W_query", 19, 45, io, "the query of each token", "one of the two stacked boxes under Q and K")
    row(gd, "W_key", 20, 46, io, "the key of each token", "the other stacked box under Q and K")
    row(gd, "W_value", 21, 47, io, "the value of each token", "the box under V")
    row(gd, "W_alpha", 29, 52, "d_in → num_heads (10 → 3)", "the raw decay gate values, one for each head",
        "one of the two stacked boxes under α and β", True)
    row(gd, "W_beta", 25, 50, io, "the raw update gate values", "the other stacked box under α and β", True)
    row(gd, "W_gate", 24, 54, io, "the raw output gate values", "the box under the ψ circle", True)
    row(gd, "out_proj", 40, 106, oo, "the output of the layer", "the box at the top")
    # the line numbers above are checked against the listings
    for listing, name, made, used in [(1, "W_query", 15, 34), (1, "W_key", 20, 39), (1, "W_value", 21, 40),
                                      (1, "W_gate", 18, 37), (1, "out_proj", 23, 69), (2, "W_query", 19, 45),
                                      (2, "W_key", 20, 46), (2, "W_value", 21, 47), (2, "W_alpha", 29, 52),
                                      (2, "W_beta", 25, 50), (2, "W_gate", 24, 54), (2, "out_proj", 40, 106)]:
        assert ("self.%s = nn.Linear(" % name) in C.src[listing][made - 1], (listing, name, made)
        assert ("self.%s(" % name) in C.src[listing][used - 1], (listing, name, used)
    head = ["Name in the code", "Created at line", "Used at line", "Input size → output size", "Weight table",
            "Bias", "What the result is", "Box in Figure 8"]
    return ('<div class="tablewrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
        "".join("<th>%s</th>" % h for h in head), "".join(rows)))


def linear_section(C):
    R = C.R
    ex = R["linear_example"]
    assert ex["x"] == [1.0, 2.0, 3.0] and ex["y"] == [7.5, -1.5]
    assert R["linear_param_count"] == 120
    out = [C.t("""<section class="added" id="linear">
<p class="addtag">Added explanation</p>
<h2>What `Linear` is</h2>
<ul>
<li>`nn.Linear` is a layer of PyTorch (the Python library that both listings use). Figure 8 of the article draws it as
a grey box named “Linear”.</li>
<li>A Linear layer takes a vector (a list of numbers) with `d_in` numbers. It returns a vector with `d_out` numbers.</li>
<li>Each output number is a weighted sum of all input numbers, plus one more number named the bias.</li>
</ul>
<div class="formula">y[j] = W[j][0] × x[0]  +  W[j][1] × x[1]  +  …  +  W[j][d_in − 1] × x[d_in − 1]  +  b[j]</div>
<ul>
<li>`x` is the input vector. `y` is the output vector. `j` counts the output numbers from 0 to `d_out` − 1.</li>
<li>`W` is the weight table. It has `d_out` rows and `d_in` columns. Row `j` holds the weights for output
number `j`. {{chk:L1,L2}}</li>
<li>`b` is the bias. It has `d_out` numbers.</li>
<li>The PyTorch documentation writes the same rule as y = xA<sup>T</sup> + b. There A is the weight table.
{{ref:torch}} {{chk:L4}}</li>
</ul>
""")]
    out.append(C.fig("fig-linear", C.t(
        "A Linear layer with `d_in` = 3 and `d_out` = 2. Part (a): the input [1, 2, 3] gives the output {{y}}. "
        "Part (b): on a table of 4 token vectors the layer handles each row alone, with the same weights.",
        y=vec(ex["y"])), take="Each output number is one row of W times the input, plus one bias number."))
    out.append(C.t("""
<h3>Four facts that the two listings use</h3>
<ol>
<li><b>The weights are learned.</b>
  <ul>
  <li>`W` and `b` are the parameters of the layer. They start as small random numbers. For `d_in` = 10 each starting
  weight lies between −0.316 and 0.316. {{chk:L6}}</li>
  <li>Training (the process that adjusts the parameters until the model gives good outputs) sets their final values.</li>
  <li>The layer has no other rule. All of its behaviour is in `W` and `b`.</li>
  </ul></li>
<li><b>Linear changes the last dimension only.</b>
  <ul>
  <li>In both listings the input `x` is a tensor (a block of numbers with several dimensions). Its shape (the list of
  the sizes of its dimensions) is (b, num_tokens, d_in).</li>
  <li>Linear applies the rule above to the vector of each token alone. All tokens use the same `W` and `b`.</li>
  <li>The result has the shape (b, num_tokens, d_out). {{chk:L3}}</li>
  </ul></li>
<li><b>Linear never mixes two tokens.</b>
  <ul>
  <li>The output for a token depends on the input of that token only.</li>
  <li>The number of tokens does not appear in the parameters. The same layer works for 6 tokens and for 6,000 tokens. {{chk:L7}}</li>
  <li>So another step must carry information from token to token. In Listing 1 that step is attention. In Listing 2
  that step is the memory table S.</li>
  </ul></li>
<li><b>`bias=False` removes `b`.</b>
  <ul>
  <li>Each output number is then the weighted sum only.</li>
  <li>Example: `nn.Linear(10, 12, bias=False)` holds 12 × 10 = {{n}} weights and no other number. {{chk:L5}}</li>
  </ul></li>
</ol>

<h3>Why the layer has this name</h3>
<ul>
<li>In mathematics a function is linear when it keeps multiples and sums. Twice the input gives twice the output.
The output for the sum of two inputs is the sum of the two outputs.</li>
<li>The weighted sums of this layer have that property.</li>
<li>With a bias the exact word is “affine”. The PyTorch documentation says “affine linear transformation”.
{{ref:torch}} {{chk:L8}}</li>
</ul>

<h3>Every Linear layer of the two listings</h3>
<ul>
<li>Both listings send the same input `x` through several Linear layers. Each layer has its own weights. So each
layer gives a different vector for the same token: a query, a key, a value or a gate.</li>
<li>This is why every path in Figure 8 starts with a “Linear” box.</li>
<li>The last layer, `out_proj`, takes the result of the whole layer as its input. It is the “Linear” box at the top
of each diagram.</li>
</ul>
""", n=R["linear_param_count"]))
    out.append(_linear_table(C))
    out.append(C.t("""
<ul>
<li>“Weight table” gives rows × columns with the example sizes of this page. {{ref:checks}}</li>
<li>The upper diagram of Figure 8 also shows two “RMSNorm” boxes on the paths of Q and K. Listing 1 has no such step.</li>
</ul>
</section>
"""))
    return "".join(out)


def _gate_table(C):
    g = C.R["gate_example"]
    assert [round(v, 3) for v in g["sigmoid"]] == [0.982, 0.5, 0.018, 0.731]
    assert [round(v, 2) for v in g["context"]] == [0.8, -1.2, 0.5, 2.0] and g["gate"] == [4.0, 0.0, -4.0, 1.0]
    effect = ["kept almost whole", "halved", "almost removed", "reduced by about a quarter"]
    rows = []
    for i in range(4):
        fac = g["sigmoid"][i]
        bar = '<span class="track"><span class="bar" style="width:%.1f%%"></span></span>%s' % (fac * 100, fixed(fac, 3))
        rows.append([fixed(g["context"][i], 2), numtxt(g["gate"][i]), bar, fixed(g["product"][i], 3),
                     "%s: %.1f%% of the number stays" % (effect[i], fac * 100)])
    return C.table(["Number before the gate", "Raw gate value", "Factor: sigmoid(gate)",
                    "Number after the gate", "What the gate did"], rows, num_cols=(0, 1, 3), nowrap_cols=(2,))


def _sigmoid_table(C):
    t = C.R["act_table"]
    head = ["z"] + [numtxt(z) for z in t["z"]]
    row = ["sigmoid(z)"] + [fixed(v, 4) for v in t["sigmoid"]]
    return C.table(head, [row], num_cols=tuple(range(1, 10)))


def _forward_table_1(C):
    S = lambda line, var: C.shape(1, line, var, "tshape")
    rows = [
        ("33", "`b, num_tokens, _ = x.shape`", "Reads the sizes of `x`: `b` = 2 and `num_tokens` = 6.", "no tensor"),
        ("34, 39, 40", "`queries = self.W_query(x)` and the same for `keys` and `values`",
         "Three Linear layers. Each gives one vector of `d_out` numbers for each token.", S(34, "queries")),
        ("37", "`gate = self.W_gate(x)`", "A fourth Linear layer. It gives the raw gate values.", S(37, "gate")),
        ("42 to 44", "`keys = keys.view(b, num_tokens, self.num_heads, self.head_dim)`, the same for `values` and `queries`",
         "Cuts the 12 numbers of each token into 3 heads of 4 numbers. No number changes.", S(42, "keys")),
        ("46 to 48", "`keys = keys.transpose(1, 2)`, the same for `queries` and `values`",
         "Swaps dimension 1 (tokens) and dimension 2 (heads). Each head now has its own table with one row for each token.",
         S(46, "keys")),
        ("50", "`attn_scores = queries @ keys.transpose(2, 3)`",
         "For each head: one score for each pair of tokens. The score of the pair (t, s) is the sum of the products of "
         "the 4 query numbers of token t and the 4 key numbers of token s.", S(50, "attn_scores")),
        ("52 to 55", "`mask_bool = …` and `attn_scores.masked_fill_(…)`",
         "Replaces the score of every pair in which token s comes after token t by the lowest number that the data "
         "type can hold. The next step then gives these pairs the weight 0. So a token never reads a later token.",
         S(52, "mask_bool") + " for the mask"),
        ("57 to 59", "`attn_weights = torch.softmax(attn_scores / (self.head_dim ** 0.5), dim=-1)`",
         "Divides each score by the square root of `head_dim` (here 2). Softmax then turns each row of scores into "
         "positive weights that add up to 1.", S(57, "attn_weights")),
        ("60", "`attn_weights = self.dropout(attn_weights)`",
         "Dropout. It sets random weights to 0 during training. It changes nothing when the model is used.",
         "unchanged"),
        ("62", "`context = (attn_weights @ values).transpose(1, 2)`",
         "For each token: the weighted sum of the value vectors of this token and of the tokens before it. "
         "The transpose puts the token dimension before the head dimension again.", S(62, "context")),
        ("63", "`context = context.reshape(b, num_tokens, self.d_out)`",
         "Joins the 3 heads of each token into one vector of 12 numbers.", S(63, "context")),
        ("67", "`context = context * torch.sigmoid(gate)`",
         "The gate. Each number of the attention result is multiplied by its factor between 0 and 1.", S(67, "context")),
        ("69, 70", "`out = self.out_proj(context)` and `return out`",
         "The last Linear layer. It mixes the 12 numbers of each token. Its result is the output of the layer.",
         S(69, "out")),
    ]
    return C.table(["Line", "Code", "What the line does", "Shape of the result"],
                   [[a, C.t(b), C.t(c), d] for a, b, c, d in rows], cls="prose", nowrap_cols=(0,))


def explained_25(C):
    R = C.R
    assert R["ga_gate_changed"] == [False, False, False, True, False, False]
    assert R["ga_out_changed"] == [False, False, False, True, True, True]
    assert R["ga_attn_shape_n6"][-2:] == [6, 6] and R["ga_attn_shape_n12"][-2:] == [12, 12]
    t = R["act_table"]
    sig = dict(zip(t["z"], t["sigmoid"]))
    out = [C.t("""<section class="added" id="s25x">
<p class="addtag">Added explanation</p>
<h2>The code of Listing 1 explained: x, gate and sigmoid</h2>
<p>This section answers three questions about Listing 1. What is `x`? What is `gate`? What does the sigmoid operation
do? A table at the end lists every line of `forward()` with the shape of its result.</p>

<h3>What `x` is</h3>
<ul>
<li>`x` is the input of the layer. It holds one vector for each token (a token is a word or a part of a word that
the model handles as one unit).</li>
<li>Earlier parts of the model produce these vectors. The layer receives them at line 32, as the argument of
`forward()`.</li>
<li>`x` is a tensor with 3 dimensions. Its shape is (b, num_tokens, d_in).
  <ul>
  <li>Dimension 0 has the size `b`: the number of sequences (texts) that the layer handles in one call.</li>
  <li>Dimension 1 has the size `num_tokens`: the number of tokens in each sequence.</li>
  <li>Dimension 2 has the size `d_in`: the count of numbers in the vector of one token.</li>
  </ul></li>
<li>With the example sizes the shape is (2, 6, 10). That is 2 × 6 × 10 = 120 numbers. {{chk:G2}}</li>
<li>`x[0, 2]` is the vector of token 2 in sequence 0. It has 10 numbers. PyTorch counts from 0.</li>
<li>Line 33 reads the sizes from the tensor: `b, num_tokens, _ = x.shape`. The name `_` receives `d_in`. The code
does not use it. {{chk:N8}}</li>
<li>Figure 9 of the article draws the same input as the green table X. That table has n rows and d columns. Here n is
`num_tokens` and d is `d_in`. Figure 9 leaves out the dimension of the sequences.</li>
</ul>
""")]
    out.append(C.fig("fig-x", C.t(
        "`x` and `gate` with the example sizes. Each sheet is one sequence. Each row is one token. The Linear layer "
        "`W_gate` turns the 10 numbers of a token into 12 raw gate values."),
        take="x has one row of d_in numbers for each token. gate has one row of d_out numbers for each token."))
    out.append(C.t("""
<h3>What `gate` is</h3>
<ul>
<li>Line 37 computes it: `gate = self.W_gate(x)`. `W_gate` is a Linear layer with its own weights (line 18).</li>
<li>`gate` has the shape {{shape:1,37,gate}}. {{chk:G3}}</li>
<li>So each token has `d_out` gate values: one for each number of the attention result of that token.</li>
<li>The gate values of a token depend on the input vector of that token only. Other tokens have no effect on
them. {{chk:G7}}</li>
<li>At this point the values are raw. Each can be any number, below 0 or above 0.</li>
<li>The code does not use `gate` again until line 67. Lines 39 to 63 compute ordinary attention. They store its result
in `context`.</li>
</ul>
<h4>Line 67 applies the gate</h4>
""") + C.code(1, 67) + C.t("""
<ul>
<li>`context` is the result of attention. Its shape is {{shape:1,63,context}}. This is also the shape of
`gate`. {{chk:G6}}</li>
<li>`torch.sigmoid(gate)` turns each raw gate value into a factor between 0 and 1. {{chk:G9}}</li>
<li>`*` multiplies entry by entry. Each number of `context` is multiplied by the factor at the same position.</li>
<li>A factor close to 1 keeps the number. A factor close to 0 removes it.</li>
<li>The factor is never above 1 and never below 0. So this gate can move a number toward 0. It cannot move a number away from 0,
and it cannot change the sign of a number.</li>
<li>The gate does not change which tokens attention reads. It scales the result only. The article says the same:
gated attention modulates the output of attention.</li>
</ul>
<p>Example for four numbers of one token. Each row of the table is one number of `context` at line 67. The values
come from the check run. {{ref:checks}}</p>
""") + _gate_table(C) + C.t("""
<h3>What the sigmoid operation does</h3>
<div class="formula">sigmoid(z) = 1 / (1 + e<sup>−z</sup>)</div>
<ul>
<li>e is the constant 2.718… The input z can be any number. {{chk:A1}}</li>
<li>The result is always between 0 and 1. The reason: e<sup>−z</sup> is always above 0. So the divisor is always
above 1.</li>
<li>For z = 0 the result is 0.5. For z far above 0 the result is close to 1. For z far below 0 the result is close to 0.</li>
<li>A larger z always gives a larger result. {{chk:A7}}</li>
<li>The curve has a symmetry: sigmoid(−z) = 1 − sigmoid(z). Example: sigmoid(−4) = {{sm4}} and sigmoid(4) = {{s4}}.</li>
<li>`torch.sigmoid(gate)` applies the function to every number of the tensor alone. The shape stays the same.</li>
<li>In Figure 8 the circle with the letter σ stands for this function.</li>
</ul>
<p><b>Why this function fits a gate.</b></p>
<ul>
<li>A factor of 1 keeps a number as it is. A factor of 0 removes it. A factor between them keeps a share of it.</li>
<li>The Linear layer `W_gate` can give any number. Sigmoid turns that number into such a factor.</li>
</ul>
""", sm4=fixed(sig[-4.0], 3), s4=fixed(sig[4.0], 3)))
    out.append(C.fig("fig-sigmoid", C.t(
        "The sigmoid function for inputs from −6 to 6. The labelled points are the values at z = −4, −2, 0, 2 and 4. "
        "Move the pointer over the plot to read other values. With the keyboard: move the focus to the plot, then use "
        "the left and right arrow keys."),
        take="Any input becomes a number between 0 and 1."))
    out.append(_sigmoid_table(C))
    out.append(C.t("""
<h3>All lines of `forward()` in Listing 1</h3>
<p>The shapes use the example sizes. Each shape comes from the recorded run. {{chk:G1,G4,G5}}</p>
""") + _forward_table_1(C) + C.t("""
<ul>
<li>Lines 50 to 62 are the only lines of Listing 1 that mix tokens. A change of the input of token 3 changes the
output of tokens 3, 4 and 5. It does not change the output of tokens 0, 1 and 2. {{chk:G8}}</li>
<li>After line 57 each row of the weights adds up to 1. The weights for later tokens are 0. {{chk:G11,G12}}</li>
<li>The table of weights has `num_tokens` × `num_tokens` entries for each head. For 6 tokens that is 6 × 6 = 36
entries. For 12 tokens that is 12 × 12 = 144 entries. {{chk:G10}}</li>
<li>Twice as many tokens need four times as many entries. This is what the article means by “scales quadratically”.</li>
</ul>
</section>
"""))
    return "".join(out)
