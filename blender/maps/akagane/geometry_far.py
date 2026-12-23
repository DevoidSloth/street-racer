import numpy as np
from layout import *
def far_h(Q):
    h = natural(Q); g = np.arange(-1640, 1641, 8.); nz = noise((len(g), len(g)), 8., 420, 21, 6, True)*70+noise((len(g), len(g)), 8., 90, 22, 4)*8; v = map_coordinates(nz, [(Q[:, 1]+1640)/8, (Q[:, 0]+1640)/8], order=1); m = np.abs(Q).max(1); h = h+v*ss(455, 700, m); big = noise((900, 900), 1., 150, 3, 5, True)*16+noise((900, 900), 1., 40, 4, 4)*2.
    h += map_coordinates(big, [Q[:, 1]+449.5, Q[:, 0]+449.5], order=1, mode='nearest')*ss(560, 450, m); rd, ry, rw = river(Q); return np.minimum(h, ry-1.1+np.maximum(rd-rw, 0)*(.9))
