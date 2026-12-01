"""Diagnostic temporaire : pourquoi le TH (1345) manque-t-il dans la plupart des communes ?"""
import csv, glob, os, sys
from collections import Counter, defaultdict
from datetime import date
csv.field_size_limit(10**9)
raw = "data/raw"
today = date.today()
plv = {}
for p in sorted(glob.glob(f"{raw}/*/DIS_PLV*.txt")):
    n = 0; refs = set(); dup = 0; overlap = 0
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        r = csv.DictReader(f)
        cols = r.fieldnames
        for row in r:
            n += 1
            ref = row["referenceprel"].strip()
            if ref in refs: dup += 1
            refs.add(ref)
            if ref in plv: overlap += 1
            try: d = date.fromisoformat(row["dateprel"].strip()[:10])
            except ValueError: d = None
            plv.setdefault(ref, []).append((row["inseecommuneprinc"].strip(), row["cdreseau"].strip(), d))
    print(os.path.basename(p), "lignes", n, "refs distinctes", len(refs), "doublons intra-fichier", dup, "refs deja vues autre annee", overlap)
print("colonnes PLV", cols)
multi = sum(1 for v in plv.values() if len({c for c, _, _ in v}) > 1)
print("prelevements rattaches a >1 commune:", multi, "/", len(plv))
multi_r = sum(1 for v in plv.values() if len({r for _, r, _ in v}) > 1)
print("prelevements rattaches a >1 reseau:", multi_r)
ex = next((k, v) for k, v in plv.items() if len(v) > 2)
print("exemple doublon", ex[0], ex[1][:4])
by_year = Counter()
# TH
for code in ("1345", "1302", "1399", "1340"):
    last_any = {}; last_all = {}
    for p in sorted(glob.glob(f"{raw}/*/DIS_RESULT*.txt")):
        n = 0
        with open(p, encoding="utf-8", errors="replace", newline="") as f:
            r = csv.DictReader(f)
            rcols = r.fieldnames
            for row in r:
                if row["cdparametre"].strip() != code: continue
                n += 1
                v = plv.get(row["referenceprel"].strip())
                if not v: continue
                c_last, _, d = v[-1]
                if d is None: continue
                by_year[(code, d.year)] += 1
                if c_last not in last_any or d > last_any[c_last]: last_any[c_last] = d
                for c, _, d2 in v:
                    if d2 and (c not in last_all or d2 > last_all[c]): last_all[c] = d2
        print(code, os.path.basename(p), "lignes", n)
    for nom, m in (("derniere commune seulement (pipeline actuel)", last_any), ("toutes les communes du prelevement", last_all)):
        print(code, nom, "| communes:", len(m),
              "| <=365j:", sum(1 for d in m.values() if 0 <= (today - d).days <= 365),
              "| <=730j:", sum(1 for d in m.values() if 0 <= (today - d).days <= 730))
print("colonnes RESULT", rcols)
print("mesures par (code, annee de prelevement):", sorted(by_year.items()))
aout = date(2026, 8, 5)
