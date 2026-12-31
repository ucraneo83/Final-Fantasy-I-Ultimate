"""Floors whose squares only the extra dungeons have: the GBA's own pictures, reduced to a set of the NES: at most 127 tiles of
8 x 8, three palettes of three colours and black (one for each square of 16 x 16; the fourth is the text box's).
Needs numpy.  Used by soc.py; nothing of the output is committed."""
import struct
from collections import Counter

import numpy as np

from pack import pack                       # noqa: F401  (the same folder)
from soc_monsters import RGB

G_MAPS, G_TILESETS = 0x21F274, 0x21DC54
NES = np.array([[c >> 16, c >> 8 & 255, c & 255] for c in RGB], float)
WEIGHT = np.array([3, 6, 2.0]) ** .5        # (how much the eye sees of red, green, blue)
SEEN = NES * WEIGHT
USE = [k for k in range(0x3D) if k & 15 < 13 and k != 0x20]


class Art:
    """the pictures of a GBA tileset"""
    def __init__(s, g, lz, ts):
        p = [x & 0xFFFFFF for x in struct.unpack_from("<9I", g, G_TILESETS + 36 * ts)]
        s.sq, s.pic = struct.unpack_from("<4096H", lz(g, p[0]), 12), lz(g, p[1])
        s.pic = s.pic[8:] if len(s.pic) % 32 == 8 else s.pic[len(s.pic) % 32:]
        pal = struct.unpack_from("<128H", g, p[2] + 8)
        s.pal = np.array([[(c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8] for c in pal], float)

    def square(s, k):
        """16 x 16 x 3: the ground, and what is drawn over it"""
        out = np.zeros((16, 16, 3))
        for layer in (0, 16):
            c = (k >> 4) * 32 + (k & 15) + layer
            x, y = c % 32 * 2, c // 32 * 2
            for j in range(2):
                for i in range(2):
                    e = s.sq[(y + j) * 64 + x + i]
                    b = np.frombuffer(s.pic[32 * (e & 0x3FF):32 * (e & 0x3FF) + 32], np.uint8)
                    if len(b) < 32:
                        continue
                    px = np.stack([b & 15, b >> 4], 1).reshape(8, 8)
                    px = px[:, ::-1] if e & 0x400 else px
                    px = px[::-1] if e & 0x800 else px
                    at = out[8 * j:8 * j + 8, 8 * i:8 * i + 8]
                    at[px > 0] = s.pal[px[px > 0] + 16 * (e >> 12 & 7)]
        return out


# how colours are compared: how light they are, red against green, blue against yellow
M = np.array([[.51, 1.003, .187], [.8, -.8, 0], [-.35, -.35, .7]]).T
S = NES @ M

# palettes chosen by eye, by tileset: ground, water and stone share colours, so that the squares fit together
HAND = {52: [[0x08, 0x18, 0x07], [0x08, 0x18, 0x1C], [0x08, 0x18, 0x10]],          # the graves by the river
        57: [[0x17, 0x27, 0x37], [0x06, 0x16, 0x37], [0x07, 0x17, 0x37]],          # the ruins in the desert
        47: [[0x2B, 0x3B, 0x26], [0x2B, 0x21, 0x27], [0x16, 0x10, 0x30]],          # Whisperwind Cove
        55: [[0x00, 0x10, 0x30], [0x1B, 0x2B, 0x30], [0x01, 0x11, 0x10]],          # the ruined town
        56: [[0x0A, 0x1A, 0x2A], [0x2A, 0x21, 0x30], [0x0A, 0x31, 0x30]],          # the castle in the wood
        35: [[0x00, 0x10, 0x30], [0x2A, 0x21, 0x30], [0x16, 0x27, 0x30]],          # the town of canals
        59: [[0x21, 0x2C, 0x3C], [0x36, 0x2C, 0x3C], [0x1A, 0x10, 0x30]],          # the town on the water
        51: [[0x17, 0x37, 0x27], [0x10, 0x30, 0x1C], [0x10, 0x08, 0x18]],
        5: [[0x37, 0x17, 0x00], [0x37, 0x27, 0x17], [0x1C, 0x3B, 0x2B]],
        54: [[0x21, 0x11, 0x2B], [0x0B, 0x1B, 0x2B], [0x24, 0x2B, 0x3B]],          # the lake in the wood
        36: [[0x10, 0x37, 0x00], [0x06, 0x16, 0x37], [0x30, 0x00, 0x10]],
        37: [[0x10, 0x00, 0x37], [0x37, 0x00, 0x16], [0x10, 0x08, 0x37]],
        20: [[0x10, 0x08, 0x30], [0x16, 0x37, 0x06], [0x00, 0x10, 0x37]]}
# the ROM has no room for 127 tiles everywhere: these floors lose least with fewer
LIMIT = {37: 76, 39: 76, 46: 94, 20: 104, 5: 99, 53: 94, 54: 99, 50: 104, 36: 114, 56: 113}
HOUSES = 36, 37, 39, 20                  # around these nearly black is black


def reduce(pictures, count, limit=127, groups=3, seed=1, tries=8, hand=None, dark=False):
    """pictures {number: 16 x 16 x 3}, count {number: how often}: (palettes, {number: palette}, {number: 4 tiles 8 x 8 of 0-3})
    hand: the palettes, if they are chosen"""
    ids=sorted(pictures); X=np.stack([pictures[t].reshape(256,3)@M for t in ids]).astype(np.float32); w=np.array([count[t] for t in ids],float)**.5
    rng=np.random.default_rng(seed); black=S[0x0F]
    if dark:
        grey = lambda v: v @ np.array([[.3], [.59], [.11]])          # (and the dull red of the carpets is red)
        pictures = {t: np.where(v.max(2, keepdims=True) < 64, 0, np.clip(grey(v) + 1.5 * (v - grey(v)), 0, 255)) for t, v in pictures.items()}
        X=np.stack([pictures[t].reshape(256,3)@M for t in ids]).astype(np.float32)
    # each square as its few colours: distance of every dot to every colour of the NES
    U=S[USE].astype(np.float32); D=((X[:,:,None]-U[None,None])**2).sum(3); K=((X-black)**2).sum(2)
    sub=rng.choice(256,64,replace=False); Ds,Ks=D[:,sub],K[:,sub]
    best=None; feat=X.mean(1); near={}
    def fit(at,cur):
        d,k=Ds[at].reshape(-1,len(USE)),Ks[at].reshape(-1); q=np.repeat(w[at],64)
        if len(d)>6000:
            i=rng.choice(len(d),6000,p=q/q.sum()); d,k=d[i],k[i]; q=None
        for _ in range(3):
            old=list(cur)
            for i in range(3):
                rest=np.minimum.reduce([k]+[d[:,c] for j,c in enumerate(cur) if j!=i]); e=np.minimum(rest[:,None],d)
                cur[i]=int((e.sum(0) if q is None else (e*q[:,None]).sum(0)).argmin())
            if old==cur: break
        return cur
    for _ in range(tries):
        c=[int(rng.choice(len(ids),p=w/w.sum()))]
        while len(c)<groups:
            e=np.min([((feat-feat[i])**2).sum(1) for i in c],0)*w; c.append(int(rng.choice(len(ids),p=e/e.sum())))
        side=np.argmin([((feat-feat[i])**2).sum(1) for i in c],0); pals=[None]*groups
        for _ in range(10):
            for p in range(groups):
                at=np.where(side==p)[0]
                if len(at): pals[p]=fit(at,pals[p] or [int(x) for x in rng.choice(len(USE),3,replace=False)])
                elif pals[p] is None: pals[p]=[0,1,2]
            err=np.stack([np.minimum.reduce([K]+[D[:,:,c_] for c_ in p]).sum(1) for p in pals]); new=err.argmin(0)
            if (new==side).all(): break
            side=new
        total=(err.min(0)*w).sum()
        if best is None or total<best[0]: best=total,side.copy(),[list(p) for p in pals]
    _,side,pals=best; pals=[[USE[c] for c in p] for p in pals]
    if hand:
        pals=[list(p) for p in hand]; side=np.stack([np.minimum.reduce([K]+[D[:,:,USE.index(c_)] for c_ in p]).sum(1) for p in pals]).argmin(0)
    cells,use={},Counter()
    for i,t in enumerate(ids):
        P=np.stack([S[k] for k in [0x0F]+pals[side[i]]]); px=((X[i][:,None]-P[None])**2).sum(2).argmin(1).reshape(16,16).astype(np.uint8)
        cells[t]=[px[8*(q>>1):8*(q>>1)+8,8*(q&1):8*(q&1)+8].tobytes() for q in range(4)]
        for c in cells[t]: use[int(side[i]),c]+=count[t]
    same=alike(use,limit,pals)
    return pals,{t:int(side[i]) for i,t in enumerate(ids)},{t:[same[int(side[i]),c] for c in cells[t]] for i,t in enumerate(ids)}
def alike(use,limit,pals):
    """a tile becomes another only if that looks like it in its colours"""
    T=list(use); n=np.array([use[t] for t in T],float)
    if len({c for _,c in T})<=limit: return {t:t[1] for t in T}
    C=[np.stack([S[k] for k in [0x0F]+p]) for p in pals]
    V=np.stack([C[p][np.frombuffer(b,np.uint8)] for p,b in T]).reshape(-1,8,8,3).astype(np.float32); I=np.stack([np.frombuffer(b,np.uint8) for _,b in T])
    side=np.array([p for p,_ in T])
    # cost[a,b]: tile b shown with the shape of a (in b's palette)
    blur=lambda v:v.reshape(-1,4,2,4,2,3).mean((2,4))
    N=len(T); cost=np.zeros((N,N),np.float32); 
    for p in range(len(pals)):
        b=np.where(side==p)[0]
        if not len(b): continue
        W=C[p][I].reshape(N,8,8,3).astype(np.float32); Wb=blur(W).reshape(N,-1); Vb=blur(V[b]).reshape(len(b),-1); W=W.reshape(N,-1); Vv=V[b].reshape(len(b),-1)
        dist=lambda A,B:(A**2).sum(1)[:,None]+(B**2).sum(1)[None]-2*A@B.T
        cost[:,b]=np.maximum(0,dist(W,Vv)*.3+dist(Wb,Vb)*4*.7*2)
    np.fill_diagonal(cost,0); shape={}; g=np.array([shape.setdefault(c,len(shape)) for _,c in T]); G=len(shape); names=list(shape)
    A=np.zeros((G,N),np.float32); 
    for i in range(N): A[g[i]]=cost[i]
    A*=(n**.6)[None]
    B=np.zeros((G,G)); np.add.at(B.T,g,A.T)       # B[a,b]: all users of shape b get shape a
    own=B.copy(); alive=np.ones(G,bool); to=np.arange(G); np.fill_diagonal(own,1e18)
    for _ in range(G-limit):
        a,b=divmod(int(own.argmin()),G); to[to==b]=a; alive[b]=False
        own[:,a]+=np.where(own[:,b]>1e17,0,own[:,b]); own[a,a]=1e18; own[b]=1e18; own[:,b]=1e18
        for x in np.where(~alive)[0]: own[x]=1e18
    return {T[i]:names[to[g[i]]] for i in range(N)}


def squares(kinds, count, pals, side, cells, limit):
    """kinds (square, what it is to walk on): {kind: which one it becomes}, so that at most limit are left: the ones that look most alike"""
    C = [np.stack([S[k] for k in [0x0F] + list(p)]) for p in pals]
    look = lambda t: np.vstack([np.hstack([C[side[t]][np.frombuffer(c, np.uint8).reshape(8, 8)] for c in cells[t][q:q + 2]]) for q in (0, 2)])
    V = np.stack([look(k[0]) for k in kinds]).astype(np.float32)
    B = V.reshape(-1, 8, 2, 8, 2, 3).mean((2, 4)).reshape(len(kinds), -1)
    V = V.reshape(len(kinds), -1)
    far = lambda A: np.maximum(0, (A ** 2).sum(1)[:, None] + (A ** 2).sum(1)[None] - 2 * A @ A.T)
    D = far(V) * .3 + far(B) * 5
    what, n = np.array([hash(k[1]) for k in kinds]), np.array([count[k] for k in kinds], float)
    D[what[:, None] != what[None]] = 1e18
    np.fill_diagonal(D, 1e18)
    step = [i for i, k in enumerate(kinds) if k[1] == "step"]
    D[:, step], to, alive = 1e18, np.arange(len(kinds)), np.ones(len(kinds), bool)
    for _ in range(len(kinds) - limit):
        cost = D * (n ** .6)[None]                  # (b becomes a)
        cost[~alive], cost[:, ~alive] = 1e30, 1e30
        a, b = divmod(int(cost.argmin()), len(kinds))
        to[to == b], alive[b] = a, False
        n[a] += n[b]
    return {k: kinds[to[i]] for i, k in enumerate(kinds)}


def merge(use, limit):
    """tiles {bytes: how often}: which one each becomes, so that at most limit are left: the most alike first"""
    tiles = list(use)
    if len(tiles) <= limit:
        return {t: t for t in tiles}
    T, n = np.stack([np.frombuffer(b, np.uint8) for b in tiles]), np.array([use[b] for b in tiles], float)
    D = (T[:, None] != T[None]).sum(2) + np.abs(T[:, None].astype(int) - T[None]).sum(2) * .5
    np.fill_diagonal(D, 1e9)
    alive, to = np.ones(len(tiles), bool), np.arange(len(tiles))
    for _ in range(len(tiles) - limit):
        C = D * np.minimum(n[:, None], n[None]) ** .5
        C[~alive], C[:, ~alive] = 1e18, 1e18
        a, b = divmod(int(C.argmin()), len(tiles))
        a, b = (b, a) if n[a] < n[b] else (a, b)
        alive[b] = False
        to[to == b] = a
        n[a] += n[b]
    return {tiles[i]: tiles[to[i]] for i in range(len(tiles))}


def planes(cell):
    """64 values 0-3 as an NES tile"""
    r = [cell[8 * y:8 * y + 8] for y in range(8)]
    return bytes(sum((v >> p & 1) << 7 - x for x, v in enumerate(q)) for p in (0, 1) for q in r)
