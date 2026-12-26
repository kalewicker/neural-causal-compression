#!/bin/bash
# Run from the repository root with an activated Python 3.12 environment.
set -euo pipefail
base="${1:?directory containing the four Phase 26 ZIPs}/neural_causal_compression_phase26"
mkdir private
python archive.py private/inventory.json "${base}"_{full,raw_pop_joint,raw_blend,compact}.zip
unzip -q "${base}_full.zip" -x '*/results/conduct26*' -d private
uv pip install -r private/phase26/requirements-lock.txt
(
  cd private/phase26
  git clone https://github.com/ModelDBRepository/139653.git hay2011
  git -C hay2011 checkout 50a4aab3ce5c295ad16a134c5d9261b7cc3fbe58
  export CC=cc CXX=c++
  (cd hay2011 && nrnivmodl mod)
  nrnivmodl mod
)
python provenance.py
mkdir private/verify
for z in "${base}"_{full,raw_pop_joint,raw_blend}.zip; do
  unzip -qn "$z" 'phase26/results/conduct26_*.npz' -d private/verify
done
(
  cd private/verify/phase26
  ln -s ../../phase26/hay2011 hay2011
  cp -R ../../phase26/src .
  cp -n ../../phase26/results/* results/
  python src/verify26.py
)
cp private/verify/phase26/results/verify26.json coverage.json
