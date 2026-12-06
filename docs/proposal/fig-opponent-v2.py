import json,urllib.request,math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
plt.rcParams["font.family"]="Leelawadee UI"
w=json.load(urllib.request.urlopen("https://night-hunter-api.onrender.com/v1/params/latest"))["weights"]
cats=["stay","toward","away","side","hide","unhide"]
cols=["ห้องเดิม","เข้าหา","หนี","ข้าง","ซ่อน","ออก"]
keys=[f"{k}{b}" for k in ("room","hide") for b in range(4)]
rows=[("ห้อง " if k.startswith("room") else "ซ่อน ")+("3+" if k[-1]=="3" else k[-1]) for k in keys]
M=[[w[k][c] for c in cats] for k in keys]
cm=LinearSegmentedColormap.from_list("b",["#ffffff","#d6e0f5","#7f9dd8","#0b3fa8"])
fig,ax=plt.subplots(figsize=(4.4,4.6),dpi=300)
ax.imshow([[math.sqrt(v) for v in r] for r in M],cmap=cm,vmin=0,vmax=1,aspect="auto")
for i,r in enumerate(M):
  for j,v in enumerate(r):
    ax.text(j,i,f"{v*100:.0f}" if v>=0.005 else "·",ha="center",va="center",fontsize=13,color="white" if v>0.3 else "#1a1a1a")
ax.xaxis.tick_top()
ax.set_xticks(range(6),cols,fontsize=12)
ax.set_yticks(range(8),rows,fontsize=12)
ax.set_xticks([x-.5 for x in range(1,6)],minor=True); ax.set_yticks([y-.5 for y in range(1,8)],minor=True)
ax.grid(which="minor",color="white",linewidth=3); ax.tick_params(which="both",length=0)
ax.axhline(3.5,color="#1a1a1a",linewidth=1.5)
for s in ax.spines.values(): s.set_visible(False)
fig.tight_layout(); fig.savefig("opponent_heat2.png",facecolor="white")
