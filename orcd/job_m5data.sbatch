#!/bin/bash -l
# M5 raw data from the public Zenodo mirror (doi 10.5281/zenodo.12636070, CC BY 4.0), checked against the sha256
# values in SOURCE.json (the owner's local Kaggle copy), then the interaction-agent pool cache is rebuilt and
# fingerprinted. Expected fingerprints (local, 2026-12-03): series 5d8fd9874457f748, json cec695b88a69c369,
# val-00000..00099 scenarios combined 973c2235c8b931b9.
#SBATCH -J ia-m5
#SBATCH -p mit_data_transfer
#SBATCH -c 4
#SBATCH --mem=24G
#SBATCH -t 02:00:00
#SBATCH -o /orcd/pool/007/zhixin/ia/logs/%x-%j.out
set -u
POOL=/orcd/pool/007/zhixin
IA=$POOL/ia/research/interaction-agent
M5=$POOL/ia/research/interactive-optimization/data/public/m5
PY=$POOL/ia/verl-venv/bin/python        # the vLLM env has no pandas; the verl venv layers pandas on top of it
export OPENBLAS_NUM_THREADS=1
mkdir -p $M5/zenodo
cd $M5/zenodo
$PY - <<'PY'
import hashlib, json, os, zipfile, requests
rec = requests.get("https://zenodo.org/api/records/12636070", timeout=60).json()
src = json.load(open("../SOURCE.json"))
want = src["files"]
for f in rec.get("files", []):
    name, url = f["key"], f["links"]["self"]
    print("record file", name, f.get("size"), flush=True)
    if not (name in want or name.endswith(".zip")):
        continue
    if not os.path.exists(name):
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(name + ".part", "wb") as out:
                for chunk in r.iter_content(1 << 20):
                    out.write(chunk)
        os.replace(name + ".part", name)
    if name.endswith(".zip"):
        with zipfile.ZipFile(name) as z:
            for member in z.namelist():
                base = os.path.basename(member)
                if base in want and not os.path.exists(os.path.join("..", base)):
                    with z.open(member) as fin, open(os.path.join("..", base), "wb") as fout:
                        fout.write(fin.read())
    elif not os.path.exists(os.path.join("..", name)):
        os.replace(name, os.path.join("..", name))
for name, meta in want.items():
    p = os.path.join("..", name)
    if not os.path.exists(p):
        print("MISSING", name); continue
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    print(name, "sha256 match" if h.hexdigest() == meta["sha256"] else "SHA256 DIFFERS", flush=True)
PY
cd $IA
[ -f cache/ia_m5_pool_dev.json ] || $PY ia_m5pool.py
$PY ia_gen_missing.py --split val --first 0 --count 100 | tail -1
$PY - <<'PY'
import glob, hashlib, numpy as np
s = np.load("cache/ia_m5_pool_dev.npz")["series"]
print("series", s.shape, s.dtype, hashlib.sha256(np.ascontiguousarray(s).tobytes()).hexdigest()[:16])
print("json", hashlib.sha256(open("cache/ia_m5_pool_dev.json", "rb").read()).hexdigest()[:16])
h = hashlib.sha256()
for f in sorted(glob.glob("scenarios/val/val-000[0-9][0-9].json")):
    h.update(open(f, "rb").read())
print("val-00000..00099 scenarios combined", h.hexdigest()[:16])
PY
$PY ia_table.py --split val --first 0 --count 100 --workers 4 | tail -1
echo "done $(date)"
