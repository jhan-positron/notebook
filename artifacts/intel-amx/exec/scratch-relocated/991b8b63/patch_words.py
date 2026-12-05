"""One-off wording patch (plain-English self-check fixes). Each old text must occur exactly once."""
import io
import os

HERE = "/home/jhan/workspace/ai-runs/gated-deltanet-page"
P = {}

P["gen_page.py"] = [
    ("each token shrinks a small table of numbers, corrects the table with two",
     "each token reduces the numbers of a small table, corrects the table with two"),
]

P["pagelib.py"] = [
    ("The heads work side by side and do not see each other until the last Linear layer.",
     "The code computes the heads separately. The last Linear layer is the first step that combines them."),
    ("one building block of the model. It takes a tensor and returns a tensor.",
     "one part of the model. It takes a tensor and returns a tensor."),
]

P["text_25.py"] = [
    ("So this gate can shrink a number. It cannot enlarge a number,\nand it cannot change the sign of a number.",
     "So this gate can move a number toward 0. It cannot move a number away from 0,\nand it cannot change the sign of a number."),
]

P["text_26.py"] = [
    ("All numbers of the table shrink by the same factor.",
     "All numbers of the table are multiplied by the same factor between 0 and 1."),
    ("The token asks the table what it returns for the key of the token. It compares the answer with\n  its value.",
     "The token reads the table with its key. It compares the result with\n  its value."),
    ("The token asks the table with its query. The answer is the output of the token.",
     "The token reads the table with its query. The result is the output of the token."),
    ("<li>The key says where in the table the value goes: which rows receive it.</li>",
     "<li>The key decides which rows of the table receive the value.</li>"),
    ("<li>The value says what the table should return for this key.</li>",
     "<li>The value is what the table should return for this key.</li>"),
    ("<li>The query says where the token reads: which rows it reads.</li>",
     "<li>The query decides which rows of the table the token reads.</li>"),
    ("The blue arrow on the right says that the table stays.",
     "The blue arrow on the right shows that the table stays."),
    ("Below the panel the answer of the read step passes three more steps: RMSNorm (a layer that brings the 4 numbers of\neach head to a common size)",
     "Below the panel the result of the read step passes three more steps: RMSNorm (a layer that scales the 4 numbers of\neach head to a standard size)"),
    ("<p>The table below says where each part of Figure 8 is in Figure D and in Listing 2.</p>",
     "<p>The table below lists where each part of Figure 8 is in Figure D and in Listing 2.</p>"),
    ('"one output and hands the table on."', '"one output and passes the table to the next token."'),
    ("<li>The price: the table S has a fixed size. It cannot hold every detail of a long text. The article calls this the\nmemory bottleneck.</li>",
     "<li>The disadvantage: the table S has a fixed size. It cannot hold every detail of a long text. All information from\nearlier tokens must pass through this one table. The article calls this the “memory (S) bottleneck”.</li>"),
    ("The example sets the keys, values, queries and gates by hand. The numbers are then easy to follow.",
     "The keys, values, queries and gates of the example are chosen numbers. The numbers are then easy to follow."),
    ("The table is empty, so the error is the whole value.",
     "The table holds only zeros. So the error is the whole value."),
    ("<li>So a token can read what it has just written. The read comes after the write.</li>",
     "<li>The read comes after the write. So a token can read the value that it wrote itself.</li>"),
    ("<li>The token wants [8, 8, 8, 8]. The error is [7, 6, 5, 4].",
     "<li>The value of token 2 is [8, 8, 8, 8]. The error is [7, 6, 5, 4]."),
    ("That is the middle between the old answer and the wanted value.",
     "That is the middle between the old recall and the value of token 2."),
    ("A value between them lets old content shrink at every token.</li>\n  <li>β = 1 replaces the old answer by the new value. β = 0 writes nothing. A value between them moves the answer\n  a part of the way.",
     "A value between them reduces the old content at every token.</li>\n  <li>β = 1 replaces the old recall by the new value. β = 0 writes nothing. A value between them moves the recall\n  a part of the way toward the new value."),
    ("Values stored\n  under them do not disturb each other.", "Values stored\n  under them do not change each other."),
    ("It spreads its value over several rows.", "It writes its value into several rows."),
    ("It can also enlarge a number, and it can change the sign of\n  a number.",
     "It can also move a number away from 0, and it can change the sign of\n  a number."),
]

