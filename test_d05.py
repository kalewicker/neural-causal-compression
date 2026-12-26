"""D05 public verdict and synthetic spatial reconstruction tests."""
import unittest
from d05 import maps, reconstruct, pooled
from report_d05 import (PARENT, PUBLIC, H, ARMS, MASKS, SHIFTS, WARMS, DECODERS,
                        file_hash, json, np, summarize, check_field)


def fixture():
    x = np.arange(574)*2.
    anchors = [0,100,200,300,400]
    return maps(dict(area=np.linspace(1,3,len(x)),section=np.arange(len(x))%134,
                     distance=abs(x[:,None]-x[anchors]),anchors=anchors))


class Spatial(unittest.TestCase):
    def test_area_weighting(self):
        result = pooled(np.array([1.,3.,4.]),np.array([0,0,1]),np.array([1.,3.,9.]))
        np.testing.assert_array_equal(result,[2.5,2.5,4.])
        with self.assertRaises(ValueError):
            reconstruct("full",np.ones(574),np.zeros(574),fixture())

    def test_no_recipient_leakage(self):
        layout = fixture()
        a = np.linspace(.0001,.00012,574)
        b = np.linspace(.00014,.00011,574)
        self.assertEqual(len(set(ARMS)),23)
        for arm in ARMS:
            ca = reconstruct(arm,a,b,layout)
            check_field(arm,ca,a,b,layout)
        for name in DECODERS:
            cross = reconstruct(name+"_cross",a,b,layout)
            np.testing.assert_array_equal(cross,reconstruct(name+"_self",b,a,layout))
            np.testing.assert_array_equal(cross,reconstruct(name+"_cross",2*a,b,layout))
        for name in MASKS+SHIFTS:
            np.testing.assert_array_equal(reconstruct(name,a,a,layout),a)
        with self.assertRaises(AssertionError):
            check_field("global_cross",b,a,b,layout)

    def test_verdict(self):
        doc = json.loads(PUBLIC.read_text())
        parent = json.loads(PARENT.read_text())
        self.assertEqual(doc["parent"],file_hash(PARENT))
        self.assertEqual(len(doc["hashes"]),8)
        self.assertEqual(doc["group_sizes"]["bands"],[1,202,68,303])
        self.assertEqual(doc["group_sizes"]["shuffled"],doc["group_sizes"]["bands"])
        self.assertEqual(doc["mask_sizes"],dict(soma=1,apical=573,near=203,far=371,five=5,random5=5))
        rows = doc["rows"]
        self.assertEqual(doc["summary"],summarize(rows))
        for r,ref in zip(rows,parent["rows"],strict=True):
            self.assertEqual((r["warm_ms"],r["EI"]),(ref["warm_ms"],ref["EI"]))
            for h in H:
                obs = r["outcomes"][h]
                self.assertEqual(obs["untouched"],ref["outcomes"][h]["untouched"])
                self.assertEqual(obs["full"],ref["outcomes"][h]["C"])
        with self.assertRaises(ValueError):
            summarize(rows[:-1])
        del rows[0]["outcomes"]["1"]["bands_self"]
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_self_and_timing_gates(self):
        silent = dict(count=0,first_ms=None)
        active = dict(count=2,first_ms=41.)
        rows = []
        for w in WARMS:
            for d in H:
                outcomes = {}
                for h in H:
                    own,other = (silent,active) if h=="1" else (active,silent)
                    outcomes[h] = {k:own if k in ("untouched","sham") or k.endswith("_self")
                                   else other for k in ARMS}
                rows.append(dict(warm_ms=w,EI=d,outcomes=outcomes))
        self.assertEqual(summarize(rows)["smallest_strict"],["global"])
        obs = rows[0]["outcomes"]["1"]
        obs["global_cross"] = dict(count=2,first_ms=41.21)
        self.assertEqual(summarize(rows)["smallest_firing"],["global"])
        self.assertEqual(summarize(rows)["smallest_strict"],["anatomy"])
        obs["global_self"] = active
        self.assertFalse(summarize(rows)["decoders"]["global"]["passed"])

    def test_matched_results(self):
        doc = json.loads(PUBLIC.read_text())
        summary = doc["summary"]
        self.assertEqual(summary["smallest_firing"],["anatomy"])
        self.assertEqual(summary["smallest_strict"],["anatomy"])
        self.assertEqual({k for k,v in summary["decoders"].items() if v["strict"]},
                         {"anatomy","bands","landmarks","sections"})
        self.assertLess(doc["max_error_uS"],1e-10)
        self.assertFalse(doc["descriptive"]["random5_has_soma"])
        for row in doc["rows"]:
            for h in H:
                samples = row["outcomes"][h]
                own = samples["untouched"]["count"]
                other = row["outcomes"]["0" if h=="1" else "1"]["untouched"]["count"]
                for arm in ("soma","near","five","shift_bands","anatomy_cross"):
                    self.assertEqual(samples[arm]["count"],other)
                for arm in ("apical","far","random5","shift_global","anatomy_self"):
                    self.assertEqual(samples[arm]["count"],own)
                for arm in ("global_self","global_cross","shuffled_self","shuffled_cross"):
                    self.assertGreater(samples[arm]["count"],0)
        for by_history in doc["field_errors"].values():
            for h in H:
                for arm in ("anatomy_self","anatomy_cross","global_self","global_cross"):
                    self.assertLess(abs(by_history[h][arm]["bias_nM"]),1e-9)
