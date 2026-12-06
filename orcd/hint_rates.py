"""Realized opener rates on a split vs the generator (diagnostic for exact-mean comparisons). Prints one line per split.
    IA_VERSION=v2 python orcd/hint_rates.py val train"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ia_common import SCEN, TABLES  # noqa: E402

for split in sys.argv[1:]:
    n = k_nz = k_hint = b_hint = claims = 0
    for tp in sorted((TABLES / split).glob("*.json")):
        s = json.loads((SCEN / split / tp.name).read_text(encoding="utf-8"))
        n += 1
        if s["hidden"]["k"]:
            k_nz += 1
            k_hint += s["hints"]["key_item"] is not None
        b_hint += s["hints"]["budget"] is not None
        claims += s["claim"] is not None
    print(f"{split}: scenarios {n}, key item exists {k_nz / n:.3f} (generator p_key), key hint given it exists "
          f"{k_hint / max(k_nz, 1):.3f} (p_hint), budget hint {b_hint / n:.3f} (p_hint), claim {claims / n:.3f} (p_claim)")
