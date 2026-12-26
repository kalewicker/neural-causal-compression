# Reproduction

Use Python 3.12. The public checks require only NumPy. Run from the repository root.

```sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
python -m unittest -v
python a1.py | cmp - manifest.csv
```

For native replay use a disposable fresh checkout with the four trusted
Phase 26 ZIPs in one directory. The expected prefix is
`neural_causal_compression_phase26_`, with suffixes full, raw_pop_joint,
raw_blend and compact. Verify their hashes against environment.json in that
order. The public plan omits personal library URLs. Raw data and third-party
model inputs stay local. The setup script consolidates the original build
steps and invokes the archived validator in a separate tree. It requires
git, unzip, uv and a C++ compiler. The lock file is inside the full ZIP.

```sh
bash setup.sh "$HOME/Downloads"
bash batch.sh coarse 0.05
python audit.py coarse 0.05 "$HOME"/Downloads/neural_causal_compression_phase26_{full,raw_pop_joint,raw_blend}.zip
```

Check all 72 records against the published archive differences before continuing.
Stop on count disagreement. The CSV records the initial schedule and proposed
sham links. Completed observations live in the JSON files keyed by case ID.

```sh
bash batch.sh medium 0.025
python audit.py medium 0.025
bash batch.sh fine 0.0125
python audit.py fine 0.0125
python refine.py
```

Run `python refine.py NAME` once per printed configuration. Use a fresh
private tree for a new experiment. The refinement script consumes existing
NPZs in that tree for interrupted analysis. Case IDs in extra files refer
to the parent 0.0125 ms case. The child step is stored separately.

For the optional compatibility runs use an empty output directory for
receipts (the scripts use exclusive creation). In a disposable checkout,
move the published compat-*.json and p14_*.json receipts aside first.

```sh
python compatibility.py 3
python compatibility.py 1
python compatibility.py circuit
python legacy14.py p14_read
python legacy14.py p14_joint
```

Each batch used two workers with one numerical library thread each. Medium
and fine batches overlapped, as did compatibility checks. Timings measure
the historical trial loop, excluding setup, output and much postprocessing.
They cannot rank model efficiency. Run the public tests again after replay.
