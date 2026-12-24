"""v7.1 P4 - final polish with real GUI sculpting: blend the residual threequarter temple/forehead
ridge, re-balance lip volume in the front view, light smoothing.  X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p4_polish.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735
    s.view('threequarter'); s.enter_sculpt(); s.ensure_symmetry(True)
    s.shot('p4_00_tq_before.png')
    s.set_brush('s', 'Smooth'); s.set_fields(size=112, strength=0.56)
    for pts, dur, why in [
        ([(262, 300), (282, 282), (302, 264), (322, 250)], 1.0, 'TQ blend temple-forehead ridge (upper)'),
        ([(258, 332), (278, 310), (298, 290), (318, 274)], 1.0, 'TQ blend temple-forehead ridge (lower)'),
        ([(280, 300), (320, 280), (362, 268), (400, 262)], 0.95, 'TQ blend ridge into forehead plane'),
        ([(300, 262), (318, 300), (322, 338)], 0.9, 'TQ vertical blend forehead-temple'),
        ([(330, 300), (350, 340), (352, 380)], 0.85, 'TQ near-side brow plane blend'),
    ]:
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.set_fields(size=84, strength=0.40)
    print('%-46s changed=%s' % ('TQ cheek plane blend', s.stroke([(318, 492), (356, 478), (400, 470), (436, 468)], dur=0.95, why='TQ cheekbone / cheek plane blend')), flush=True)
    s.nudge(); s.relock_frame('after TQ polish'); s.shot('p4_01_tq_after.png')

    # ---- FRONT: lip volume balance + mouth blend
    s.view('front'); s.cur_W, s.cur_H = 825, 780; s.relock_frame('front')
    s.shot('p4_02_front_before.png')
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('ADD'); s.set_fields(size=34, strength=0.30)
    print('upper lip ADD changed=%s' % s.stroke([(358, 574), (380, 569), (398, 568), (420, 570), (440, 576)], dur=0.95, why='front: upper lip volume ADD'), flush=True)
    print('lower lip ADD changed=%s' % s.stroke([(368, 594), (386, 599), (398, 600), (414, 599), (430, 594)], dur=0.9, why='front: lower lip volume ADD'), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=46, strength=0.30)
    print('lip blend     changed=%s' % s.stroke([(374, 585), (398, 587), (424, 585)], dur=0.75, why='front: lip line blend'), flush=True)
    s.set_fields(size=96, strength=0.46)
    print('temple blend  changed=%s' % s.stroke([(560, 318), (574, 345), (581, 375), (579, 402)], dur=1.0, why='front: temple transition blend'), flush=True)
    s.nudge(); s.relock_frame('after front polish'); s.shot('p4_03_front_after.png')
    s.save(); s.snapshot('v71_s5_final.blend')
    print('P4_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
