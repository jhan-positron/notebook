"""nocount.py <gen_report.py> <out html>: build a trial page as if the note of update 9 had no line THIRD-CHECK-COUNTS. No file of the report is changed."""
import importlib.util
import re
import sys

gen_path, out = sys.argv[1], sys.argv[2]
sys.argv = [gen_path, out]
spec = importlib.util.spec_from_file_location("gen_report", gen_path)
mod = importlib.util.module_from_spec(spec)
sys.modules["gen_report"] = mod
spec.loader.exec_module(mod)
orig = mod.Inputs.text


def text(self, key):
    t = orig(self, key)
    if key == "update9_spec" and t:
        t, n = re.subn(r"^THIRD-CHECK-COUNTS:[^\n]*\n", "", t, flags=re.M)
        print("marker lines taken out of the note text in memory:", n)
    return t


mod.Inputs.text = text
mod.main()
