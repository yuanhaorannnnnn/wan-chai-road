"""Fixed paths. Reference files and the live platform never receive writes."""

from pathlib import Path
import os
from hashlib import sha256
import json

H = Path(__file__).resolve().parents[4]
A = H / ".artifacts/hk-pilot"
OUT = Path(os.environ.get("HK_AD_ROOT", Path(__file__).resolve().parents[2])).resolve()
if OUT in (A, H / ".artifacts/hk-ad") or A in OUT.parents:
    raise ValueError("Do not write to the baseline")
D = Path(os.environ.get("HK_AD_PACKAGE", OUT / "D/world")).resolve()
STOCK = OUT / "material"
CACHE = OUT / "scratch"
STUDY = OUT / "study"
REVIEW = OUT / "review"


def read(p):
    return json.loads(p.read_bytes())


def write(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


def digest(p):
    h = sha256()
    with p.open("rb") as stream:
        while data := stream.read(1024 * 1024):
            h.update(data)
    return h.hexdigest()


def place_taxi(cat, visible):
    """Select the optional parked prop without ever placing it on the full traverse.
    Only modify the private catalogue document, not the package or its file index.
    """
    spec = cat.doc["experiment"].get("parked_vehicle")
    if spec:
        family = cat.doc["trees"][spec["family"]]
        cat.doc["layers"]["obstruction"] = [family[0]] if visible else []
    elif not visible:
        cat.doc["layers"]["obstruction"] = []
    return cat
