"""Instrument a private copy of the pinned model. Leave the parent build intact."""
import os
import shutil
import subprocess
from pathlib import Path
from replay import ROOT

ORIGINAL = ROOT/"phase26/hay2011"
MODEL = ROOT/"d06-model"


def instrument(source):
    changes = [
        ("SUFFIX SK_E2", """SUFFIX SK_E2
       RANGE d06_offset, d06_start, d06_decay, d06_read, d06_clock"""),
        ("PARAMETER {", """PARAMETER {
          d06_offset = 0 (mM)
          d06_start = 0 (ms)
          d06_decay = 460 (ms)"""),
        ("ASSIGNED {", """ASSIGNED {
         d06_read (mM)
         d06_clock (ms)"""),
        ("DERIVATIVE states {\n        rates(cai)", """DERIVATIVE states {
        d06_clock = t
        d06_read = cai
        if (d06_offset != 0) {
            d06_read = cai + d06_offset*exp(-(t-d06_start)/d06_decay)
        }
        rates(d06_read)""")]
    for before,after in changes:
        if source.count(before)!=1:
            raise ValueError("unexpected SK source")
        source = source.replace(before,after)
    return source


def build():
    MODEL.mkdir()
    for name in ("models","morphologies"):
        (MODEL/name).symlink_to(ORIGINAL/name,target_is_directory=True)
    shutil.copytree(ORIGINAL/"mod",MODEL/"mod")
    sk = MODEL/"mod/SK_E2.mod"
    sk.write_text(instrument(sk.read_text()))
    path = Path(os.sys.executable).parent
    subprocess.run([path/"nrnivmodl","mod"],cwd=MODEL,check=True,
                   env=dict(os.environ,CC="cc",CXX="c++",PATH=str(path)+":"+os.environ["PATH"]))


if __name__=="__main__":
    build()
