"""Re-evaluate the published results without NEURON or the private archives."""
import csv
import json
import unittest
from pathlib import Path

from a1 import manifest, compare


def read(name):
    return json.loads(Path(name+".json").read_text())


class Evidence(unittest.TestCase):
    def test_schedule(self):
        with open("manifest.csv") as f:
            self.assertEqual(list(csv.DictReader(f)), [
                {k:str(v) for k,v in r.items()} for r in manifest()])
        for name, dt in zip(("coarse", "medium", "fine"), ("0.05","0.025","0.0125")):
            a = read(name)
            self.assertEqual(set(a), {r["case_id"] for r in manifest() if r["dt_ms"] == dt})
            for key, row in a.items():
                self.assertFalse(row["delayed"])
                if name == "coarse":
                    self.assertEqual(row["archive_max_abs"]["spikes"], 0)
                if key.endswith("sham"):
                    continue
                self.assertEqual(max(row["pre"].values()), 0)
                sham = a[key.rsplit("-",3)[0]+"-sham"]
                expected = key.startswith("reference-") and ("-134-1.0-" in key or
                           key == "reference-c1-dt0.05-134-0.5-cond")
                self.assertEqual(len(row["initial"])-len(sham["initial"]), int(expected))

    def test_convergence(self):
        data = read("convergence")
        mid, fine = read("medium"), read("fine")
        unresolved = set()
        for r in manifest():
            if r["dt_ms"] != "0.0125" or r["mode"] == "sham":
                continue
            pair = [r["sham_id"], r["case_id"]]
            def spikes(record):
                return record["initial"] + record["delayed"]
            v = compare([spikes(mid[k.replace("0.0125","0.025")]) for k in pair],
                        [spikes(fine[k]) for k in pair])
            v["resolved"] = all(x["resolved"] for x in v.values())
            self.assertEqual(v, data[pair[1]])
            if not v["resolved"]:
                unresolved.add(pair[1])
        self.assertEqual(len(data), 64)
        extra = read("extra-reference-c1-dt0.0125-sham")
        self.assertEqual(set(extra), unresolved)
        for k,v in extra.items():
            for window in ("initial","delayed"):
                times = v[window]["times_ms"]
                self.assertEqual(times[:2], data[k][window]["times_ms"][2:])
                self.assertEqual(compare(times[:2], times[2:])[window], v[window])
                self.assertTrue(v[window]["resolved"])
