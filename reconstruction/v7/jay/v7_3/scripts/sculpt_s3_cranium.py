"""v7.3 S3 - GUI sculpting: cranium & forehead (priority 2).
SIDE: crown dome down/back, smooth crown; FRONT: upper-face width & temples, soft temporal line, forehead plane;
THREE-QUARTER: crown side rounding + temple blend.  Real GUI strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's3_cranium_forehead.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    # ---------------- SIDE ----------------
    s.view('side'); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780; s.relock_frame('side')
    s.enter_sculpt(); s.ensure_symmetry(True)
    s.shot('s3_00_side_before.png')
    s.set_brush('g', 'Grab'); s.set_fields(size=150, strength=0.50)
    print('crown top down     changed=%s' % s.stroke([(450, 147), (450, 153), (450, 160)], dur=0.65, why='side: crown top down (reduce dome height)'), flush=True)
    s.set_fields(size=140, strength=0.46)
    print('crown top-back down changed=%s' % s.stroke([(330, 152), (330, 159), (330, 167)], dur=0.65, why='side: top-back dome down/in'), flush=True)
    s.set_fields(size=120, strength=0.40)
    print('crown front-top    changed=%s' % s.stroke([(520, 180), (518, 186), (515, 192)], dur=0.6, why='side: front-top dome down (rounder forehead-crown transition)'), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=96, strength=0.46)
    print('crown smooth       changed=%s' % s.stroke([(280, 180), (360, 152), (450, 150), (520, 185), (556, 240)], dur=1.3, why='side: crown dome blend'), flush=True)
    s.nudge(); s.relock_frame('side done'); s.shot('s3_01_side_after.png')

    # ---------------- FRONT ----------------
    s.view('front'); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780; s.relock_frame('front')
    s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    for size, strength, pts, why in [
        (120, 0.46, [(562, 282), (555, 284), (547, 286)], 'front: upper-face width reduce @Z~1.49 (temple/skull side, mirrored)'),
        (112, 0.46, [(580, 334), (573, 336), (565, 338)], 'front: temple width reduce @Z~1.47'),
        (104, 0.42, [(590, 376), (583, 378), (576, 380)], 'front: temple width reduce @Z~1.455'),
        (140, 0.42, [(430, 178), (430, 186), (430, 194)], 'front: crown top slightly down'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-70s changed=%s' % (why, s.stroke(pts, dur=0.65, why=why)), flush=True); time.sleep(0.08)
    s.shot('s3_02_front_after_grabs.png')
    # soft temporal line + forehead plane blend
    s.set_brush('v', 'Draw'); s.set_direction('ADD'); s.set_fields(size=28, strength=0.18)
    print('temporal line ADD  changed=%s' % s.stroke([(558, 378), (565, 352), (568, 322), (561, 292)], dur=1.0, why='front: soft temporal line (lateral brow to forehead side)'), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=44, strength=0.34)
    print('temporal blend     changed=%s' % s.stroke([(556, 380), (566, 350), (570, 318), (562, 288)], dur=1.0, why='front: temporal line blend'), flush=True)
    s.set_fields(size=92, strength=0.42)
    print('temple-side smooth changed=%s' % s.stroke([(560, 286), (578, 330), (588, 372), (584, 404)], dur=1.1, why='front: temple transition blend'), flush=True)
    print('forehead plane bl. changed=%s' % s.stroke([(350, 270), (398, 250), (446, 252), (500, 270)], dur=1.1, why='front: forehead plane horizontal blend'), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s3_03_front_after.png')

    # ---------------- THREE-QUARTER ----------------
    s.view('threequarter'); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq')
    s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    for size, strength, pts, why in [
        (150, 0.44, [(310, 196), (319, 200), (328, 205)], 'TQ: upper cranium side rounding reduce'),
        (140, 0.42, [(262, 240), (270, 244), (278, 248)], 'TQ: cranium mid-side rounding reduce'),
        (120, 0.44, [(238, 296), (247, 299), (256, 302)], 'TQ: temple width reduce (near side, mirrored)'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-70s changed=%s' % (why, s.stroke(pts, dur=0.65, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth'); s.set_fields(size=100, strength=0.48)
    for pts, dur, why in [
        ([(268, 300), (292, 276), (318, 254), (344, 236)], 1.1, 'TQ temple/forehead blend upper'),
        ([(276, 282), (312, 262), (352, 250), (396, 246)], 1.0, 'TQ forehead side plane blend'),
        ([(250, 250), (290, 226), (335, 206)], 0.95, 'TQ cranium side blend'),
    ]:
        print('%-70s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s3_04_tq_after.png')
    s.save(); s.snapshot('v73_s3_cranium_forehead.blend')
    print('S3_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
