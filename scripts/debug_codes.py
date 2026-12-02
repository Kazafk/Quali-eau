"""Diagnostic temporaire : code SANDRE et unité des trihalométhanes dans les fichiers DIS."""
import csv, glob, os, re
from collections import Counter
csv.field_size_limit(10**9)
motif = re.compile(r"trihalom|thm|bromoforme|chloroforme|bromom[eé]thane|bromate|chlorite", re.I)
for p in sorted(glob.glob("data/raw/*/DIS_RESULT*.txt"))[-2:]:
    c = Counter(); ex = {}; lq = Counter()
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            lib = row["libmajparametre"]
            if motif.search(lib):
                k = (row["cdparametre"].strip(), row["cdparametresiseeaux"].strip(), lib.strip()[:55], row["cdunitereferencesiseeaux"].strip(), row["limitequal"].strip())
                c[k] += 1
                v = row["rqana"].strip()
                if v.startswith("<"): lq[k] += 1
                elif len(ex.setdefault(k, [])) < 6: ex[k].append(v)
    print("DBG ==", os.path.basename(p))
    for k, v in c.most_common(14):
        print("DBG   ", v, "dont <LQ", lq[k], k, "ex:", ex.get(k, []))
