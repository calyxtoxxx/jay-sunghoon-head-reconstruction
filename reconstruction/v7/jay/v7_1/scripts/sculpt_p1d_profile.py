"""v7.1 P1d - PROFILE sculpting session 4 (calibrated SIDE view): fill the remaining subnasale /
upper-lip-root concavity with Draw ADD (local, soft) and blend.  Real GUI strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p1d_side_nasalbase_fill.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.ensure_symmetry(True)
    s.shot('p1d_00_side_before.png')
    s.set_brush('g', 'Grab'); s.set_fields(size=50, strength=0.55)
    print('alar/upper-lip root grab changed=%s' % s.stroke([(578, 527), (584, 527), (590, 528)], dur=0.6, why='alar base / upper lip root forward (Grab)'), flush=True)
    s.set_brush('v', 'Draw'); s.set_direction('ADD'); s.set_fields(size=46, strength=0.30)
    print('fill upper lip root changed=%s' % s.stroke([(587, 528), (581, 537), (577, 546)], dur=0.85, why='Draw ADD fill subnasale / upper-lip root concavity'), flush=True)
    s.set_fields(size=40, strength=0.26)
    print('fill lip corner changed=%s' % s.stroke([(569, 562), (571, 568), (568, 574)], dur=0.7, why='Draw ADD fill upper-lip corner contour'), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=38, strength=0.30)
    print('blend changed=%s' % s.stroke([(584, 530), (579, 540), (575, 548)], dur=0.8, why='Smooth fill into nasal base / lip'), flush=True)
    s.nudge(); s.relock_frame('after p1d')
    s.shot('p1d_01_side_after_fill.png')
    s.save(); s.snapshot('v71_p1d_profile.blend')
    print('P1D_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
