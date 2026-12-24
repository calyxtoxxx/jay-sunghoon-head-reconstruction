"""Stage 2 GUI sculpt: profile & silhouette corrections in the calibrated side view (Grab strokes)."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage2_profile.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780; s.calibrate()
    s.view('side')
    s.enter_sculpt()
    s.set_brush('g', 'Grab')
    s.ensure_symmetry(True)
    s.shot('s2_00_side_before.png')

    # --- upper lip + muzzle pull-back (largest profile error: ~10 mm forward)
    s.set_fields(size=110, strength=0.70)
    print('upper lip', s.stroke([(583, 556), (570, 557), (557, 558)], dur=0.65, why='pull upper lip/muzzle back to reference profile'), flush=True)
    s.shot('s2_01_side_after_lip_pull.png')
    # --- lower lip back
    s.set_fields(size=85, strength=0.62)
    print('lower lip', s.stroke([(567, 591), (559, 592), (551, 593)], dur=0.55, why='pull lower lip back'), flush=True)
    # --- subnasale / nasal base notch back
    s.set_fields(size=58, strength=0.62)
    print('subnasale', s.stroke([(592, 521), (581, 521), (571, 521)], dur=0.55, why='carve subnasale / nasal base back'), flush=True)
    # --- mentolabial fold & chin front slightly back (lower face protrusion)
    s.set_fields(size=95, strength=0.60)
    print('chin back', s.stroke([(553, 626), (548, 626), (543, 626)], dur=0.55, why='pull chin front back slightly (mentolabial fold)'), flush=True)
    # --- glabella / brow bossing back
    s.set_fields(size=125, strength=0.62)
    print('glabella', s.stroke([(593, 350), (584, 351), (576, 352)], dur=0.6, why='reduce brow/glabella bossing to reference profile'), flush=True)
    s.shot('s2_02_side_after_brow_pull.png')
    # --- upper forehead forward for a more vertical forehead
    s.set_fields(size=130, strength=0.62)
    print('forehead top fwd', s.stroke([(560, 247), (569, 246), (578, 245)], dur=0.6, why='bring upper forehead forward (more vertical profile)'), flush=True)
    # --- nose tip slightly forward (sharper tip)
    s.set_fields(size=52, strength=0.65)
    print('nose tip', s.stroke([(604, 496), (609, 496), (614, 496)], dur=0.5, why='nose tip forward to reference projection'), flush=True)
    s.nudge(); s.frame = s.detect_frame()
    s.shot('s2_03_side_after_profile_grab.png')
    s.blend_path = WORK_BLEND
    s.save(); s.snapshot('v7_s2_profile_grab.blend')
    # front check after symmetric profile strokes
    s.view('front'); s.cur_W, s.cur_H = 825, 780
    s.shot('s2_04_front_after_profile_grab.png')
    print('STAGE2_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
