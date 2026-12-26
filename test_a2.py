"""Check the published A2 contrasts against raw spike lists and A1."""
import itertools
import json
import unittest
from pathlib import Path

from a1 import compare, windows


class CadenceEvidence(unittest.TestCase):
    def test_pairs(self):
        rows = json.loads(Path("results/a2/pairs.json").read_text())
        fine = json.loads(Path("fine.json").read_text())
        expected = list(itertools.product(("pop19","joint19","blend75"), (1,3)))
        self.assertEqual([(r["model"], r["cell"]) for r in rows], expected)
        hashes = set()
        for r in rows:
            def original(model):
                base = f"{model}-c{r['cell']}-dt0.0125-"
                return [fine[base+s]["initial"] for s in ("sham","134-1.0-cond")]
            self.assertEqual(r["teacher_ms"], original("reference"))
            sham, block = r["teacher_ms"]
            self.assertEqual(len(block)-len(sham), r["teacher_change"])
            self.assertEqual(r["teacher_change"], 1)
            previous = None
            for step, c in zip((1,.5,.25), r["cadences"], strict=True):
                self.assertEqual(c["interval_ms"], step)
                self.assertEqual([a["mode"] for a in c["arms"]], ["sham","cond"])
                pair = [a["spikes_ms"] for a in c["arms"]]
                self.assertEqual(len(pair[1])-len(pair[0]), c["change"])
                self.assertEqual(c["change"]-r["teacher_change"], c["gap"])
                self.assertEqual(c["gap"], -1)
                for a in c["arms"]:
                    hashes.add(a["sha256"])
                    self.assertEqual(len(windows(a["spikes_ms"])[1]), 0)
                    self.assertEqual(a["updates"], 248/step+1)
                    self.assertLess(a["max_clock_error_ms"], 1e-8)
                if previous is None:
                    self.assertEqual(pair, original(r["model"]))
                else:
                    self.assertEqual(c["vs_previous"], compare(previous, pair))
                    for arm in c["arms"]:
                        for rms in arm["vs_previous"].values():
                            self.assertGreater(rms, 0)
                    if step == .25:
                        self.assertEqual(previous, pair)
                previous = pair
        self.assertEqual(len(hashes), 36)
