"""Small helper for hand-laid-out inline SVG figures (light theme only)."""
import html

INK = "#191919"
INK2 = "#555555"
MUTED = "#8a8f98"
LINE = "#3a3f47"
HAIR = "#c5cad3"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
BLUE = "#257de0"
BLUE_T = "#e3eefc"
BLUE_T2 = "#c9defa"
ORANGE = "#f47230"
ORANGE_T = "#fde9dd"
AQUA = "#00b894"
AMBER = "#d99400"
AMBER_T = "#fdf0cc"
GRAY_T = "#e9eaec"
GRAY_B = "#aeb3bb"
WHITE = "#ffffff"
SANS = "'Helvetica Neue',Helvetica,Arial,'DejaVu Sans',sans-serif"
MONO = "SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono','Liberation Mono',monospace"


def esc(s):
    return html.escape(str(s), quote=True)


def num(v):
    """Short text for a number: no trailing zeros, a real minus sign."""
    if abs(v - round(v)) < 5e-7:
        s = str(int(round(v)))
    else:
        s = ("%.3f" % v).rstrip("0").rstrip(".")
    return s.replace("-", "−")


def f(v):
    """Coordinate to text."""
    s = "%.2f" % v
    return s.rstrip("0").rstrip(".") if "." in s else s


class Svg:
    def __init__(self, fid, w, h, label, min_width=None, cls=""):
        self.fid, self.w, self.h, self.label = fid, w, h, label
        self.min_width = min_width
        self.cls = cls
        self.parts = []
        self.markers = {}
        self.attrs = ""

    # ---- primitives
    def marker(self, color):
        if color not in self.markers:
            mid = "%s-arr%d" % (self.fid, len(self.markers))
            self.markers[color] = mid
        return self.markers[color]

    def raw(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill=WHITE, stroke=LINE, sw=1.2, rx=6, dash=None, opacity=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        o = ' opacity="%s"' % opacity if opacity is not None else ""
        st = ' stroke="%s" stroke-width="%s"' % (stroke, f(sw)) if stroke else ""
        self.parts.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s%s%s/>' % (
            f(x), f(y), f(w), f(h), f(rx), fill, st, d, o))

    def circle(self, cx, cy, r, fill=WHITE, stroke=LINE, sw=1.2):
        st = ' stroke="%s" stroke-width="%s"' % (stroke, f(sw)) if stroke else ""
        self.parts.append('<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (f(cx), f(cy), f(r), fill, st))

    def text(self, x, y, s, size=13, anchor="start", weight="normal", fill=INK, mono=False, italic=False,
             spacing=None):
        fam = MONO if mono else SANS
        it = ' font-style="italic"' if italic else ""
        sp = ' letter-spacing="%s"' % spacing if spacing else ""
        self.parts.append(
            '<text x="%s" y="%s" font-family="%s" font-size="%s" font-weight="%s" text-anchor="%s"%s%s '
            'style="fill:%s">%s</text>' % (f(x), f(y), fam, f(size), weight, anchor, it, sp, fill, esc(s)))

    def line(self, x1, y1, x2, y2, stroke=LINE, sw=1.4, arrow=False, dash=None, cap="butt"):
        m = ' marker-end="url(#%s)"' % self.marker(stroke) if arrow else ""
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.parts.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s" stroke-linecap="%s"%s%s/>' % (
            f(x1), f(y1), f(x2), f(y2), stroke, f(sw), cap, m, d))

    def poly(self, pts, stroke=LINE, sw=1.4, arrow=False, fill="none", dash=None, join="round"):
        m = ' marker-end="url(#%s)"' % self.marker(stroke) if arrow else ""
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        p = " ".join("%s,%s" % (f(x), f(y)) for x, y in pts)
        self.parts.append('<polyline points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="%s"%s%s/>' % (
            p, fill, stroke, f(sw), join, m, d))

    def path(self, d, stroke=LINE, sw=1.4, fill="none", arrow=False, cap="round", extra=""):
        m = ' marker-end="url(#%s)"' % self.marker(stroke) if arrow else ""
        self.parts.append('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linecap="%s" stroke-linejoin="round"%s %s/>' % (
            d, fill, stroke, f(sw), cap, m, extra))

    # ---- composites
    def box(self, x, y, w, h, lines, fill=WHITE, stroke=LINE, sw=1.2, rx=6, size=13, weights=None, fills=None,
            monos=None, gap=None, sizes=None):
        """Rounded box with centred lines of text."""
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=rx)
        n = len(lines)
        sizes = sizes or [size] * n
        gap = gap or (max(sizes) + 3.5)
        total = gap * (n - 1)
        y0 = y + h / 2 - total / 2
        for i, s in enumerate(lines):
            self.text(x + w / 2, y0 + i * gap + sizes[i] * 0.35, s, size=sizes[i], anchor="middle",
                      weight=(weights[i] if weights else "normal"), fill=(fills[i] if fills else INK),
                      mono=(monos[i] if monos else False))

    def grid(self, x, y, rows, cw=46, ch=28, size=12.5, fills=None, hl_rows=(), hl_fill=BLUE_T, dim_rows=(),
             bold_cells=(), stroke=GRAY_B, zero_muted=True, fmt=num, mono=False):
        """Table of numbers. fills = {(r, c): colour}. Returns (width, height)."""
        fills = fills or {}
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                fill = fills.get((r, c), hl_fill if r in hl_rows else WHITE)
                self.rect(x + c * cw, y + r * ch, cw, ch, fill=fill, stroke=stroke, sw=1, rx=0)
                s = v if isinstance(v, str) else fmt(v)
                is_zero = (not isinstance(v, str)) and abs(v) < 5e-7
                col = MUTED if (r in dim_rows or (zero_muted and is_zero)) else INK
                self.text(x + c * cw + cw / 2, y + r * ch + ch / 2 + size * 0.36, s, size=size, anchor="middle",
                          fill=col, weight=("bold" if (r, c) in bold_cells else "normal"), mono=mono)
        return len(rows[0]) * cw, len(rows) * ch

    def badge(self, cx, cy, s, r=11, fill=BLUE, tfill=WHITE, size=12.5):
        self.circle(cx, cy, r, fill=fill, stroke=None)
        self.text(cx, cy + size * 0.36, s, size=size, anchor="middle", weight="bold", fill=tfill)

    def render(self):
        defs = "".join(
            '<marker id="%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            'markerUnits="userSpaceOnUse" orient="auto"><path d="M0,1 L10,5 L0,9 Z" fill="%s"/></marker>' % (mid, col)
            for col, mid in self.markers.items())
        mw = ' style="min-width:%dpx"' % self.min_width if self.min_width else ""
        cls = ' class="%s"' % self.cls if self.cls else ""
        return ('<svg id="%s"%s viewBox="0 0 %s %s" width="%s" height="%s" role="img" aria-label="%s" '
                'xmlns="http://www.w3.org/2000/svg"%s%s><defs>%s</defs>%s</svg>' % (
                    self.fid, cls, f(self.w), f(self.h), f(self.w), f(self.h), esc(self.label), mw, self.attrs, defs,
                    "".join(self.parts)))
