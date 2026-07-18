from VclSimuBackend.pymotionlib import BVHLoader
import numpy as np
from pathlib import Path

MOTION_DIR = Path(__file__).resolve().parent
bvh = BVHLoader.load(str(MOTION_DIR / 'physics_motion' / 'long_run.bvh'))
bvh = bvh.sub_sequence(2170, 2215)
# bvh = bvh.resample(60)
# bvh = bvh.flip(np.array([1,0,0]))
BVHLoader.save(bvh, str(MOTION_DIR / 'run_forward.bvh'))
