"""Added text: forward() of Listing 2 (Gated DeltaNet), line by line."""
from pagelib import fixed, shape_names, shape_txt, vec


def _blk(C, title, code, body):
    return '<div class="lb"><h4>%s</h4>%s%s</div>' % (C.t(title), code, C.t(body, torch=C.R["torch"].split("+")[0]))


def _holds_table(C):
    p = C.R["gd_params"]
    assert p["dt_bias"] == [3] and p["A_log"] == [3] and p["norm.weight"] == [4]
    rows = [
        ("15 to 17", "`d_out`, `num_heads`, `head_dim`",
         "Three sizes. `head_dim` is `d_out` divided by `num_heads`: 12 / 3 = 4."),
        ("19 to 21, 24, 25, 29, 40", "seven Linear layers",
         'Learned layers. <a href="#linear">The Linear section</a> lists them.'),
        ("30", "`dt_bias`", "One learned number for each head (3 numbers). Each starts at 1. `nn.Parameter` marks a "
                            "tensor as a learned part of the layer."),
        ("31", "`A_log`", "One learned number for each head (3 numbers). Each starts at 0."),
        ("37", "`norm`", "The layer `nn.RMSNorm(head_dim)`. It holds 4 learned weights. Each starts at 1."),
        ("41", "`dropout`", "The layer `nn.Dropout`. It has no learned numbers."),
    ]
    return C.table(["Lines", "Name", "What it is"], [[a, C.t(b), C.t(c)] for a, b, c in rows])


def _shapes_table(C):
    sh = C.R["gd_shapes"]
    rows = []
    for line in sorted(sh, key=int):
        for var, s in sh[line].items():
            if isinstance(s, list) and all(isinstance(v, int) for v in s):
                rows.append([line, "<code>%s</code>" % var, '<span class="shp">%s</span>' % shape_names(s),
                             '<span class="shp">%s</span>' % shape_txt(s)])
    assert len(rows) >= 30, len(rows)
    return C.table(["After line", "Variable", "Shape in names", "Shape with the example sizes"], rows, num_cols=(0,))


