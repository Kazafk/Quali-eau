"""Diagnostic temporaire : sous quel code la dureté est-elle rapportée selon l'année ?"""
import csv, glob, os, re
from collections import Counter
csv.field_size_limit(10**9)
motif = re.compile(r"hydrotim|duret|calcium|magn[eé]sium|alcalim", re.I)
for p in sorted(glob.glob("data/raw/*/DIS_RESULT*.txt")):
    c = Counter(); tot = Counter()
    with open(p, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            tot[row["cdparametre"].strip()] += 1
            lib = row["libmajparametre"]
            if motif.search(lib) or motif.search(row["libminparametre"]):
                c[(row["cdparametre"].strip(), row["cdparametresiseeaux"].strip(), lib.strip(), row["cdunitereference"].strip())] += 1
    print("==", os.path.basename(p))
    for k, v in c.most_common(15):
        print("  ", v, k)
    for code in ("1345", "1374", "1372", "1347", "1303", "1392", "1393", "1394", "1382", "6276", "8847", "1398", "1295", "1337", "1338", "1339"):
        print("   code", code, tot[code])