P["text_fwd.py"] = [
    ("<li>Part 2 goes through the lines in order.</li>", "<li>Part 2 explains the lines in order.</li>"),
    ("into `num_heads` groups of `head_dim` neighbours.\n{{chk:D15}}", "into `num_heads` groups of `head_dim` numbers.\n{{chk:D15}}"),
    ("PyTorch works out this size from the count of the numbers.", "PyTorch computes this size from the count of the numbers."),
    ("<h4>`.transpose(1, 2)`: two dimensions trade places</h4>", "<h4>`.transpose(1, 2)`: swap two dimensions</h4>"),
    ("takes token 1 from every head. The token dimension is then gone.",
     "takes token 1 from every head. The result has no token dimension."),
    ("`S * k` without `unsqueeze`: k lines up with the last dimension.",
     "`S * k` without `unsqueeze`: PyTorch matches k with the last dimension."),
    ("It then lines up with\nthe head dimension of the other factor.", "PyTorch then matches it with\nthe head dimension of the other factor."),
    ("<li>`alpha` is below 0, so α lies between 0 and 1. A more negative `alpha` gives a smaller α. The memory then forgets\nfaster.</li>",
     "<li>`alpha` is below 0. So α lies between 0 and 1. A more negative `alpha` gives a smaller α. The table then keeps\nless of its old content.</li>"),
    ("into `num_heads` = 3 groups of `head_dim` = 4 neighbours.", "into `num_heads` = 3 groups of `head_dim` = 4 numbers."),
    ("the write of line 90 then moves the answer of the memory by exactly the share β.",
     "the write of line 90 then moves the recall by exactly the share β of the error."),
    ('"Line 75: the empty memory"', '"Line 75: the memory starts with zeros"'),
    ("All numbers start at 0. The memory is empty before the first token.",
     "All numbers start at 0. The memory holds no information before the first token."),
    ("A value between them lets old content shrink at every token.", "A value between them reduces the old content at every token."),
    ("It is the value that the token wants the memory to return, minus the value that the\nmemory returns now.",
     "It is the value that the memory should return for this key, minus the value that the\nmemory returns now."),
    ("(1 − β) × old answer + β × value. {{chk:D24}} This holds because\nthe key has the length 1 (line 72).",
     "(1 − β) × old recall + β × value. {{chk:D24}} This holds for a key\nof the length 1. Line 72 gives every key that length."),
    ("gets the same answer as before. The write does not disturb it.", "gets the same recall as before. The write does not change it."),
    ("`y_t` is the answer of the memory to the query of this token.", "`y_t` is what the memory returns for the query of this token."),
    ("So a token can read what it has just written.", "So a token can read the value that it wrote itself."),
    ("`.contiguous()` copies the numbers in memory into the new order.", "`.contiguous()` makes a copy that stores the numbers in the new order."),
    ("So this gate can shrink a number, enlarge it, or change its sign.",
     "So this gate can move a number toward 0, move it away from 0, or change its sign."),
    ("Until this line each head has worked alone.", "Until this line the code computes each head separately."),
]

P["figs.py"] = [
    ('"α = %s. Old content shrinks." % num(keep)', '"α = %s. Old content becomes smaller." % num(keep)'),
    ('["The token wants the table to hold v for this", "key. The table holds kv_mem. The difference",\n          "is the error. The update gate β scales it."]',
     '["The table should return v for this key. It", "returns kv_mem now. The difference is the",\n          "error. The update gate β scales it."]'),
    ('"held now (recall)"', '"returned now (recall)"'),
    ('"2 heads of 2 neighbours. No number moves."', '"2 heads of 2 numbers. No number moves."'),
    ('["Shapes (3, 3) and (3,). Now k lines up with the", "last dimension. It is repeated down the 3 rows.",',
     '["Shapes (3, 3) and (3,). PyTorch matches k with", "the last dimension. It repeats k down the 3 rows.",'),
]

