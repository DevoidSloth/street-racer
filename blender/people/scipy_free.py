import numpy as np
from mathutils.kdtree import KDTree
def nearest_index(src, pts):
    k = KDTree(len(src)); [k.insert(p, i) for i, p in enumerate(src.tolist())]; k.balance(); return np.array([k.find(p)[1] for p in pts.tolist()])
