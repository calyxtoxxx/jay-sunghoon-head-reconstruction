"""Stage 2d GUI sculpt: profile pass (reset from stage1 snapshot). Broad Grab strokes + Smooth to
avoid the ledge artefacts of the earlier narrow multi-stroke pass."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage2d_profile.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    print('side frame', [round(v,1) for v in s.frame], flush=True)
    s.shot('s2d_00_side_before.png')
    # nose tip forward
    s.set_fields(size=70, strength=0.70)
    print('nose tip', s.stroke([(596, 496), (602, 496), (608, 495)], dur=0.55, why='nose tip forward'), flush=True)
    # muzzle pull-back (broad)
    s.set_fields(size=150, strength=0.55)
    print('muzzle', s.stroke([(585, 568), (574, 570), (563, 572)], dur=0.65, why='broad muzzle / lips pull back'), flush=True)
    # chin back slightly
    s.set_fields(size=100, strength=0.55)
    print('chin', s.stroke([(560, 630), (553, 631), (546, 631)], dur=0.55, why='chin front back slightly'), flush=True)
    # brow bossing back (broad)
    s.set_fields(size=150, strength=0.50)
    print('brow', s.stroke([(588, 342), (578, 343), (568, 344)], dur=0.65, why='broad brow/glabella reduction'), flush=True)
    # forehead top forward
    s.set_fields(size=140, strength=0.55)
    print('forehead top', s.stroke([(556, 246), (563, 245), (570, 245)], dur=0.6, why='upper forehead forward'), flush=True)
    s.shot('s2d_01_side_after_grabs.png')
    # Smooth pass along the brow/forehead and muzzle transitions
    s.set_brush('s', 'Smooth')
    s.set_fields(size=115, strength=0.45)
    print('smooth forehead-brow', s.stroke([(572, 300), (584, 325), (583, 352), (570, 372)], dur=0.9, why='Smooth forehead/brow transition'), flush=True)
    print('smooth nose-lip', s.stroke([(566, 520), (572, 540), (568, 560), (560, 580)], dur=0.9, why='Smooth nasal base / lip transition'), flush=True)
    print('smooth lip-chin', s.stroke([(553, 590), (560, 605), (554, 622), (560, 638)], dur=0.9, why='Smooth lip / chin transition'), flush=True)
    s.nudge(); s.relock_frame('after stage2d')
    s.shot('s2d_02_side_after_smooth.png')
    s.save(); s.snapshot('v7_s2_profile_smooth.blend')
    print('STAGE2D_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
