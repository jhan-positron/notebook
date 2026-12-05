"""Shared helpers of the page generator: text markup, references, check tags, figures, listings, tables."""
import html
import os
import re

import figs

# Figure letters follow the order of appearance in the page.
FIG_ORDER = ["fig-linear", "fig-x", "fig-sigmoid", "fig-layer", "fig-tokens", "fig-step", "fig-three", "fig-view",
             "fig-unsq"]
REF_ORDER = ["article", "checks", "torch", "repo", "official"]
SIZE_NAME = {2: "b", 6: "num_tokens", 10: "d_in", 12: "d_out", 3: "num_heads", 4: "head_dim", 1: "1"}
KEYWORDS = r"\b(import|from|as|class|def|return|for|in|assert|False|True|None)\b"
BANNED = ["convoy", "refund", "in disguise", "swept", "sweep"]


def esc(s):
    return html.escape(str(s), quote=False)


def shape_txt(shape):
    return "(" + ", ".join(str(v) for v in shape) + ("," if len(shape) == 1 else "") + ")"


def shape_names(shape):
    return "(" + ", ".join(SIZE_NAME[v] for v in shape) + ("," if len(shape) == 1 else "") + ")"


def numtxt(v, digits=3):
    """Short text for a number, with a real minus sign."""
    if abs(v - round(v)) < 5e-7:
        s = str(int(round(v)))
    else:
        s = ("%%.%df" % digits) % v
        s = s.rstrip("0").rstrip(".")
    return s.replace("-", "−")


def fixed(v, digits):
    return (("%%.%df" % digits) % v).replace("-", "−")


def vec(values, digits=3):
    return "[" + ", ".join(numtxt(v, digits) for v in values) + "]"


