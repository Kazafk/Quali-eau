"""Diagnostic temporaire : codes SANDRE des THM, PFAS (somme de 4), manganèse — et unités."""
import csv, glob, os, re
from collections import Counter
csv.field_size_limit(10**9)
motif = re.compile(r"trihalom|thm|perfluor|pfas|pfos|pfoa|mangan|bromoforme|chloroforme|bromate|chlorite", re.I)
p = sorted(glob.glob("data/raw/*/DIS_RESULT*.txt"))[-1]
c = Counter(); ex = {}
with open(p, encoding="utf-8", errors="replace", newline="") as f:
    for row in csv.DictReader(f):
        lib = row["libmajparametre"]
        if motif.search(lib):
            k = (row["cdparametre"].strip(), row["cdparametresiseeaux"].strip(), lib.strip()[:60], row["cdunitereferencesiseeaux"].strip())
            c[k] += 1
            if not row["rqana"].strip().startswith("<"):
                ex.setdefault(k, []).append(row["rqana"].strip())
print("==", os.path.basename(p))
for k, v in c.most_common(45):
    print("  ", v, k, "ex:", ex.get(k, [])[:4])
