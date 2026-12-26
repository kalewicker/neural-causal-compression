"""Rebuild the matched-output figure from the E04 public batch records."""
import json
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from analyze_e04 import PUBLIC, DURATION
from bench_e04 import MODELS

INK = "#183042"
COLORS = ("#96A7B3","#557F9F","#00776B","#E9AB52")
LABELS = ("Process overhead","Setup","NEURON advance","Other loop + output")
NAMES = ("Reference","Pop19","Joint19","Blend75")


def profile(rows, model, fixture, mode):
    batch = [b for b in rows if (b["model"],b["fixture"],b["mode"])==(model,fixture,mode)]
    # Use actual components of the median-wall trial, so the bar adds up.
    center = sorted(batch,key=lambda b:b["batch_s"])[2]
    r = center["children"][0]
    duration = DURATION[fixture]
    parts = [center["batch_s"]-r["total"],r["setup"],r["advance"],
             r["other_loop"]+r["evaluation"]+r["recording"]]
    return [p/duration for p in parts],median(b["batch_s"] for b in batch)/duration


def main():
    batches = [json.loads(s) for s in (PUBLIC/"batches.jsonl").read_text().splitlines()]
    serial = [b for b in batches if b["workers"]==1 and b["rep"]]
    fig,axes = plt.subplots(2,2,figsize=(12,6.6),sharex=True)
    fig.subplots_adjust(top=.765,left=.11,right=.98,bottom=.19,hspace=.42,wspace=.31)
    fig.text(.035,.916,"Where does the time go?",size=22,color=INK,weight="bold")
    fig.text(.035,.86,"Wall seconds per simulated second   /   M1 Pro   /   One fresh process per trial",
             size=12,color=INK)
    ceiling = max(b["batch_s"]/DURATION[b["fixture"]] for b in serial)*1.14
    for i,(key,title) in enumerate((("cell1","Cell 1"),("circuit","3E / 1I circuit"))):
        for j,mode in enumerate(("lean","diagnostic")):
            ax = axes[i,j]
            ax.set_title(f"{title}   ·   {mode} output",loc="left",pad=9,color=INK,
                         weight="bold",size=13)
            for y,model in enumerate(MODELS):
                parts,value = profile(serial,model,key,mode)
                left = 0
                for part,color in zip(parts,COLORS):
                    ax.barh(y,part,left=left,height=.64,color=color,zorder=2)
                    left += part
                ax.text(value+.16,y,f"{value:.2f}",ha="left",va="center",color=INK,size=10)
            ax.set(yticks=range(4),yticklabels=NAMES,xlim=(0,ceiling),ylim=(3.5,-.5))
            ax.tick_params(labelbottom=True,length=0,pad=6,colors=INK)
            ax.grid(axis="x",color="#e1e8ed",linewidth=.8)
            ax.spines[:].set_visible(False)
    fig.legend([Patch(facecolor=c) for c in COLORS],LABELS,ncol=4,frameon=False,
               loc="lower center",bbox_to_anchor=(.5,.055),labelcolor=INK)
    fig.text(.5,.027,"Each bar shows the middle of five timed trials ordered by wall time. Lower is faster.",
             ha="center",color=INK,size=10)
    fig.savefig(PUBLIC/"cost.png",dpi=150)


if __name__=="__main__":
    main()
