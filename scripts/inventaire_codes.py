"""Temporaire : inventaire des paramètres présents dans DIS_RESULT (année la plus récente)."""
import csv, glob, sys
from collections import Counter, defaultdict
chemins = sorted(glob.glob("data/raw/*/DIS_RESULT*.txt") + glob.glob("data/raw/DIS_RESULT*.txt"))
print("fichiers:", chemins)
chemin = chemins[-1]
n = Counter(); lib = {}; unites = defaultdict(Counter); lim = defaultdict(Counter); ref = defaultdict(Counter); num = Counter(); ex = {}
with open(chemin, encoding="utf-8", errors="replace", newline="") as f:
    for row in csv.DictReader(f):
        c = (row.get("cdparametre") or "").strip() or "∅" + (row.get("cdparametresiseeaux") or "")
        n[c] += 1
        lib[c] = (row.get("libminparametre") or "")[:60]
        unites[c][(row.get("cdunitereferencesiseeaux") or "").strip()] += 1
        lim[c][(row.get("limitequal") or "").strip()] += 1
        ref[c][(row.get("refqual") or "").strip()] += 1
        r = (row.get("rqana") or "").strip()
        ex.setdefault(c, r)
        try:
            float(r.lstrip("<>").replace(",", ".")); num[c] += 1
        except ValueError:
            pass
print("INVENTAIRE", chemin, sum(n.values()))
for c, k in n.most_common(170):
    print("INV|" + "|".join([c, lib[c], str(k), unites[c].most_common(1)[0][0], lim[c].most_common(1)[0][0],
                             ref[c].most_common(1)[0][0], f"{100*num[c]//k}%num", ex[c]]))
