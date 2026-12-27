"""D06 public audit, including independent signal and specificity checks."""
import unittest
from copy import deepcopy
from report_d06 import (json, np, file_hash, PARENT, PUBLIC, H, ARMS,
                        summarize, validate_signal)


class SomaticSK(unittest.TestCase):
    def test_native_and_readout_integrity(self):
        # Constant physical calcium. The alternative SK signal decays toward it.
        t = np.arange(2001)*.05
        read = .0001+.00003*np.exp(-t/460)
        z = np.zeros_like(t)
        for i in range(1,len(t)):
            z[i] = z[i-1]-np.expm1(-.05)*(1/(1+(.00043/read[i])**4.8)-z[i-1])
        v = np.full_like(t,-75.)
        signals = np.array([0*t+.0001,0*t,0*t-85.,read,t,z,np.r_[0.,z[:-1]*.4],0*t+.001])
        params = dict(onset=0,decay=460,floor=.0001,gamma=.000501,faraday=96485.,depth=.1,gbar=.04)
        validate_signal(v,signals,params,.0001,.00013,None)
        for channel in (0,1,3,5,6):
            altered = signals.copy()
            altered[channel,100] += .001
            with self.assertRaises(AssertionError):
                validate_signal(v,altered,params,.0001,.00013,None)
        for target in ("soma","apical"):
            with self.assertRaises(AssertionError):
                validate_signal(v,signals,params,.0001,.00013,target)

    def test_public_panel(self):
        data = json.loads(PUBLIC.read_text())
        parent = json.loads(PARENT.read_text())
        self.assertEqual(data["parent"],file_hash(PARENT))
        self.assertEqual(len(data["hashes"]),8)
        self.assertLess(data["max_error_uS"],1e-10)
        self.assertEqual(data["summary"],summarize(data["rows"]))
        self.assertEqual(len(ARMS),9)
        for row,old in zip(data["rows"],parent["rows"],strict=True):
            self.assertEqual((row["warm_ms"],row["EI"]),(old["warm_ms"],old["EI"]))
            for h in H:
                s = row["outcomes"][h]
                for k,ref in (("native","untouched"),("calcium","soma")):
                    for key in ("count","first_ms"):
                        self.assertEqual(s[k][key],old["outcomes"][h][ref][key])
                for arm in ARMS:
                    self.assertEqual(s[arm]["early_SK_uA_cm2"]==0,arm.startswith("soma_off"))
        self.assertTrue(data["summary"]["passed"])
        self.assertEqual(data["summary"]["blocks"]["apical_off"]["reversals"],8)
        self.assertEqual(data["summary"]["blocks"]["soma_off"]["reversals"],0)
        self.assertEqual(max(v["descriptive"]["read_vs_calcium"]["1"]["second_shift_ms"] or 0
                             for v in data["rows"]),1.30)

    def test_both_directions_required(self):
        rows = json.loads(PUBLIC.read_text())["rows"]
        for test,source in (("read","native"),("bypass","calcium")):
            altered = deepcopy(rows)
            arm = altered[0]["outcomes"]["1"]
            arm[test] = arm[source]
            self.assertFalse(summarize(altered)["passed"])
        with self.assertRaises(ValueError):
            summarize(rows[:3])
        del rows[2]["outcomes"]["0"]["apical_off"]
        with self.assertRaises(ValueError):
            summarize(rows)
