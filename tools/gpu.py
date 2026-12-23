#!/usr/bin/env python3
"""Run a GPU-heavy command (Blender render/bake, Chromium screenshots or perf) while holding the project-wide GPU lock.
usage: python3 tools/gpu.py <cmd...>     Do NOT wrap blender/cars.sh or build_cars.py: they take the same lock themselves."""
import fcntl, os, subprocess, sys, tempfile, time
f = open(os.path.join(tempfile.gettempdir(), 'neon-drift-gpu.lock'), 'w'); t = time.time()
fcntl.flock(f, fcntl.LOCK_EX); w = time.time()-t
if w > 1: print(f'[gpu lock: waited {w:.0f}s]', file=sys.stderr)
sys.exit(subprocess.call(sys.argv[1:]))