def forward_section(C):
    R = C.R
    n = R["note"]
    vd = R["viewdemo"]
    assert vd["index_shape"] == [1, 2, 2] and vd["keep_shape"] == [1, 2, 1, 2]
    assert n["k_unsq_shape"] == [3, 1] and n["d_unsq_shape"] == [1, 3]
    assert abs(R["keep_at_zero"] - 0.2689) < 1e-4
    out = [C.t("""<section class="added" id="fwd">
<p class="addtag">Added explanation</p>
<h2>The code of Listing 2 explained: forward() line by line</h2>
<ul>
<li>This section explains every line of `forward()` in <a href="#listing2">Listing 2</a>, from line 43 to line 107.</li>
<li>Part 1 explains the PyTorch notation that these lines use. It answers what `keys[:, :, t]` means and what
`unsqueeze(-1)` means.</li>
<li>Part 2 explains the lines in order.</li>
<li>The explanations use the code without line 67, the defect. <a href="#line67">The note under Listing 2</a>
explains that line.</li>
<li>All shapes come from the recorded run with the example sizes. {{chk:D3,D6}}</li>
</ul>

<h3 id="notation">Part 1: the PyTorch notation in these lines</h3>

<h4>Shapes and dimension numbers</h4>
<ul>
<li>A tensor is a block of numbers. Its shape lists the size of each dimension.</li>
<li>Example: at line 81 `keys` has the shape (b, num_heads, num_tokens, head_dim). With the example sizes that is
(2, 3, 6, 4).</li>
<li>PyTorch numbers the dimensions from the left and starts at 0. For `keys`: dimension 0 is the sequence, dimension 1
is the head, dimension 2 is the token, dimension 3 is the number inside the head.</li>
<li>Negative numbers count from the right. Dimension −1 is the last one. Dimension −2 is the one before the last.</li>
</ul>

<h4>`.view(...)`: the same numbers in new groups</h4>
<ul>
<li>`x.view(new shape)` returns the same numbers in the same order with another shape. No number moves, and no
number changes. {{chk:D17}}</li>
<li>Line 57 uses it to cut the `d_out` numbers of each token into `num_heads` groups of `head_dim` numbers.
{{chk:D15}}</li>
<li>A size of −1 means: PyTorch computes this size from the count of the numbers. Line 51 uses `view(1, 1, -1)`.</li>
</ul>

<h4>`.transpose(1, 2)`: swap two dimensions</h4>
<ul>
<li>`x.transpose(1, 2)` swaps dimension 1 and dimension 2. The entry [i, h, t, j] of the result is the entry
[i, t, h, j] of the input. {{chk:D16}}</li>
<li>Lines 63 to 66 use it to put the heads before the tokens.</li>
</ul>

<h4 id="idx">What `keys[:, :, t]` means</h4>
<ul>
<li>Square brackets select a part of a tensor. They hold one entry for each dimension, from left to right.</li>
<li>A colon `:` means: keep this dimension whole.</li>
<li>A number means: take only the entry with this index. That dimension then disappears from the shape.</li>
<li>`keys` has the dimensions (sequence, head, token, number). So `keys[:, :, t]` means: every sequence, every head,
token `t` only.</li>
<li>The brackets have no entry for the last dimension. PyTorch then keeps it whole.</li>
<li>The result holds the key vector of token `t` for every sequence and every head. Its shape is
(b, num_heads, head_dim) = (2, 3, 4). {{chk:D19,N5}}</li>
<li>`t` is the counter of the loop at line 80. So each pass of the loop takes the next token.</li>
<li>A range keeps the dimension. In the example of {{fig:fig-view}}, `keys[:, :, 1:2]` has the shape {{keep}}: the
token dimension stays, with the size 1. {{chk:N6b}}</li>
</ul>
""", keep=shape_txt(vd["keep_shape"]))]
    out.append(C.fig("fig-view", C.t(
        "A small example with 1 sequence, 3 tokens, 2 heads and 2 numbers for each head. Step 2 is `view`. Step 3 is "
        "`transpose`. Step 4 is the index `[:, :, 1]`. {{chk:N6}}"),
        take="keys[:, :, 1] takes token 1 from every head. The result has no token dimension."))
    out.append(C.t("""
<h4 id="unsq">What `unsqueeze(-1)` means</h4>
<ul>
<li>`x.unsqueeze(d)` inserts a new dimension of size 1 at position `d`. No number changes. {{ref:torch}}</li>
<li>`unsqueeze(-1)` inserts it at the end. The shape (3,) becomes (3, 1). A row of 3 numbers becomes a column of
3 numbers. {{chk:N1}}</li>
<li>`unsqueeze(-2)` inserts it before the last dimension. The shape (3,) becomes (1, 3). {{chk:N10}}</li>
<li>In Listing 2: `k_t` has the shape (b, num_heads, head_dim) = (2, 3, 4). So `k_t.unsqueeze(-1)` has the shape
(2, 3, 4, 1). `delta.unsqueeze(-2)` has the shape (2, 3, 1, 4).</li>
</ul>
<p><b>Why the code needs it: broadcasting.</b></p>
<ul>
<li>`*` multiplies two tensors entry by entry. For that the two shapes must fit.</li>
<li>PyTorch compares the two shapes from the right. Two sizes fit when they are equal or when one of them is 1.</li>
<li>PyTorch repeats a dimension of size 1 until it has the size of the other tensor. This rule has the name
broadcasting. {{chk:N7}}</li>
<li>So the place of the size 1 decides in which direction a vector is repeated:
  <ul>
  <li>`S * k.unsqueeze(-1)`: the column is repeated across the columns of S. Row i of S is multiplied by k[i].
  {{chk:N1}}</li>
  <li>`S * k` without `unsqueeze`: PyTorch matches k with the last dimension. Column j of S is multiplied by k[j]. That is
  another result. {{chk:N3}}</li>
  <li>`k.unsqueeze(-1) * delta.unsqueeze(-2)`: a column of shape (3, 1) times a row of shape (1, 3) gives a table of
  shape (3, 3). The entry [i][j] is k[i] × delta[j]. {{chk:N4}}</li>
  </ul></li>
</ul>

<h4>`.sum(dim=-2)`: add along one dimension</h4>
<ul>
<li>`x.sum(dim=d)` adds the numbers along dimension `d`. That dimension disappears from the shape.</li>
<li>In a table, dimension −2 counts the rows. So `sum(dim=-2)` adds all rows into one row. {{chk:N2}}</li>
<li>With `keepdim=True` the dimension stays, with the size 1. Line 6 uses this. {{chk:N11}}</li>
</ul>
"""))
    out.append(C.fig("fig-unsq", C.t(
        "A table S of 3 × 3 numbers, a vector k = {{k}} and a vector delta = {{d}}. Steps 2 and 3 together are the "
        "arithmetic of lines 88 and 91. Step 5 is the arithmetic of line 90. Step 4 shows the result without "
        "`unsqueeze`, for comparison.", k=vec(n["k"]), d=vec(n["delta"])),
        take="unsqueeze(-1) turns a vector into a column, so the multiplication scales the rows of the table."))

    # ---------------------------------------------------------------- part 2
    out.append(C.t("""
<h3 id="lines">Part 2: the lines of `forward()` in order</h3>
<p>The layer object `self` holds these parts. Lines 9 to 41 of Listing 2 create them.</p>
""") + _holds_table(C))

    B = []
    B.append(_blk(C, "Line 43: the function and its input", C.code(2, 43), """
<ul>
<li>`forward()` computes the output of the layer. PyTorch runs it when the layer is called: `layer(x)` runs
`layer.forward(x)`.</li>
<li>`self` is the layer object with the parts of the table above.</li>
<li>`x` is the input: one vector for each token, as in Listing 1. Its shape is (b, num_tokens, d_in) = (2, 6, 10).</li>
</ul>"""))
    B.append(_blk(C, "Line 44: read the sizes", C.code(2, 44), """
<ul>
<li>The line reads the three sizes of `x`. Here `b` = 2 and `num_tokens` = 6.</li>
<li>The name `_` receives `d_in` = 10. The code does not use it. {{chk:N8}}</li>
</ul>"""))
    B.append(_blk(C, "Lines 45 to 47: query, key and value of every token", C.code(2, 45, 47), """
<ul>
<li>Three Linear layers. Each gives one vector of `d_out` numbers for each token.</li>
<li>Shape of `queries`, `keys` and `values`: {{shape:2,45,queries}}.</li>
<li>Each result depends on the input of its own token only. {{chk:D36}}</li>
<li>At this point the three tensors differ only in the weights that made them. The later lines give them their roles.</li>
</ul>"""))
    B.append(_blk(C, "Line 50: the update gate β", C.code(2, 50), """
<ul>
<li>`self.W_beta(x)` is a Linear layer. Its result can be any number.</li>
<li>`torch.sigmoid` turns each number into a number between 0 and 1.</li>
<li>`beta` is the update gate β. Its shape is {{shape:2,50,beta}}.</li>
<li>So each token has one β for each of its `d_out` numbers. After line 60 that is one β for each head and for each
of the `head_dim` numbers of the value.</li>
<li>In the example run β lay between 0.148 and 0.822. {{chk:D11}}</li>
</ul>"""))
    B.append(_blk(C, "Lines 51 to 53: the decay gate, as a logarithm", C.code(2, 51, 53), """
<p>Read the statement from the inside to the outside:</p>
<ol>
<li>`self.W_alpha(x)` is a Linear layer from `d_in` to `num_heads` numbers. It gives one number for each token and
each head. Its shape is (b, num_tokens, num_heads) = (2, 6, 3). {{chk:D34}}</li>
<li>`+ self.dt_bias` adds one learned number for each head. It starts at 1 (line 30).</li>
<li>`F.softplus(...)` turns each number into a number above 0.</li>
<li>`self.A_log.exp()` is e to the power of `A_log`. `A_log` holds one learned number for each head. It starts at 0
(line 31). So the result starts at 1.</li>
<li>`.view(1, 1, -1)` changes the shape of that result from (num_heads,) to (1, 1, num_heads). PyTorch then matches it with
the head dimension of the other factor.</li>
<li>The minus sign in front makes the product negative.</li>
</ol>
<ul>
<li>`alpha` has the shape {{shape:2,51,alpha}}: one number for each token and each head.</li>
<li>`alpha` is always below 0. {{chk:D12}}</li>
<li>`alpha` is not the decay gate α itself. It is the logarithm of α. Line 87 computes `a_t.exp()`. That is
α = e<sup>alpha</sup>.</li>
<li>`alpha` is below 0. So α lies between 0 and 1. A more negative `alpha` gives a smaller α. The table then keeps
less of its old content.</li>
<li>In the example run α lay between 0.124 and 0.516. {{chk:D12}}</li>
<li>With the start value `A_log` = 0 the formula is simpler: α = 1 − sigmoid(W_alpha(x) + dt_bias). {{chk:D13,A6}}</li>
<li>Example: when `W_alpha(x)` is 0, `alpha` is −1.3133 and α is {{keep}}. At such a token the memory keeps 26.9% of
each number. {{chk:D14}}</li>
<li>The comment at lines 27 and 28 names the three learned parts of this gate. The exact formula is the statement in
lines 51 to 53.</li>
<li>A later version of this code in the repository of the author names the variable `alpha_log`. {{ref:repo}}</li>
</ul>""".replace("{{keep}}", fixed(R["keep_at_zero"], 4))))
    B.append(_blk(C, "Line 54: the raw output gate", C.code(2, 54), """
<ul>
<li>A Linear layer gives the raw values of the output gate. Shape: {{shape:2,54,gate}}.</li>
<li>The line applies no function. SiLU follows at line 101.</li>
</ul>"""))
    B.append(_blk(C, "Lines 57 to 61: cut every vector into heads", C.code(2, 57, 61), """
<ul>
<li>Each line cuts the `d_out` = 12 numbers of each token into `num_heads` = 3 groups of `head_dim` = 4 numbers.
Each group belongs to one head. {{chk:D15}}</li>
<li>No number changes. The shape changes from (2, 6, 12) to {{nshape:2,57,keys}}.</li>
<li>The five tensors `keys`, `values`, `queries`, `beta` and `gate` now have the shape {{sshape:2,57,keys}}.</li>
<li>`alpha` needs no such line. It already has one number for each head.</li>
</ul>"""))
    B.append(_blk(C, "Lines 63 to 66: put the heads before the tokens", C.code(2, 63, 66), """
<ul>
<li>Each line swaps dimension 1 (tokens) and dimension 2 (heads). {{chk:D16}}</li>
<li>The shape changes from {{nshape:2,57,keys}} to {{nshape:2,63,keys}}. In names: {{sshape:2,63,keys}}.</li>
<li>The loop of line 80 is the reason. With the heads in front, `keys[:, :, t]` selects token `t` of every head.</li>
<li>`transpose` copies no number. It changes only the order in which PyTorch reads the indexes. {{chk:D17}}</li>
</ul>"""))
    B.append(_blk(C, "Line 67: the defect", C.code(2, 67, bad=(67,)), """
<ul>
<li>This line gives `gate` the shape (b, num_heads, num_tokens, head_dim). Line 101 needs the shape
(b, num_tokens, num_heads, head_dim).</li>
<li><a href="#line67">The note under Listing 2</a> has the details. The rest of this section uses the code without
this line.</li>
</ul>"""))
    B.append(_blk(C, "Lines 71 and 72: give the queries and the keys a fixed length",
                  C.code(2, 5, 6) + C.code(2, 71, 72), """
<ul>
<li>`l2norm` (lines 5 and 6) divides a vector by its length. The length of a vector is the square root of the sum of
its squares. Example: [3, 4] has the length 5. It becomes [0.6, 0.8]. {{chk:D35}}</li>
<li>Line 6 does this in four steps:
  <ul>
  <li>`(x * x).sum(dim=dim, keepdim=True)` is the sum of the squares along the last dimension. `keepdim=True` keeps
  that dimension with the size 1. The result then fits `x` in the multiplication. {{chk:N11}}</li>
  <li>`+ eps` adds 0.000001. This avoids a division by 0 for a vector of zeros. {{chk:D41}}</li>
  <li>`torch.rsqrt` gives 1 divided by the square root. {{ref:torch}}</li>
  <li>`x * ...` multiplies each number of the vector by that factor.</li>
  </ul></li>
<li>After line 72 every key vector has the length 1. {{chk:D18}}</li>
<li>Line 71 does the same for the queries. It then divides them by the square root of `head_dim`. `** 0.5` is the
square root. {{chk:N9}} With `head_dim` = 4 every query vector has the length 0.5. {{chk:D18}}</li>
<li>The shapes stay the same: {{nshape:2,71,queries}}.</li>
<li>Why the key gets the length 1: the write of line 90 then moves the recall by exactly the share β of the error.
The block for line 90 shows this.</li>
</ul>"""))
    B.append(_blk(C, "Line 75: the memory starts with zeros", C.code(2, 75), """
<ul>
<li>`S` is the memory. For each sequence and each head it holds a table of `head_dim` × `head_dim` numbers.</li>
<li>Its shape is {{shape:2,75,S}}.</li>
<li>All numbers start at 0. The memory holds no information before the first token.</li>
<li>`x.new_zeros(...)` makes a tensor of zeros with the data type of `x`, on the device of `x` (the processor or the
graphics card that holds the tensor). {{chk:D33}}</li>
<li>The shape of `S` does not contain `num_tokens`. It is the same for 6 tokens and for 12 tokens. {{chk:D10}}</li>
</ul>"""))
    B.append(_blk(C, "Lines 77 and 80: the list of outputs and the loop over the tokens",
                  C.code(2, 77) + C.code(2, 80), """
<ul>
<li>`outs` is an empty Python list. It collects one output for each token.</li>
<li>The loop runs lines 81 to 93 one time for each token: `t` = 0, 1, 2 and so on. With 6 tokens it makes
6 passes. {{chk:D5}}</li>
<li>The order matters. Token `t` works with the memory that the tokens before it have left.</li>
<li>Every pass works with tensors of the same shapes. {{chk:D4}}</li>
</ul>"""))
    B.append(_blk(C, "Lines 81 to 84: take the vectors of token t", C.code(2, 81, 84), """
<ul>
<li>Each line selects every sequence, every head, token `t` only. <a href="#idx">Part 1</a> explains the notation.</li>
<li>`k_t`, `q_t`, `v_t` and `b_t` have the shape {{shape:2,81,k_t}}. {{chk:D19}}</li>
<li>So each head now has four vectors of 4 numbers for this token: its key, its query, its value and its update gate.</li>
</ul>"""))
    B.append(_blk(C, "Line 85: take the decay value of token t", C.code(2, 85), """
<ul>
<li>`alpha` has the shape (b, num_tokens, num_heads). Lines 57 to 66 did not change it. So the token dimension is
dimension 1, and one colon is enough.</li>
<li>`alpha[:, t]` has the shape (b, num_heads) = (2, 3): one number for each head.</li>
<li>Each `unsqueeze(-1)` adds a dimension of size 1 at the end: (2, 3) becomes (2, 3, 1), then
{{nshape:2,85,a_t}}. {{chk:D20}}</li>
<li>`a_t` now fits the memory `S` of shape (2, 3, 4, 4). PyTorch repeats the one number of each head over the whole
4 × 4 table of that head.</li>
</ul>"""))
    B.append(_blk(C, "Line 87: decay", C.code(2, 87), """
<ul>
<li>`a_t.exp()` is the decay gate α of this token: one number between 0 and 1 for each head.</li>
<li>The line multiplies all 16 numbers of the table of a head by that one number. {{chk:D21}}</li>
<li>α = 1 keeps the table. α = 0 clears it. A value between them reduces the old content at every token.</li>
<li>The shape of `S` stays {{nshape:2,87,S}}.</li>
<li>{{fig:fig-step}} shows this line with numbers (step 1).</li>
</ul>"""))
    B.append(_blk(C, "Line 88: recall", C.code(2, 88), """
<ul>
<li>`k_t.unsqueeze(-1)` has the shape (2, 3, 4, 1): one column for each head.</li>
<li>`S * k_t.unsqueeze(-1)` multiplies row i of each table by k[i].</li>
<li>`.sum(dim=-2)` adds the rows.</li>
</ul>
<p>With `head_dim` = 4 the line computes this for each j from 0 to 3: {{chk:D22}}</p>
<div class="formula">kv_mem[j] = S[0][j] × k[0] + S[1][j] × k[1] + S[2][j] × k[2] + S[3][j] × k[3]</div>
<ul>
<li>Meaning: `kv_mem` is what the memory returns for the key of this token. This page calls it the recall.</li>
<li>Its shape is {{shape:2,88,kv_mem}}.</li>
<li>{{fig:fig-step}} shows this line with numbers (step 2a).</li>
</ul>"""))
    B.append(_blk(C, "Line 89: the error, scaled by β", C.code(2, 89), """
<ul>
<li>`v_t - kv_mem` is the error. It is the value that the memory should return for this key, minus the value that the
memory returns now.</li>
<li>`* b_t` multiplies the error by the update gate β, entry by entry.</li>
<li>The shape of `delta` is {{shape:2,89,delta}}.</li>
<li>This difference is the “delta” in the name of the layer.</li>
<li>{{fig:fig-step}} shows this line with numbers (step 2b).</li>
</ul>"""))
    B.append(_blk(C, "Line 90: write", C.code(2, 90), """
<ul>
<li>`k_t.unsqueeze(-1)` has the shape (2, 3, 4, 1). `delta.unsqueeze(-2)` has the shape (2, 3, 1, 4).</li>
<li>Their product has the shape (2, 3, 4, 4). Its entry [i][j] is k[i] × delta[j]. {{chk:D23}}</li>
<li>The line adds this table to `S`. So row i of the memory receives k[i] × delta.</li>
<li>The effect: for this key the memory now returns (1 − β) × old recall + β × value. {{chk:D24}} This holds for a key
of the length 1. Line 72 gives every key that length.
  <ul>
  <li>With β = 1 the memory now returns the value exactly.</li>
  <li>With β = 0 nothing changes.</li>
  </ul></li>
<li>A key at a right angle to `k_t` gets the same recall as before. The write does not change it. {{chk:D25}}</li>
<li>The shape of `S` stays {{nshape:2,90,S}}.</li>
<li>{{fig:fig-step}} shows this line with numbers (step 2c).</li>
</ul>"""))
    B.append(_blk(C, "Line 91: read", C.code(2, 91), """
<ul>
<li>The same arithmetic as line 88, with the query in place of the key. {{chk:D26}}</li>
</ul>
<div class="formula">y_t[j] = S[0][j] × q[0] + S[1][j] × q[1] + S[2][j] × q[2] + S[3][j] × q[3]</div>
<ul>
<li>`y_t` is what the memory returns for the query of this token. Its shape is {{shape:2,91,y_t}}.</li>
<li>The read comes after the write. So a token can read the value that it wrote itself. {{chk:T11}}</li>
<li>{{fig:fig-step}} shows this line with numbers (step 3).</li>
</ul>"""))
    B.append(_blk(C, "Line 93: keep the output of this token", C.code(2, 93), """
<ul>
<li>The line adds `y_t` to the list. After the loop the list holds `num_tokens` tensors of the shape
(b, num_heads, head_dim).</li>
<li>No line resets `S`. The next pass starts with the table that this pass leaves.</li>
</ul>"""))
    B.append(_blk(C, "Lines 95 and 96: one tensor from the list", C.code(2, 95, 96), """
<ul>
<li>`torch.stack(outs, dim=2)` joins the 6 tensors of the list along a new dimension at position 2. The result has
the shape (b, num_heads, num_tokens, head_dim) = (2, 3, 6, 4). {{chk:D27}}</li>
<li>`.transpose(1, 2)` puts the tokens before the heads again: {{shape:2,95,context}}.</li>
<li>`.contiguous()` makes a copy that stores the numbers in the new order. `view` can only regroup numbers that are
stored in the order of the shape. On the transposed tensor itself `view(b, num_tokens, d_out)` fails. {{chk:D28}}</li>
<li>In the check run the listing gave the same output with `.contiguous()` removed. Line 100 (RMSNorm) returned a
tensor that is stored in order, and line 104 then worked. {{chk:D39}} The check covers PyTorch {{torch}} only.</li>
<li>Line 96 changes nothing. The tensor already has that shape. {{chk:D7}}</li>
</ul>"""))
    B.append(_blk(C, "Line 100: RMSNorm", C.code(2, 100), """
<ul>
<li>`self.norm` is the layer `nn.RMSNorm(head_dim)` of line 37. It works on the last dimension: the 4 numbers of one
head of one token.</li>
<li>It divides these 4 numbers by the square root of the mean of their squares. It then multiplies each number by
a learned weight. The 4 weights start at 1. {{chk:D29}}</li>
<li>With the start weights the result has a root mean square of 1 (the square root of the mean of the squares)
for every head and token. {{chk:D37}}</li>
<li>So the size of the output no longer depends on how large the numbers of the table are.</li>
<li>The shape stays {{nshape:2,100,context}}.</li>
</ul>"""))
    B.append(_blk(C, "Line 101: the output gate", C.code(2, 101), """
<ul>
<li>`gate` holds the raw values of line 54. After line 61 its shape is (2, 6, 3, 4), the shape of `context`.</li>
<li>`F.silu(gate)` is gate × sigmoid(gate). {{chk:A2}}</li>
<li>The line multiplies each number of `context` by its gate value, entry by entry.</li>
<li>The sigmoid gate of Listing 1 lies between 0 and 1. The SiLU gate has no upper limit. It can also be below 0,
down to −0.278. {{chk:A4}}</li>
<li>So this gate can move a number toward 0, move it away from 0, or change its sign. In the example run the gate values lay between
−0.275 and 1.553. {{chk:D38}}</li>
<li>The shape stays {{nshape:2,101,context}}.</li>
</ul>"""))
    B.append(_blk(C, "Line 104: join the heads", C.code(2, 104), """
<ul>
<li>The line joins the 3 heads of each token into one vector of 12 numbers. {{chk:D30}}</li>
<li>The shape becomes {{shape:2,104,context}}. This is the reverse of lines 57 to 61.</li>
</ul>"""))
    B.append(_blk(C, "Line 105: Dropout", C.code(2, 105), """
<ul>
<li>During training Dropout sets a random share of the numbers to 0. It multiplies the other numbers by a fixed
factor. With a share of 0.5 that factor is 2. {{chk:D32}}</li>
<li>When the model is used, Dropout changes nothing. {{chk:D31}}</li>
</ul>"""))
    B.append(_blk(C, "Lines 106 and 107: the last Linear layer", C.code(2, 106, 107), """
<ul>
<li>`out_proj` is a Linear layer from `d_out` to `d_out` numbers. Until this line the code computes each head separately. This
layer mixes the numbers of all heads of a token.</li>
<li>The shape of `out` is {{shape:2,106,out}}: one vector of `d_out` numbers for each token.</li>
<li>`return out` gives this tensor to the caller. It is the output of the layer.</li>
</ul>"""))
    out.append("".join(B))

    out.append(C.t("""
<h3 id="allshapes">All shapes of `forward()` in one table</h3>
<p>The table lists each tensor after the line that sets it. Lines 81 to 91 run once for each token. Their shapes are
the same in every pass. {{chk:D4,D6}}</p>
""") + _shapes_table(C))
    out.append(C.t("""
<details><summary>How Listing 2 differs from the official Qwen3-Next code</summary>
<ul>
<li>The official code sends the query, the key and the value through a convolution and SiLU before the memory step.
Listing 2 leaves this out. The article says so. {{ref:official}}</li>
<li>In the official code the update gate β is one number for each head. In Listing 2 it is one number for each head
and for each of the `head_dim` numbers of the value (lines 50 and 60). {{ref:official}}</li>
<li>The official code applies the output gate inside its normalisation layer. The arithmetic is the same as in
lines 100 and 101: first the normalisation, then the multiplication by SiLU(gate). {{ref:official}}</li>
<li>The official code starts `A_log` with the logarithm of a random number between 0 and 16. Listing 2 starts it
with 0 (line 31). {{ref:official}}</li>
<li>The loop of the official code has the same five statements as lines 87 to 91 of Listing 2. {{ref:official}}</li>
</ul>
</details>
</section>
"""))
    return "".join(out)
