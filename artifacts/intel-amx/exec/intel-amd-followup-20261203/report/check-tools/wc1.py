import sys, re, html
def count(path):
    h = open(path).read()
    a = h.find('<div class="part1">')
    b = h.find('End of part 1')
    p1 = h[a:b]
    out = {}
    pr = re.search(r'<blockquote class="prompt">.*?</blockquote>', p1, re.S)
    prompt = pr.group(0) if pr else ""
    rest = p1.replace(prompt, "")
    rest = re.sub(r"<details>.*?</details>", " ", rest, flags=re.S)          # the folded words list
    svg = " ".join(re.findall(r"<svg.*?</svg>", rest, flags=re.S))
    rest_nosvg = re.sub(r"<svg.*?</svg>", " ", rest, flags=re.S)
    asks = " ".join(re.findall(r'<blockquote class="ask">.*?</blockquote>', rest_nosvg, flags=re.S))
    rest_noask = re.sub(r'<blockquote class="ask">.*?</blockquote>', " ", rest_nosvg, flags=re.S)
    txt = lambda s: html.unescape(re.sub(r"<[^>]+>", " ", s))
    wc = lambda s: len(re.findall(r"\S+", txt(s)))
    return {"prompt": wc(prompt), "text without prompt, words list, chart labels and item subtitles": wc(rest_noask), "item subtitles (prompt quotes)": wc(asks),
            "chart labels": wc(re.sub(r"<title>.*?</title>", " ", svg, flags=re.S)), "all without the prompt and the folded words list": wc(rest_nosvg)}
for p in sys.argv[1:]:
    print(p.split("/")[-1], count(p))
