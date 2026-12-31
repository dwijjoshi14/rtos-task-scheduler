#!/usr/bin/env python3
"""Regenerate the animated simulation figure from the committed run data."""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
ROOT=pathlib.Path(__file__).resolve().parent.parent
plt.rcParams.update({"figure.facecolor":"#111318","axes.facecolor":"#111318","text.color":"#f2f2f2","axes.edgecolor":"#555","axes.labelcolor":"#f2f2f2","xtick.color":"#bbb","ytick.color":"#bbb","font.size":10})
RED="#e63946"; TEAL="#2ec4b6"; AMBER="#f4a261"; SKY="#6cb4ee"
def save(fig,update,frames,out,fps=12):
    anim=FuncAnimation(fig,update,frames=frames,interval=1000//fps)
    out.parent.mkdir(parents=True,exist_ok=True)
    anim.save(out,writer=PillowWriter(fps=fps)); print("wrote",out)
def idx(n,frames): return max(2,int(n*(frames+1)/FRAMES))
FRAMES=44

import csv
rows=list(csv.DictReader(open(ROOT/"docs/figures/telemetry.csv")))
t=[float(r["elapsed_ms"])/1000 for r in rows]; temp=[float(r["filtered_c"]) for r in rows]; duty=[float(r["duty_pct"]) for r in rows]
fig,(a1,a2)=plt.subplots(2,1,sharex=True,figsize=(8,3.8))
fig.suptitle("FreeRTOS thermal control simulation run: temperature and fan duty")
for ax in (a1,a2): ax.grid(alpha=.25)
a1.set(ylabel="filtered temp (C)",xlim=(0,max(t)),ylim=(20,88))
for y in (30,50,75): a1.axhline(y,color=AMBER,ls=":",lw=1)
a2.set(xlabel="run time (s)",ylabel="fan duty (%)",ylim=(-4,108))
l1,=a1.plot([],[],color=RED,lw=2); l2,=a2.plot([],[],color=TEAL,lw=2)
def update(f):
    i=idx(len(t),f); l1.set_data(t[:i],temp[:i]); l2.set_data(t[:i],duty[:i]); return l1,l2
save(fig,update,FRAMES,ROOT/"docs/figures/simulation.gif")
