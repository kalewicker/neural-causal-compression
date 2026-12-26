"""Rebuild the A3 sampled transition map from public records."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from a3_analysis import OUT, CELLS, MODELS, ON, change

rows = json.loads((OUT/"records.json").read_text())
ink,muted,accent = "#142D3F","#476275","#007764"
fig,axs = plt.subplots(2,2,figsize=(12,6.45),sharex=True,sharey=True)
fig.subplots_adjust(left=.095,right=.975,top=.78,bottom=.205,hspace=.47,wspace=.1)
fig.text(.05,.928,"Where does sodium blockade add a spike?",weight="bold",size=21,color=ink)
fig.text(.05,.875,"Change from sham   /   30 ms g1 pulse   /   Initial window 132–180 ms   /   Historical drives",size=12,color=muted)
for ax,(cell,model) in zip(axs.flat,[(c,m) for c in CELLS for m in MODELS]):
    subset = [r for r in rows.values() if r["model"]==model and r["cell"]==cell
              and r["family"] in ("grid","mid")]
    gains = sum(change(rows,r)>0 and r["family"]=="grid" for r in subset)
    ax.set_title(f"Cell {cell}   ·   "+("Reference" if model=="reference" else "Pop19"),
                 loc="left",weight="bold",color=ink,fontsize=13,pad=9)
    ax.set_title(f"{gains}/36 grid gains",loc="right",color=muted,fontsize=11,pad=9)
    ax.set(xticks=ON,yticks=[25,50,75,100],xlim=(128.6,160.4),ylim=(14,111))
    ax.set_yticklabels(["25%","50%","75%","100%"])
    ax.grid(color="#E1E9ED",linewidth=.85,zorder=0)
    ax.tick_params(length=0,pad=6,colors=muted,labelbottom=True)
    ax.spines[:].set_visible(False)
    for r in subset:
        diff = change(rows,r)
        color = {1:accent,0:"#A2B6C1",-1:"#B04731"}[diff]
        mid = r["family"]=="mid"
        ax.scatter(r["onset"],100*r["dose"],s=52 if mid else 113,marker="D" if mid else "o",
                   c=color,edgecolors="white",linewidths=.8,zorder=3)
fig.text(.022,.49,"Fraction removed",rotation=90,va="center",color=muted,fontsize=11)
fig.text(.535,.115,"Pulse onset (ms)",ha="center",color=muted,fontsize=11)
items = [("One extra spike",accent,"o"),("Same count","#A2B6C1","o"),("Refined midpoint",ink,"D")]
fig.legend([Line2D([],[],ls="",marker=m,color=c,ms=8) for _,c,m in items],
           [t for t,_,_ in items],ncol=3,frameon=False,loc="lower center",
           bbox_to_anchor=(.5,.012),fontsize=11,labelcolor=ink)
fig.savefig(OUT/"transition.png",dpi=160)
