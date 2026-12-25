"""v7.3 S4 - GUI sculpting: nose refinement + midface/cheeks + temple-ridge blend (priorities 3-4).
THREE-QUARTER: temple/cranium ridge blend, cheek lump smoothing, hollow softening, zygomatic plane, alar wing.
FRONT: dorsum definition, nasal side walls, tip, columella, alar wings, temple blend.  Real GUI strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's4_nose_cheeks.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    # ---------------- THREE-QUARTER ----------------
    s.view('threequarter'); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq')
    s.enter_sculpt(); s.ensure_symmetry(True); s.shot('s4_00_tq_before.png')
    s.set_brush('s', 'Smooth'); s.set_fields(size=116, strength=0.56)
    for pts, dur, why in [
        ([(258, 300), (278, 270), (298, 240), (310, 212)], 1.1, 'TQ temple-cranium ridge blend (along ridge)'),
        ([(258, 300), (278, 270), (298, 240), (310, 212)], 1.0, 'TQ temple-cranium ridge blend pass 2'),
        ([(240, 270), (285, 245), (330, 225)], 1.0, 'TQ temple ridge blend (across, upper)'),
        ([(300, 300), (328, 270), (342, 240)], 0.95, 'TQ temple ridge blend (inner side)'),
    ]:
        print('%-50s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.set_brush('v', 'Draw'); s.set_direction('ADD'); s.set_fields(size=80, strength=0.20)
    print('%-50s changed=%s' % ('TQ fill temple groove', s.stroke([(282, 262), (296, 238), (304, 216)], dur=0.9, why='TQ Draw ADD fill temple groove')), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=92, strength=0.48)
    print('%-50s changed=%s' % ('TQ blend after fill', s.stroke([(270, 286), (288, 260), (304, 232), (312, 210)], dur=1.0, why='TQ blend after temple fill')), flush=True)
    # cheek lumps smoothing
    s.set_fields(size=96, strength=0.50)
    for pts, dur, why in [
        ([(300, 470), (340, 490), (385, 500), (425, 500)], 1.0, 'TQ smooth cheek plane lumps (upper)'),
        ([(320, 520), (360, 540), (400, 548)], 0.95, 'TQ smooth cheek hollow lumps'),
        ([(330, 560), (370, 580), (405, 595)], 0.95, 'TQ smooth cheek/jaw boundary lumps'),
    ]:
        print('%-50s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    # soften gaunt hollow
    s.set_brush('v', 'Draw'); s.set_direction('ADD'); s.set_fields(size=70, strength=0.20)
    print('%-50s changed=%s' % ('TQ soften cheek hollow', s.stroke([(325, 520), (360, 538), (398, 545)], dur=0.95, why='TQ Draw ADD soften hollow')), flush=True)
    print('%-50s changed=%s' % ('TQ zygomatic lower border', s.stroke([(340, 482), (380, 474), (420, 466)], dur=0.9, why='TQ Draw ADD zygomatic lower border')), flush=True)
    s.set_fields(size=26, strength=0.22)
    print('%-50s changed=%s' % ('TQ alar wing ADD', s.stroke([(438, 488), (450, 496), (462, 502)], dur=0.8, why='TQ alar wing ADD')), flush=True)
    s.set_brush('i', 'Inflate'); s.set_direction('ADD'); s.set_fields(size=60, strength=0.28)
    print('%-50s changed=%s' % ('TQ zygomatic prominence', s.stroke([(322, 466), (358, 455), (398, 447), (432, 443)], dur=0.95, why='TQ Inflate zygomatic prominence')), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=60, strength=0.34)
    print('%-50s changed=%s' % ('TQ cheek-to-nose blend', s.stroke([(400, 480), (416, 496), (428, 510)], dur=0.9, why='TQ smooth cheek-to-nose transition')), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s4_01_tq_after.png')

    # ---------------- FRONT ----------------
    s.view('front'); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780; s.relock_frame('front'); s.ensure_symmetry(True)
    s.shot('s4_02_front_before.png')
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    plan = [
        (20, 0.24, [(398, 418), (398, 442), (399, 466), (399, 488)], 'front: nasal dorsum ridge ADD pass 1'),
        (18, 0.22, [(398, 432), (399, 456), (399, 480)], 'front: nasal dorsum ridge ADD pass 2'),
        (22, 0.20, [(382, 438), (384, 462), (386, 486), (384, 502)], 'front: lateral nasal wall ADD (dorsum edge, mirrored)'),
        (24, 0.26, [(398, 500), (398, 507), (398, 514)], 'front: nose tip ADD'),
        (16, 0.22, [(398, 519), (398, 525), (398, 531)], 'front: columella ADD'),
        (26, 0.24, [(447, 512), (452, 519), (448, 527)], 'front: alar wing ADD (mirrored)'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        print('%-62s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth'); s.set_fields(size=40, strength=0.28)
    print('%-62s changed=%s' % ('front: nose side blend', s.stroke([(382, 440), (385, 468), (386, 492), (381, 506)], dur=0.95, why='front: nose side wall blend')), flush=True)
    s.set_fields(size=100, strength=0.46)
    print('%-62s changed=%s' % ('front: temple/forehead blend', s.stroke([(548, 288), (566, 320), (578, 352)], dur=1.0, why='front: temple/forehead transition blend')), flush=True)
    print('%-62s changed=%s' % ('front: upper temple blend', s.stroke([(560, 274), (548, 298), (536, 316)], dur=0.9, why='front: upper temple transition blend')), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s4_03_front_after.png')
    s.save(); s.snapshot('v73_s4_nose_cheeks.blend')
    print('S4_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
