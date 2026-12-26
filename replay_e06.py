"""Regenerate P01 in a disposable checkout with historical private inputs."""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from e06 import OUT, ARMS, schedule, sys, json


def run(args):
    subprocess.run([sys.executable,*args],check=True)


if __name__=="__main__":
    OUT.mkdir()
    (OUT/"schedule.json").write_text(json.dumps([schedule(i) for i in range(4)]))
    run(["e06.py","0","frozen","240"])
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(run, (["e06.py",str(b),a,"120"] for b in range(4) for a in ARMS)))
    for script in ("legacy_e06.py","delivery_e06.py","report_e06.py"):
        run([script])
