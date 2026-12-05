import json, os
A = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/andoria-11/l2/logs"
D = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/delphi-3b35"
def dump(path, maxlen=1500):
    d = json.load(open(path))
    def trim(o, depth=0):
        if isinstance(o, dict):
            return {k: trim(v, depth+1) for k, v in o.items() if k not in ("runs", "samples", "raw", "per_pass", "passes_detail")}
        if isinstance(o, list):
            return o if len(o) <= 10 else o[:10] + ["..."]
        return o
    print("=====", os.path.basename(path))
    print(json.dumps(trim(d))[:maxlen])
    print()
for n in ["s3b-G-both.json", "s3b-G-s.json", "s3b-G-q.json", "s3b-L-slow.json", "s3b-L-cand.json",
          "s3c-G-compare.json", "s3c-L-compare.json", "i-L-pos-compare-look1.json", "i-G-pos-compare.json"]:
    dump(os.path.join(A, n))
for n in ["s7-amxon-look2.json", "s7-tamx-g-h.json", "s7-asscan-g-s08.json", "s7-asscan-g-s16.json", "s7-asscan-g-s32.json",
          "s7-buildI-m-i.json", "s7-buildI-m-f.json", "s7-S-look1.json"]:
    dump(os.path.join(D, n))
