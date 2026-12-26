"""One P14-compatible adaptive sham using the inherited P26 environment."""
import json
import sys

from replay import ROOT, np
import network14

model = sys.argv[1]
out = network14.run(model, 81100, "sham", adaptive=True)
arrays = {k:v for k,v in out.items() if isinstance(v, np.ndarray)}
np.savez_compressed(ROOT / f"{model}.npz", **arrays)
with open(f"{model}.json", "x") as f:
    json.dump({k:out[k] for k in ("spikes","weights","wall","inhib_spikes")}, f, indent=2)
