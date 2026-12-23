import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from pack import load; from layout import OUT, W
F = load(OUT+'flora.bin'); n = [k[:-3] for k in F if k.endswith('.b0')]; fig, ax = plt.subplots(3, 4, figsize=(20, 15)); ax = ax.ravel()
for a, k in zip(ax, n):
    b, l = F[k+'.b0'], F[k+'.l0']; P = b['p']; I = b['i'].reshape(-1, 3); a.triplot(P[:, 0], P[:, 1], I, lw=.4, color='k'); a.scatter(l['p'][:, 0], l['p'][:, 1], s=2, c=l['c'][:, 0], alpha=.35); a.set_aspect('equal'); a.set_title(k)
plt.tight_layout(); plt.savefig(W+'trees.png', dpi=55)
