"""E03 checks using public evidence only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit_e03 import read, circuit
from ncc.registry import BASE, MODELS, MORPHS, PORTS, digest, file_hash, spec, verify_inputs


class Registry(unittest.TestCase):
    def test_reject_invalid_specs(self):
        for args in (("missing",MORPHS),("reference",["cell5"]),
                     ("joint19",MORPHS[::-1]),("pop19",MORPHS,"unknown")):
            with self.assertRaises(ValueError):
                spec(*args)

    def test_missing_or_changed_fit(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            p = root/"fit.npz"
            p.write_bytes(b"fixture")
            hashes = {p.name:file_hash(p)}
            verify_inputs(root,hashes)
            p.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verify_inputs(root,hashes)
            p.unlink()
            with self.assertRaises(FileNotFoundError):
                verify_inputs(root,hashes)


class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = BASE/"results/e03"
        cls.manifest = read(path/"manifest.json")
        cls.results = read(path/"receipts.json")
        cls.fits = read(path/"fits.json")
        cls.events = read(path/"events.json")

    def test_identity(self):
        cases = self.manifest["cases"]
        self.assertEqual(len(cases),16)
        self.assertEqual(set(cases),set(self.results))
        self.assertEqual(len({p["native"]["run_id"] for p in self.results.values()}),16)
        self.assertEqual(digest(self.manifest["inputs"]),self.manifest["identity"])
        self.assertEqual(self.manifest["inputs"]["environment"],file_hash(BASE/"environment.json"))
        for model in MODELS:
            self.assertEqual(cases[model+"-circuit"],spec(model,MORPHS))
            for cell in MORPHS:
                self.assertEqual(cases[model+"-"+cell],spec(model,[cell]))

    def test_shams(self):
        for name,p in self.results.items():
            self.assertEqual(set(p),{"native","stepped","restored"})
            for phase in ("stepped","restored"):
                for key in ("run_id","fields","spikes"):
                    self.assertEqual(p[phase][key],p["native"][key])
                self.assertEqual(p[phase]["checkpoint"],p["stepped"]["checkpoint"])
                self.assertEqual(p[phase]["metadata"],p["stepped"]["metadata"])
                self.assertEqual(p[phase]["checkpoint"]["run_id"],p[phase]["run_id"])
            if name.endswith("-circuit"):
                self.assertEqual(p["native"]["fields"]["y"]["shape"],[821,3,10])
            else:
                self.assertEqual(p["stepped"]["checkpoint"]["k"],146)
                self.assertEqual(set(p["native"]["fields"]),{"mass","soma","spikes","ports"})
                self.assertEqual(p["native"]["fields"]["ports"]["shape"],[4961,6])

    def test_ports(self):
        for name,p in self.results.items():
            cells = self.manifest["cases"][name]["cells"]
            metadata = p["stepped"]["metadata"]
            for cell,m in zip(cells,metadata if len(cells)>1 else [metadata],strict=True):
                self.assertEqual(m["detector_mV"],-10)
                self.assertEqual([port["name"] for port in m["ports"]],list(PORTS))
                self.assertEqual(len({port["segment"] for port in m["ports"]}),6)
                self.assertEqual(m["ports"][1]["ion_fields"],[])
                for port in m["ports"][2:]:
                    self.assertTrue({"cai","ica","ik","ina"} <= set(port["ion_fields"]))
                idx = MORPHS.index(cell)
                if name.startswith("reference-"):
                    self.assertEqual(m["segments"],[642,715,887][idx])
                else:
                    self.assertEqual(m["segments"],19)
                    fit = self.fits[cell]
                    self.assertEqual(fit["sha256"],read(BASE/"environment.json")["inputs"][fit["path"]])
                    self.assertEqual(m["sk_sites"],[5,11,10][idx])
                    if len(cells)==1:
                        self.assertEqual(m["reservoir_shape"],
                                         [len(fit["taus_ms"]),m["sk_sites"],len(fit["feature_ids"])])

    def test_pending_and_history(self):
        self.assertEqual(set(self.events),{m+"-circuit" for m in MODELS})
        for name,events in self.events.items():
            p = self.results[name]
            for key,value in events.items():
                self.assertEqual(digest(value),p["native"]["fields"][key])
            self.assertEqual(len(events["weights"]),36)
            self.assertEqual(len(p["stepped"]["pending"]),2)
            self.assertEqual(p["stepped"]["pending"],p["restored"]["pending"])
            circuit(events,p["restored"])
