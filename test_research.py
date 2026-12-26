import io
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np

import a1
import archive


class ResearchTests(unittest.TestCase):
    def test_design(self):
        rows = list(a1.manifest())
        self.assertEqual(len(set(r["case_id"] for r in rows)), 216)
        self.assertEqual([r["dt_ms"] for r in rows], ["0.05"]*72 + ["0.025"]*72 + ["0.0125"]*72)
        shams = {r["case_id"]: r for r in rows if r["mode"] == "sham"}
        self.assertEqual(len(shams), 24)
        self.assertEqual(Counter(r["sham_id"] for r in rows), dict.fromkeys(shams, 9))
        for r in rows:
            for key in ("cell", "model", "dt_ms", "drive", "feedback_ms"):
                self.assertEqual(r[key], shams[r["sham_id"]][key])
            self.assertEqual(r["archive_index"], r["cell"] - 1)
            if r["mode"] != "sham":
                self.assertIn(r["removal"], (0.5, 1))
                self.assertIn(r["onset_ms"], (134, 159))

    def test_edges(self):
        early, late = a1.windows([131, 132, 179.99, 180, 248])
        self.assertEqual(early.tolist(), [132, 179.99])
        self.assertEqual(late.tolist(), [180, 248])
        self.assertEqual(a1.prior([134], 134), dict(has_prior=False, age_ms=None))
        self.assertEqual(a1.prior([135, 141], 159), dict(has_prior=True, age_ms=18))

    def test_invalid(self):
        for t in ([np.nan], [3, 2], [1, 1], [-1], [249], [[140]]):
            with self.assertRaises(ValueError):
                a1.windows(t)

    def test_resolution(self):
        pair = ([140], [140, 145, 210])
        result = a1.compare(pair, ([140.2], [140, 145, 210.21]))
        self.assertTrue(result["initial"]["resolved"])
        self.assertFalse(result["delayed"]["resolved"])
        changed = a1.compare(pair, ([], [140, 210]))["initial"]
        self.assertEqual(changed["count_changes"], [1, 1])
        self.assertFalse(changed["resolved"])

    def test_intake(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            with ZipFile(path, "w") as z:
                for name, values in archive.anchors():
                    buf = io.BytesIO()
                    np.savez(buf, spikes=values + [211.2])
                    z.writestr(name, buf.getvalue())
            before = path.read_bytes()
            report = archive.inspect(path, True)
            self.assertEqual(before, path.read_bytes())
            self.assertEqual(len(report["anchors"]), 10)
            for row in report["anchors"].values():
                self.assertTrue(row["match"])
                self.assertEqual(row["delayed_ms"], [211.2])

    def test_missing_and_wrong(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "partial.zip"
            with ZipFile(path, "w") as z:
                buf = io.BytesIO()
                np.savez(buf, spikes=[141.85])
                z.writestr("phase26/results/conduct26_reference_2_freeburst_0.05_1_1_-1.000_cond.npz",
                           buf.getvalue())
            rows = archive.inspect(path, True)["anchors"].values()
            self.assertEqual(sum("error" in r for r in rows), 9)
            self.assertFalse(any(r["match"] for r in rows))