class Ctx:
    def __init__(self, R, here):
        self.R = R
        self.here = here
        self.checks = {c["id"]: c for c in R["checks"]}
        assert len(self.checks) == len(R["checks"]), "duplicate check id"
        self.cited = []
        self.refs_used = set()
        self.figs_placed = []
        self.sizes = R["sizes"]
        assert [self.sizes[k] for k in ("b", "num_tokens", "d_in", "d_out", "num_heads", "head_dim")] == [2, 6, 10, 12, 3, 4]
        self.src = {
            1: open(os.path.join(here, "code", "gated_attention.py"), encoding="utf-8").read().rstrip("\n").split("\n"),
            2: open(os.path.join(here, "code", "gated_deltanet.py"), encoding="utf-8").read().rstrip("\n").split("\n"),
        }
        assert len(self.src[1]) == 70 and len(self.src[2]) == 107
        self.shapes = {1: R["ga_shapes"], 2: R["gd_shapes"]}

    # ------------------------------------------------------------ references and checks
    def ref(self, key):
        n = REF_ORDER.index(key) + 1
        self.refs_used.add(key)
        return '<a class="ref" href="#ref%d">[Ref%d]</a>' % (n, n)

    def chk(self, *ids):
        for i in ids:
            assert i in self.checks, "unknown check " + i
            assert self.checks[i]["ok"], "failed check cited " + i
            self.cited.append(i)
        n = REF_ORDER.index("checks") + 1
        self.refs_used.add("checks")
        links = ", ".join('<a href="#c-%s">%s</a>' % (i, i) for i in ids)
        return '<span class="chk">[Ref%d: %s]</span>' % (n, links)

    def figref(self, fid):
        return '<a href="#fig%s">Figure %s</a>' % (self.letter(fid), self.letter(fid))

    def letter(self, fid):
        return "ABCDEFGHIJ"[FIG_ORDER.index(fid)]

    # ------------------------------------------------------------ text markup
    def t(self, text, **kw):
        """Page text. `code` spans; {{ref:key}}, {{chk:A1,A2}}, {{fig:id}}, {{shape:listing,line,var}},
        {{nshape:listing,line,var}} and {{name}} (from kw) are replaced."""
        def token(m):
            body = m.group(1).strip()
            if ":" in body:
                kind, arg = body.split(":", 1)
                arg = arg.strip()
                if kind == "ref":
                    return self.ref(arg)
                if kind == "chk":
                    return self.chk(*[a.strip() for a in arg.split(",")])
                if kind == "fig":
                    return self.figref(arg)
                if kind in ("shape", "nshape", "sshape", "tshape"):
                    a = [x.strip() for x in arg.split(",")]
                    return self.shape(int(a[0]), int(a[1]), a[2], kind)
                raise AssertionError("unknown token " + body)
            assert body in kw, "missing value " + body
            return str(kw[body])

        out = []
        for i, part in enumerate(text.split("`")):
            if i % 2:
                assert "{{" not in part and "\n" not in part, "bad code span: " + part[:60]
                out.append("<code>%s</code>" % esc(part))
            else:
                out.append(re.sub(r"\{\{(.+?)\}\}", token, part))
        assert len(text.split("`")) % 2 == 1, "odd number of backticks near: " + text[:80]
        return "".join(out)

    def shape(self, listing, line, var, kind="shape"):
        """Shape of a variable after a line of forward(), read from the recorded run."""
        sh = self.shapes[listing][str(line)][var]
        assert isinstance(sh, list) and all(isinstance(v, int) for v in sh), (listing, line, var, sh)
        if kind == "nshape":
            return '<span class="shp">%s</span>' % shape_txt(sh)
        if kind == "sshape":
            return '<span class="shp">%s</span>' % shape_names(sh)
        if kind == "tshape":
            return '<span class="shp">%s<br>= %s</span>' % (shape_names(sh), shape_txt(sh))
        return '<span class="shp">%s = %s</span>' % (shape_names(sh), shape_txt(sh))

    # ------------------------------------------------------------ code
    def _hl(self, line):
        """Light colouring of one line of Python: comment, strings, keywords."""
        code, comment = line, ""
        pos = line.find("#")
        if pos >= 0 and line[:pos].count('"') % 2 == 0:
            code, comment = line[:pos], line[pos:]
        out = []
        for i, seg in enumerate(re.split(r'("[^"]*")', code)):
            if i % 2:
                out.append('<span class="st">%s</span>' % esc(seg))
            else:
                out.append(re.sub(KEYWORDS, lambda m: '<span class="kw">%s</span>' % m.group(1), esc(seg)))
        if comment:
            out.append('<span class="cm">%s</span>' % esc(comment))
        return "".join(out)

    def _lines(self, listing, first, last, bad=(), ids=False, mark=(), dedent=False):
        rows = []
        cut = 0
        if dedent:
            used = [self.src[listing][n - 1] for n in range(first, last + 1) if self.src[listing][n - 1].strip()]
            cut = min(len(l) - len(l.lstrip(" ")) for l in used)
        for n in range(first, last + 1):
            cls = "l"
            extra = ""
            if n in bad:
                cls += " bad"
                extra = ' data-note="defect: see the note under the listing"'
            if n in mark:
                cls += " mark"
            idattr = ' id="L%d-%d"' % (listing, n) if ids else ""
            rows.append('<span class="%s"%s%s><span class="n" data-n="%d"></span>%s</span>' % (
                cls, idattr, extra, n, self._hl(self.src[listing][n - 1][cut:])))
        return "\n".join(rows)

    def code(self, listing, first, last=None, bad=(), mark=()):
        """A strip of the listing with the article's line numbers."""
        last = last or first
        return '<pre class="code strip">%s</pre>' % self._lines(listing, first, last, bad=bad, mark=mark,
                                                                 dedent=True)

    def listing(self, n, filename, caption, orig_img, link_href, link_text, bad=()):
        total = len(self.src[n])
        return (
            '<figure class="listing" id="listing%d"><figcaption><b>Listing %d.</b> %s '
            '<a href="%s">%s</a> follows below.</figcaption>'
            '<pre class="code full">%s</pre>'
            '<details class="origimg"><summary>Listing %d as an image, as the article shows it</summary>'
            '<div class="orig">%s</div></details></figure>'
        ) % (n, n, caption, link_href, link_text, self._lines(n, 1, total, bad=bad, ids=True), n, orig_img)

    # ------------------------------------------------------------ figures and tables
    def fig(self, fid, caption, take=None):
        assert fid not in self.figs_placed, fid
        self.figs_placed.append(fid)
        letter = self.letter(fid)
        svg = getattr(figs, fid.replace("-", "_"))(self.R)
        tk = '<span class="take">%s</span> ' % take if take else ""
        return ('<figure class="fig" id="fig%s"><div class="scroll">%s</div>'
                '<figcaption><b>Figure %s.</b> %s%s</figcaption></figure>') % (letter, svg, letter, tk, caption)

    def table(self, head, rows, cls="", num_cols=(), caption=None, nowrap_cols=()):
        def cl(i):
            return ' class="n"' if i in num_cols else (' class="c"' if i in nowrap_cols else "")

        h = "".join('<th%s>%s</th>' % (' class="n"' if i in num_cols else "", c) for i, c in enumerate(head))
        body = []
        for r in rows:
            body.append("<tr>" + "".join('<td%s>%s</td>' % (cl(i), c) for i, c in enumerate(r)) + "</tr>")
        cap = "<caption>%s</caption>" % caption if caption else ""
        return '<div class="tablewrap"><table%s>%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
            ' class="%s"' % cls if cls else "", cap, h, "".join(body))

    # ------------------------------------------------------------ fixed page parts
    def words(self):
        items = [
            ("token", "a word or a part of a word that the model handles as one unit."),
            ("vector", "a list of numbers."),
            ("tensor", "the PyTorch name for a block of numbers with one or more dimensions. A vector has 1 dimension. "
                       "A table has 2 dimensions."),
            ("dimension", "one direction of a tensor. PyTorch numbers the dimensions from 0. Negative numbers count "
                          "from the end: dimension −1 is the last one, dimension −2 is the one before it."),
            ("shape", "the list of the sizes of all dimensions of a tensor. A tensor of shape (2, 6, 10) holds "
                      "2 × 6 × 10 = 120 numbers."),
            ("b", "the batch size: the number of sequences (texts) that the layer handles in one call."),
            ("num_tokens", "the number of tokens in each sequence. The article writes n."),
            ("d_in, d_out", "the count of numbers in the input vector and in the output vector of one token."),
            ("head, num_heads, head_dim", "the layer cuts the d_out numbers of each token into num_heads groups of "
                                          "head_dim numbers (d_out = num_heads × head_dim). Each group is one head. "
                                          "The code computes the heads separately. The last Linear layer is the first step that combines them."),
            ("layer", "one part of the model. It takes a tensor and returns a tensor."),
            ("forward()", "the function of a PyTorch layer that computes the output from the input. The call "
                          "<code>layer(x)</code> runs <code>layer.forward(x)</code>."),
            ("parameter, weight, learned", "a parameter is a number that belongs to a layer and that training sets. "
                                           "“Learned” means “set by training”. A weight is a parameter "
                                           "that multiplies an input."),
            ("training", "the process that adjusts the parameters of the model until its outputs are good."),
            ("Linear", "the PyTorch layer <code>nn.Linear</code>: each output number is a weighted sum of the input "
                       "numbers, plus a bias. <a href=\"#linear\">Its own section</a> explains it."),
            ("attention", "the operation in which each token collects information from the tokens before it. The "
                          "query of the token is compared with the key of every earlier token. The result decides how "
                          "much of each earlier value the token receives."),
            ("query, key, value", "three vectors that the layer computes for each token, each with its own Linear "
                                  "layer. In Gated DeltaNet the key decides where the memory stores the value. The "
                                  "query decides where the token reads."),
            ("gate", "a number that multiplies another number to scale it. The code computes each gate from the input "
                     "of the token."),
            ("sigmoid", "the function 1 / (1 + e<sup>−z</sup>). Its result is always between 0 and 1. The article "
                        "writes σ."),
            ("SiLU", "the function z × sigmoid(z). The article writes ψ."),
            ("softplus", "the function ln(1 + e<sup>z</sup>). Its result is always above 0. The article writes φ."),
            ("e, exp, ln", "e is the constant 2.718… The function exp(z) is e<sup>z</sup>. The function ln is the "
                           "natural logarithm, the reverse of exp."),
            ("softmax", "a function that turns a row of numbers into positive numbers that add up to 1."),
            ("memory S (the state)", "the table of head_dim × head_dim numbers that each head of Gated DeltaNet "
                                     "keeps and updates token by token."),
            ("recall", "what the memory returns for a key. The code names it <code>kv_mem</code>."),
            ("delta rule", "an update rule that changes a memory by a share of the error. The error is the wanted "
                           "value minus the value that the memory returns now."),
            ("length of a vector (L2 norm)", "the square root of the sum of the squares of its numbers. The vector "
                                             "[3, 4] has the length 5."),
            ("RMSNorm", "root mean square normalisation: the layer divides a vector by the square root of the mean of "
                        "the squares of its numbers."),
            ("broadcasting", "the PyTorch rule for two tensors of different shapes. A dimension of size 1 is repeated "
                             "until it has the size of the other tensor."),
            ("entry by entry", "an operation on two tensors of the same shape that combines the numbers at the same "
                               "position. PyTorch uses the word “element-wise”."),
            ("Dropout", "a layer that sets a random share of its input numbers to 0 during training. It changes "
                        "nothing when the model is used."),
            ("Qwen3-Next", "the language model whose layers the article describes."),
        ]
        lis = "".join("<li><b>%s</b>: %s</li>" % (a, b) for a, b in items)
        return ('<details class="words" id="words"><summary>Words used here (%d terms)</summary><ul>%s</ul></details>'
                % (len(items), lis))

    def checks_section(self):
        groups = [("L", "Linear"), ("A", "The three gate functions"), ("G", "Listing 1, gated attention"),
                  ("D", "Listing 2, Gated DeltaNet"), ("T", "The example of Figure F"),
                  ("N", "PyTorch notation")]
        rows = []
        for prefix, title in groups:
            cs = [c for c in self.R["checks"] if c["id"].startswith(prefix)]
            cs.sort(key=lambda c: (int(re.sub(r"\D", "", c["id"])), c["id"]))
            rows.append('<tr class="grp"><th colspan="3">%s (%d checks)</th></tr>' % (title, len(cs)))
            for c in cs:
                d = c["detail"]
                d = "" if d in (None, "None", "", "[]") else str(d)
                rows.append('<tr id="c-%s"><td class="cid">%s</td><td>%s</td><td class="cres">passed%s</td></tr>' % (
                    c["id"], c["id"], esc(c["text"]), (": " + esc(d)) if d else ""))
        n = len(self.R["checks"])
        assert sum(len([c for c in self.R["checks"] if c["id"].startswith(p)]) for p, _ in groups) == n
        return self.t(
            '<section class="added" id="checks"><p class="addtag">Added</p>'
            '<h2>How the statements of this page were checked</h2><ul>'
            '<li>A script ran both listings with PyTorch {{torch}} on a CPU (a general processor, no graphics card). '
            'The script is <code>check.py</code>. {{ref:checks}}</li>'
            '<li>The script did not edit the code of <code>forward()</code>. A Python trace function recorded the '
            'shape of every variable after each line.</li>'
            '<li>For Listing 2 the script ran the code two times: as printed, and with line 67 removed.</li>'
            '<li>The script made {{n}} checks. All {{n}} passed. The table lists each check with the value that the '
            'run gave.</li>'
            '<li>The example sizes are small on purpose. The checks show that the statements hold for these sizes '
            'and for the random weights of the run. They do not measure speed or the quality of a trained model.</li></ul>'
            '<details class="checks"><summary>All {{n}} checks</summary><div class="tablewrap"><table class="checks">'
            '<thead><tr><th>Check</th><th>Statement</th><th>Result of the run</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div></details></section>',
            torch=esc(self.R["torch"].split("+")[0]), n=n)

    def references(self):
        n = len(self.R["checks"])
        items = {
            "article": (
                'Sebastian Raschka, “Beyond Standard LLMs”, sections 2.5 and 2.6. '
                '<a href="https://magazine.sebastianraschka.com/p/beyond-standard-llms">'
                'https://magazine.sebastianraschka.com/p/beyond-standard-llms</a>. '
                'The copy that this page uses: <code>~/tmp/beyond-standard-llms-2-5-and-2-6.html</code>. '
                'All article text, Figure 8, Figure 9 and both code listings come from there.'),
            "checks": (
                'The check run for this page, made on 2026-12-01 with PyTorch %s (the build for processors '
                'without a graphics card) and Python %s. '
                'Folder: <code>/home/jhan/workspace/ai-runs/gated-deltanet-page/</code>. '
                'Script: <code>check.py</code>. Output: <code>out/check_output.txt</code> and '
                '<code>out/results.json</code> (%d checks, all passed). '
                'The two listings as text: <code>code/gated_attention.py</code> and <code>code/gated_deltanet.py</code>. '
                'The page generator: <code>gen_page.py</code>.' % (esc(self.R["torch"].split("+")[0]), esc(self.R["python"]), n)),
            "torch": (
                'The documentation texts inside the PyTorch library, version %s, read in the check run: '
                '<code>torch.nn.Linear</code>, <code>torch.sigmoid</code>, <code>torch.nn.functional.silu</code>, '
                '<code>torch.nn.functional.softplus</code>, <code>torch.unsqueeze</code>, <code>torch.Tensor.view</code>, '
                '<code>torch.transpose</code>, <code>torch.stack</code>, <code>torch.Tensor.contiguous</code>, '
                '<code>torch.Tensor.new_zeros</code>, <code>torch.rsqrt</code>, <code>torch.nn.RMSNorm</code>, '
                '<code>torch.nn.Dropout</code>. The same texts are online at '
                '<a href="https://pytorch.org/docs/stable/">https://pytorch.org/docs/stable/</a>.' % esc(self.R["torch"].split("+")[0])),
            "repo": (
                'The code repository of the article’s author, file <code>ch04/08_deltanet/README.md</code> in '
                '<a href="https://github.com/rasbt/LLMs-from-scratch/tree/main/ch04/08_deltanet">'
                'github.com/rasbt/LLMs-from-scratch</a>. Three commits (saved changes) of that file matter here: '
                '<code>ff0b3d92e3</code> of 2026-06-02 (“remove gate.transpose”) removes the line that is '
                'line 67 of Listing 2. '
                '<code>57430d2a13</code> of 2025-12-19 renames <code>alpha</code> to <code>alpha_log</code> and adds '
                '<code>alpha = alpha_log.exp()</code>. '
                '<code>7d92267170</code> of 2025-11-09 changes the start value of <code>A_log</code>.'),
            "official": (
                'The Qwen3-Next code in the Hugging Face transformers library, file '
                '<code>src/transformers/models/qwen3_next/modular_qwen3_next.py</code> at commit '
                '<code>0ed6d51ae8ed3f4fafca67a983b8d75bc76cd51b</code>. The article links this file. '
                '<a href="https://github.com/huggingface/transformers/blob/0ed6d51ae8ed3f4fafca67a983b8d75bc76cd51b/src/transformers/models/qwen3_next/modular_qwen3_next.py">Link to the file</a>. '
                'Lines used:<ul>'
                '<li>76 to 91: RMSNorm with the SiLU gate.</li>'
                '<li>385 to 419: the loop over the tokens.</li>'
                '<li>457 to 466: the sizes of the gate layers, <code>dt_bias</code> and <code>A_log</code>.</li>'
                '<li>578: convolution and SiLU.</li>'
                '<li>594 to 596: the two gates.</li>'
                '<li>739: the start value of <code>A_log</code>.</li></ul>'),
        }
        lis = []
        for i, key in enumerate(REF_ORDER):
            assert key in self.refs_used, "reference never cited: " + key
            lis.append('<li id="ref%d"><b>[Ref%d]</b> %s</li>' % (i + 1, i + 1, items[key]))
        return '<section class="refs" id="refs"><h2>References</h2><ul class="reflist">%s</ul></section>' % "".join(lis)

    # ------------------------------------------------------------ last checks on the finished page
    def final_checks(self, doc):
        assert self.figs_placed == FIG_ORDER, self.figs_placed
        ids = re.findall(r'\bid="([^"]+)"', doc)
        dup = sorted(set(i for i in ids if ids.count(i) > 1))
        assert not dup, "duplicate ids: %s" % dup[:10]
        idset = set(ids)
        for h in set(re.findall(r'href="#([^"]+)"', doc)):
            assert h in idset, "link to a missing anchor: #" + h
        for m in re.findall(r"url\(#([^)]+)\)", doc):
            assert m in idset, "missing marker " + m
        text = re.sub(r"<(script|style)\b.*?</\1>", " ", doc, flags=re.S)
        text = re.sub(r'src="data:[^"]+"', "", text)
        low = re.sub(r"<[^>]+>", " ", text).lower()
        for w in BANNED:
            assert w not in low, "banned word: " + w
        assert "{{" not in text and "}}" not in text, "unreplaced token"
        never = sorted(set(self.checks) - set(self.cited))
        print("checks cited in the text: %d of %d; never cited: %s" % (len(set(self.cited)), len(self.checks), never))
