"""v7.3 S6 - final GUI polish: remove the residual threequarter temple/cranium ridge, blend the crown
and upper forehead bumps (THREE-QUARTER -> FRONT -> SIDE).  Real GUI Smooth/Draw strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's6_polish.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    s.view('threequarter'); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq')
    s.enter_sculpt(); s.ensure_symmetry(True); s.shot('s6_00_tq_before.png')
    s.set_brush('s', 'Smooth'); s.set_fields(size=126, strength=0.60)
    for pts, dur, why in [
        ([(252, 292), (275, 258), (298, 226), (312, 198)], 1.15, 'TQ temple-cranium groove blend (along) pass 1'),
        ([(252, 292), (275, 258), (298, 226), (312, 198)], 1.1, 'TQ temple-cranium groove blend (along) pass 2'),
        ([(236, 262), (280, 236), (328, 216)], 1.05, 'TQ groove blend across (upper)'),
        ([(262, 300), (300, 276), (336, 252)], 1.0, 'TQ groove blend across (lower)'),
    ]:
        print('%-52s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.set_brush('v', 'Draw'); s.set_direction('ADD'); s.set_fields(size=92, strength=0.22)
    print('%-52s changed=%s' % ('TQ fill groove', s.stroke([(268, 272), (286, 242), (300, 214)], dur=1.0, why='TQ Draw ADD fill temple groove')), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=104, strength=0.52)
    for pts, dur, why in [
        ([(258, 286), (282, 254), (302, 224), (316, 196)], 1.1, 'TQ blend after fill'),
        ([(300, 200), (340, 182), (386, 174)], 0.95, 'TQ upper cranium blend'),
    ]:
        print('%-52s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s6_01_tq_after.png')

    s.view('front'); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780; s.relock_frame('front')
    s.set_brush('s', 'Smooth'); s.set_fields(size=112, strength=0.48)
    for pts, dur, why in [
        ([(330, 222), (390, 200), (450, 200), (510, 222)], 1.05, 'front crown-top bumps blend'),
        ([(548, 286), (568, 316), (584, 350)], 1.0, 'front temple/skull side blend'),
        ([(552, 272), (540, 298), (528, 318)], 0.9, 'front upper temple blend'),
    ]:
        print('%-52s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s6_02_front_after.png')

    s.view('side'); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780; s.relock_frame('side')
    s.set_brush('s', 'Smooth'); s.set_fields(size=112, strength=0.46)
    for pts, dur, why in [
        ([(250, 170), (330, 150), (430, 148), (510, 172)], 1.1, 'side crown dome blend'),
        ([(530, 188), (556, 222), (566, 262)], 0.95, 'side forehead-crown transition blend'),
    ]:
        print('%-52s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('side done'); s.shot('s6_03_side_after.png')
    s.save(); s.snapshot('v73_s6_final.blend')
    print('S6_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
