"""The bridge north of Cornelia (soc.py: SCENE), drawn by what things are: water, grass, stone and wood have colours of their own.  (Up to
build 34 it was reduced like the other floors: planks in the colours of the water, pieces of pillars in the broken planks.)
Left out: the chains and flags of the finished bridge (no palette has their colours beside grass or stone) and the shadows.
Needs numpy."""
from collections import Counter

import numpy as np

BLUE = 0x11
PAL = [[0x1A, 0x2A, BLUE], [BLUE, 0x10, 0x30], [0x07, 0x17, BLUE]]           # grass, stone, wood; each with the water


def mat(px):
    """what a dot is: (k)black, (w)ater, (g)rass, w(o)od, (s)tone; and how light"""
    r,g_,b=px; l=.3*r+.59*g_+.11*b
    if l<44: return 'k',l
    if b>r+70 and b>g_+45: return 'w',l
    if g_>r+18 and g_>b+18: return 'g',l
    if r>b+35: return 'o',l
    return 's',l

TOWER={16,17,18,19,20,21,35,36,37,22,23,24,3,9,4,38,40,1,2,32,33,34}
CHAIN={193,195,197,198,200,201,203,204,210,212,216,217,219,220}
def cell(p16,t):
    M=[[mat(p16[y,x]) for x in range(16)] for y in range(16)]
    c=Counter(m for r in M for m,_ in r)
    p=1 if t in TOWER else 2 if c['o']>40 else 0 if c['g']>95 else 1
    out=np.zeros((16,16),np.uint8)
    for y in range(16):
        for x in range(16):
            m,l=M[y][x]
            if m=='w' and t in TOWER and y>1 and t not in (16,17,18,1,2,32,33,34): m='k'
            if p==0: v={'w':3,'g':1 if l<112 else 2,'s':1,'o':1,'k':1}[m]
            elif p==1: v={'w':1,'g':2,'s':0 if l<62 else 2 if l<165 else 3,'o':2,'k':0}[m]
            else: v={'w':3,'o':0 if l<70 else 1 if l<135 else 2,'g':1,'s':0 if l<120 else 1,'k':0}[m]
            out[y,x]=v
    return p,out,c
EDGE={74:5,78:6,92:5,15:8}
WATER=np.ones((16,16),np.uint8)
for y,x,l in ((3,2,3),(4,5,2),(10,9,3),(11,12,2),(6,12,2),(13,3,2)): WATER[y,x:x+l]=2
def merge2(use,limit):
    """as soc_art.merge, never from one palette to another"""
    T=list(use); X=np.stack([np.frombuffer(b,np.uint8) for _,b in T]); P=np.array([p for p,_ in T]); n=np.array([use[t] for t in T],float)
    val={0:[0,2,5,3],1:[0,2.5,4,6],2:[0,2.5,5,2]}
    V=np.stack([np.array(val[p])[x] for (p,_),x in zip(T,X)]).reshape(-1,8,8)
    B=np.stack([V[:,y//2*2:y//2*2+2,x//2*2:x//2*2+2].mean((1,2)) for y in (0,2,4,6) for x in (0,2,4,6)],1)
    D=(B[:,None]-B[None])**2; D=D.sum(2)*4+((V.reshape(len(T),-1)[:,None]-V.reshape(len(T),-1)[None])**2).sum(2)*.35
    W=np.stack([(x==(1 if p==1 else 3))&(p!=9) for (p,_),x in zip(T,X)])       # where it is water
    D=D+(W[:,None]!=W[None]).sum(2)*30
    D[P[:,None]!=P[None]]=1e9; np.fill_diagonal(D,1e9)
    alive=np.ones(len(T),bool); to=np.arange(len(T))
    while len({T[i][1] for i in np.where(alive)[0]})>limit:
        C=D*np.minimum(n[:,None],n[None])**.7; C[~alive]=1e18; C[:,~alive]=1e18
        a,b=divmod(int(C.argmin()),len(T)); a,b=(b,a) if n[a]<n[b] else (a,b)
        alive[b]=False; to[to==b]=a; n[a]+=n[b]
    return {T[i]:T[to[i]][1] for i in range(len(T))}
CANON={7:6,43:45,46:45,30:45,42:45,25:45,41:45,54:55,56:55,58:57,59:57,52:55,53:57,83:87,84:76,86:74,47:27,31:26,39:27,202:27,218:26,204:27,219:27,12:11,68:69,
  192:19,194:35,196:22,199:3,208:21,209:37,211:24,215:40}
CANON.update({k: 45 for k in CHAIN if k not in (204, 219)})
def scene(square, look, limit=127):
    """square(t): 16 x 16 x 3, look {t: how often}: as soc_art.reduce"""
    side,cells={},{}
    for t in look:
        p,o,c=cell(square(CANON.get(t,t)),CANON.get(t,t)); side[t]=p
        if c['w']>215:                # open water: small waves of our own
            o=WATER
        elif c['g']>240: o=np.full((16,16),2,np.uint8); o[[1,2,2,5,6,9,10,10,13,14],[3,4,11,8,14,1,6,12,10,3]]=1
        k=CANON.get(t,t)
        if k in EDGE:                 # beside a pillar: its edge, then open water (on the GBA the shadow of the pillar)
            o=o.copy(); o[:,EDGE[k]:]=WATER[:,EDGE[k]:]
        if k==2:
            o[:8,6:]=WATER[:8,6:]
        if p and k!=6 and c['w']:     # drops of light on the water: no more than specks here
            wet=1 if p==1 else 3; seen=np.zeros((16,16),bool)
            for y in range(16):
                for x in range(16):
                    if seen[y,x] or o[y,x]==wet: continue
                    part=[(y,x)]; seen[y,x]=True
                    for v,u in part:
                        for q in ((v+1,u),(v-1,u),(v,u+1),(v,u-1)):
                            if 0<=q[0]<16 and 0<=q[1]<16 and not seen[q] and o[q]!=wet: seen[q]=True; part.append(q)
                    if len(part)<7 and k not in TOWER and k not in EDGE:
                        for q in part: o[q]=wet
        if k in (11,208):             # the shore
            p=side[t]=0; o=np.full((16,16),2,np.uint8)
            for x,h in enumerate((7,8,6,5,7,8,8,6,4,6,8,7,5,6,8,8)): o[:h,x]=3; o[h,x]=1
            o[12,[3,11]]=1
        cells[t]=[o[8*(q>>1):8*(q>>1)+8,8*(q&1):8*(q&1)+8].tobytes() for q in range(4)]
    use=Counter()
    for t,c in cells.items():
        for q in c: use[side[t],q]+=look[t]
    same=merge2(use,limit)
    return PAL,side,{t:[same[side[t],q] for q in c] for t,c in cells.items()}
