import unittest
from report_d07 import PUBLIC, PARENT, WINDOWS, compare, score, summarize, json, file_hash


class Windows(unittest.TestCase):
    def test_missing_and_extra(self):
        a = compare([41.0],[41.2,55])
        self.assertEqual(a["gaps_ms"],[-.2,None])
        result = score([a]*8)
        self.assertEqual(result["firing"],8)
        self.assertEqual(result["trains"],0)
        self.assertEqual(result["ordinal"],[[8,8],[0,8]])
        self.assertEqual(score([compare([41,45],[41])]*8)["trains"],0)
        self.assertEqual(score([compare([41.21],[41])]*8)["trains"],0)

    def test_panel(self):
        data = json.loads(PUBLIC.read_text())
        parent = json.loads(PARENT.read_text())
        self.assertEqual(data["parent"],file_hash(PARENT))
        self.assertEqual(len(data["hashes"]),8)
        self.assertEqual(len(WINDOWS),14)
        self.assertEqual(data["windows"],{a:list(w) for a,w in WINDOWS.items()})
        rows = data["rows"]
        self.assertEqual(summarize(rows),data["summary"])
        for r,old in zip(rows,parent["rows"],strict=True):
            for h,out in r["results"].items():
                for arm in ("native","read"):
                    self.assertEqual(out[arm]["count"],old["outcomes"][h][arm]["count"])
                for arm in WINDOWS:
                    self.assertEqual(out[arm]["target"],out["read"]["count"])
        with self.assertRaises(ValueError):
            summarize(rows[:-1])
        del rows[0]["results"]["1"]["mid36"]
        with self.assertRaises(ValueError):
            summarize(rows)

    def test_observed_boundaries(self):
        data = json.loads(PUBLIC.read_text())
        summary = data["summary"]
        self.assertEqual(summary["shortest"],dict(firing=["pre42"],counts=["pre60"],trains=["pre60"]))
        self.assertEqual(summary["scores"]["pre42"]["ordinal"],[[4,4],[0,3]])
        self.assertEqual(summary["scores"]["post10"]["counts"],8)
        self.assertEqual(summary["scores"]["post10"]["trains"],7)
        for row in data["rows"]:
            for h in ("1","0"):
                self.assertTrue(all(x==0 for x in row["results"][h]["pre60"]["gaps_ms"]))
