import unittest
from report_d08 import (np,json,verify_pool,summarize,PUBLIC,SCHEDULE,file_hash,MODELS)


class Live(unittest.TestCase):
    def test_pool(self):
        s = np.zeros((10,7))
        s[:,[1,5,6]] = .0001
        start = np.full(573,.0001)
        verify_pool(s,start,96485.)
        s[0,4] = -.01
        with self.assertRaises(AssertionError):
            verify_pool(s,start,96485.)

    def test_no_uninformative_pass(self):
        rows = [dict(count=0,target=0,rms=[0]*4,gaps_ms=[]) for _ in range(10)]
        self.assertFalse(summarize(rows)["fresh"]["passes"]["firing"])
        rows[3].update(count=1,target=1,gaps_ms=[.21])
        self.assertTrue(summarize(rows)["fresh"]["passes"]["count"])
        self.assertFalse(summarize(rows)["fresh"]["passes"]["train"])
        with self.assertRaises(ValueError):
            summarize(rows[:-1])

    def test_evidence(self):
        doc = json.loads(PUBLIC.read_text())
        self.assertEqual(doc["schedule"],file_hash(SCHEDULE))
        self.assertEqual(len(doc["hashes"]),8)
        for name in MODELS:
            model = doc["models"][name]
            rows = model["rows"]
            self.assertEqual([(r["pair"],r["H"]) for r in rows],[(i,h) for i in range(5) for h in (1,0)])
            for r,t in zip(rows,doc["models"]["native"]["rows"],strict=True):
                self.assertEqual(r["target"],t["count"])
                self.assertEqual(len(r["gaps_ms"]),min(r["count"],r["target"]))
            self.assertEqual(model["summary"],summarize(rows))