P["check.py"] = [
    ('+ b[j]; the example gives [7.5, -1.5]"', '+ b[j]. The example gives [7.5, -1.5]"'),
    ('on [-12, 12]; softplus stays above 0"', 'on [-12, 12], and softplus stays above 0"'),
    ('({B}, {N}, {D_IN}); out has shape', '({B}, {N}, {D_IN}), and out has shape'),
    ('With line 67 removed forward() runs; out has shape', 'With line 67 removed forward() runs, and out has shape'),
    ('''f"after 95: {sd[95]['context']}; after 96: {sd.get(96)}")''',
     '''f"after line 95: {sd[95]['context']}, after line 96: {sd.get(96, {}).get('context', 'no change recorded')}")'''),
    ('f"largest difference {maxdiff:.3f}; the outputs without line 67 have sizes up to',
     'f"largest difference {maxdiff:.3f}. The outputs without line 67 have sizes up to'),
    ('f"alpha min {alpha.min().item():.3f}, max {alpha.max().item():.3f}; "\n          f"exp(alpha) min {alpha.exp().min().item():.3f}, max {alpha.exp().max().item():.3f}")',
     'f"alpha from {alpha.min().item():.3f} to {alpha.max().item():.3f}, "\n          f"exp(alpha) from {alpha.exp().min().item():.3f} to {alpha.exp().max().item():.3f}")'),
    ('"groups of head_dim neighbours: entry [i, t, h, j] is entry', '"groups of head_dim numbers. Entry [i, t, h, j] is entry'),
    ('"view and transpose share the memory of their input (no copy)"',
     '"view and transpose share the storage of their input (they copy no number)"'),
    ('every key vector has length 1; after line 71 every query vector has length "',
     'every key vector has length 1, and after line 71 every query vector has length "'),
    ('{klen.max().item():.6f}; query length', '{klen.max().item():.6f}, query length'),
    ('"alpha[:, t] is (b, num_heads); the two unsqueeze(-1) calls', '"alpha[:, t] is (b, num_heads), and the two unsqueeze(-1) calls'),
    ('gives (b, num_heads, num_tokens, head_dim); transpose(1, 2) gives "', 'gives (b, num_heads, num_tokens, head_dim), and transpose(1, 2) gives "'),
    ('fails on the transposed tensor; with it, view works"', 'fails on the transposed tensor. With contiguous(), view works"'),
    ('"Line 104 puts the num_heads vectors of each token side by side again: (b, num_tokens, d_out)"',
     '"Line 104 joins the num_heads vectors of each token into one vector again: (b, num_tokens, d_out)"'),
    ('has shape (1, 1, num_heads); W_alpha(x) has shape', 'has shape (1, 1, num_heads), and W_alpha(x) has shape'),
    ('the write changes row 0 only; it becomes [4.5, 5, 5.5, 6]"', 'the write changes row 0 only. Row 0 becomes [4.5, 5, 5.5, 6]"'),
    ('the memory is all zeros before the token; the token reads half of its own value, "',
     'the memory is all zeros before the token. The token reads half of its own value, "'),
    ('"unsqueeze(-2) turns shape (3,) into (1, 3); unsqueeze(0) gives (1, 3) too"',
     '"unsqueeze(-2) turns shape (3,) into (1, 3), and unsqueeze(0) gives (1, 3) too"'),
    ('"k.unsqueeze(-1) turns shape (3,) into (3, 1); S * k.unsqueeze(-1) multiplies',
     '"k.unsqueeze(-1) turns shape (3,) into (3, 1), and S * k.unsqueeze(-1) multiplies'),
    ('become 3 tokens x 2 heads x 2 numbers; transpose(1, 2) gives "', 'become 3 tokens x 2 heads x 2 numbers, and transpose(1, 2) gives "'),
    ('[[20, 21], [22, 23]], shape (1, 2, 2); "\n             "[:, :, 1:2] keeps the dimension with size 1: (1, 2, 1, 2)"',
     '[[20, 21], [22, 23]], shape (1, 2, 2). "\n             "The range [:, :, 1:2] keeps the dimension with size 1: (1, 2, 1, 2)"'),
    ('(2, 3, 6, 4) gives (2, 3, 6, 1); "\n             "without keepdim it gives (2, 3, 6)"',
     '(2, 3, 6, 4) gives (2, 3, 6, 1). "\n             "Without keepdim it gives (2, 3, 6)"'),
    ('(attention looks back, never forward)"', '(a token reads itself and earlier tokens, never later tokens)"'),
    ('12 tokens -> 12 x 12 per head"', '12 tokens -> 12 x 12 for each head"'),
    ('"The loop body runs once per token"', '"The loop body runs one time for each token"'),
]

for name, reps in P.items():
    path = os.path.join(HERE, name)
    s = io.open(path, encoding="utf-8").read()
    for old, new in reps:
        n = s.count(old)
        assert n == 1, (name, n, old[:70])
        s = s.replace(old, new)
    io.open(path, "w", encoding="utf-8").write(s)
    print("patched", name, len(reps))
