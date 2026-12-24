"""v7.1 P3 - cranium & forehead refinement with real GUI sculpting in THREE views:
  threequarter: temple groove blend, crown dome reduction, cheek hollow / jaw crease softening,
                forehead dome blend, midface support;
  side:         forehead upper/mid projection back ~2 mm, forehead-brow blend, crown top down;
  front:        temple transition blend + slight temple convexity restore.
X symmetry ON, every stroke checksum-verified."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p3_cranium_forehead.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735
    s.view('threequarter'); s.enter_sculpt(); s.ensure_symmetry(True)
    s.shot('p3_00_tq_before.png')

    # ---------------- THREE-QUARTER ----------------
    s.set_brush('s', 'Smooth'); s.set_fields(size=96, strength=0.50)
    print('tq temple groove  changed=%s' % s.stroke([(258, 320), (278, 300), (298, 282), (318, 268)], dur=1.0, why='TQ temple groove blend (upper)'), flush=True)
    s.set_fields(size=96, strength=0.46)
    print('tq temple groove2 changed=%s' % s.stroke([(268, 352), (284, 332), (300, 312)], dur=0.9, why='TQ temple groove blend (lower)'), flush=True)
    s.set_fields(size=82, strength=0.34)
    print('tq hollow soften  changed=%s' % s.stroke([(322, 506), (355, 521), (392, 528)], dur=0.9, why='TQ soften cheek hollow'), flush=True)
    s.set_fields(size=60, strength=0.32)
    print('tq jaw crease     changed=%s' % s.stroke([(318, 572), (356, 596), (398, 616)], dur=0.9, why='TQ soften jawline crease'), flush=True)
    s.set_fields(size=100, strength=0.40)
    print('tq forehead dome  changed=%s' % s.stroke([(330, 270), (390, 250), (450, 248), (510, 262)], dur=1.0, why='TQ forehead dome horizontal blend'), flush=True)
    s.set_brush('g', 'Grab'); s.set_fields(size=150, strength=0.42)
    print('tq crown reduce   changed=%s' % s.stroke([(382, 168), (385, 175), (388, 182)], dur=0.65, why='TQ crown top down (reduce dome)'), flush=True)
    s.set_brush('v', 'Draw'); s.set_direction('ADD'); s.set_fields(size=56, strength=0.22)
    print('tq midface supp   changed=%s' % s.stroke([(345, 486), (385, 478), (425, 472)], dur=0.9, why='TQ cheek-top / midface support ADD'), flush=True)
    s.nudge(); s.relock_frame('after TQ part'); s.shot('p3_01_tq_after.png')

    # ---------------- SIDE ----------------
    s.view('side'); s.cur_W, s.cur_H = 735, 780; s.relock_frame('side')
    s.set_brush('g', 'Grab'); s.set_fields(size=84, strength=0.45)
    print('side forehead up  changed=%s' % s.stroke([(571, 271), (566, 272), (561, 272)], dur=0.6, why='side: forehead upper back ~5 px'), flush=True)
    print('side forehead mid changed=%s' % s.stroke([(576, 290), (571, 291), (566, 291)], dur=0.6, why='side: forehead mid back ~5 px'), flush=True)
    s.set_fields(size=140, strength=0.40)
    print('side crown down   changed=%s' % s.stroke([(470, 147), (470, 153), (470, 159)], dur=0.65, why='side: crown top down (reduce dome height)'), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=70, strength=0.38)
    print('side forehead bl. changed=%s' % s.stroke([(560, 262), (569, 285), (574, 308)], dur=0.9, why='side: blend forehead upper-mid'), flush=True)
    s.nudge(); s.relock_frame('after side part'); s.shot('p3_02_side_after.png')

    # ---------------- FRONT ----------------
    s.view('front'); s.cur_W, s.cur_H = 825, 780; s.relock_frame('front')
    s.set_brush('i', 'Inflate'); s.set_direction('ADD'); s.set_fields(size=80, strength=0.20)
    print('front temple infl changed=%s' % s.stroke([(566, 345), (576, 372), (580, 398)], dur=0.9, why='front: temple convexity restore (Inflation, soft)'), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=92, strength=0.46)
    print('front temple bl.  changed=%s' % s.stroke([(558, 330), (573, 360), (580, 390)], dur=1.0, why='front: temple transition blend'), flush=True)
    print('front temple bl2  changed=%s' % s.stroke([(586, 300), (592, 335), (594, 370), (590, 402)], dur=1.0, why='front: temple groove blend (outer)'), flush=True)
    s.nudge(); s.relock_frame('after front part'); s.shot('p3_03_front_after.png')
    s.save(); s.snapshot('v71_p3_cranium_forehead.blend')
    print('P3_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
