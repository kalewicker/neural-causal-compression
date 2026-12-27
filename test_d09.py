import unittest
from report_d09 import (np,json,GRID,PUBLIC,SCHEDULE,MODELS,compare,train,
                        summarize,pulses,file_hash)


class StressTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertTrue(train(compare([1,2.2],[1,2])))
        self.assertFalse(train(compare([1],[1,2])))
        self.assertFalse(train(compare([1,2],[1])))
        self.assertFalse(train(compare([1,2.21],[1,2])))
        x = np.zeros((8,2001))
        for j,t in enumerate((10,36,62)):
            x[j::4,t*20+1:t*20+101] = 2.4
        pulses(x,True)
        with self.assertRaises(AssertionError):
            pulses(x,False)

    def test_informative(self):
        rows = [dict(graph=g,case=c[0],H=h,**compare([],[]))
                for g in GRID["graphs"] for c in GRID["conditions"] for h in (1,0)]
        self.assertFalse(summarize(rows)["passes"]["firing"])
        for r in rows[1::2]:
            r.update(compare([1],[1]))
        self.assertTrue(summarize(rows)["passes"]["count"])
        self.assertFalse(summarize(rows)["passes"]["train"])
        with self.assertRaises(ValueError):
            summarize(rows[:-1])

    def test_panel(self):
        d = json.loads(PUBLIC.read_text())
        self.assertEqual(d["schedule"],file_hash(SCHEDULE))
        self.assertEqual(len(d["hashes"]),12)
        self.assertLess(d["max_error_uS"],1e-10)
        self.assertEqual(len(set(d["graphs"].values())),2)
        for m in MODELS:
            doc = d["models"][m]
            self.assertEqual(len(doc["rows"]),24)
            self.assertEqual(summarize(doc["rows"]),doc["summary"])
            for r,t in zip(doc["rows"],d["models"]["native"]["rows"],strict=True):
                self.assertEqual(r["target"],t["count"])
                self.assertEqual(len(r["rms"]),4)
