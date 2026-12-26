"""Read-only E01 intake. No archive extraction or archived code execution."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from a1 import prior, windows


# Plan section 3, ordered sham, half cond/own, full cond/own.
EXPECTED = {
    0: [[135.45, 140.50, 145.15, 149.10],
        [135.45, 140.65, 145.50, 150.10, 153.85],
        [135.50, 140.65, 145.55, 150.15],
        [135.50, 141.40, 146.70, 151.80, 157.60],
        [135.50, 142.15, 147.45, 152.65, 158.60]],
    2: [[141.80], [141.80], [141.80], [141.85, 145.85], [141.85, 146.20]],
}


def anchors():
    cases = ["freelong_0.05_-1_1_+0.000_sham"]
    cases.extend(f"freeburst_0.05_1_1_{dose}_{mode}"
                 for dose in ("-0.500", "-1.000") for mode in ("cond", "own"))
    for index, rows in EXPECTED.items():
        for case, expected in zip(cases, rows, strict=True):
            yield f"phase26/results/conduct26_reference_{index}_{case}.npz", expected


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect(path, reference=False):
    with path.open("rb") as f:
        checksum = digest(f)
    members = {}
    observations = {}
    with ZipFile(path) as z:
        for item in z.infolist():
            if item.filename in members:
                raise ValueError(f"duplicate member {item.filename}")
            with z.open(item) as stream:
                members[item.filename] = dict(bytes=item.file_size, sha256=digest(stream))
        if reference:
            for name, expected in anchors():
                try:
                    with np.load(io.BytesIO(z.read(name)), allow_pickle=False) as data:
                        t = data["spikes"]
                    early, late = windows(t)
                    match = len(early) == len(expected) and np.allclose(
                        early, expected, rtol=0, atol=0.005)
                    observations[name] = dict(match=bool(match), expected_ms=expected,
                                              spikes_ms=t.tolist(), initial_ms=early.tolist(),
                                              delayed_ms=late.tolist(), at_134=prior(t, 134))
                except (KeyError, ValueError, OSError, EOFError) as error:
                    observations[name] = dict(match=False, error=str(error))
    return dict(sha256=checksum, members=members, anchors=observations)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("full", type=Path)
    parser.add_argument("companions", nargs="*", type=Path)
    args = parser.parse_args()
    reports = [inspect(args.full, True), *map(inspect, args.companions)]
    if len({r["sha256"] for r in reports}) != len(reports):
        parser.error("duplicate archive content")
    with args.output.open("x") as out:
        json.dump(reports, out, indent=2, allow_nan=False)
    args.output.chmod(0o444)
    matches = sum(r["match"] for r in reports[0]["anchors"].values())
    print(f"{matches}/10 initial windows match the printed table")
    raise SystemExit(0 if matches == 10 else 1)
