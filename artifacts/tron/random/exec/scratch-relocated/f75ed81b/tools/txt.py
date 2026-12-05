import sys, re, html
t = open(sys.argv[1], encoding="utf-8", errors="replace").read()
t = re.sub(r"(?s)<(script|style|annotation-xml)[^>]*>.*?</\1>", " ", t)
# keep the TeX annotation of each formula, drop the MathML tree
t = re.sub(r'(?s)<math[^>]*alttext="([^"]*)"[^>]*>.*?</math>', lambda m: " $" + m.group(1) + "$ ", t)
t = re.sub(r"(?s)<[^>]+>", " ", t)
t = html.unescape(t)
t = re.sub(r"[ \t\r\f\v]+", " ", t)
t = re.sub(r"\n\s*\n+", "\n", t)
open(sys.argv[2], "w", encoding="utf-8").write(t)
print(len(t), "chars")
