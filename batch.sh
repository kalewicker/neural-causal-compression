#!/bin/bash
set -eu
mkdir "private/$1"
for model in reference pop19 joint19 blend75; do
  for cell in 3 1; do
    echo "$1 $model $cell $2"
  done
done | xargs -n 4 -P 2 .venv/bin/python replay.py
