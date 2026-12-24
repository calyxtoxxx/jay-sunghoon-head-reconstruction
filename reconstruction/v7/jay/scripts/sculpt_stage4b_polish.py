"""Stage 4b GUI sculpt (final blend & polish): Smooth away the hard Draw jawline crease and outer-eye
notches, round the chin, gentle Grab chin length trim. Front calibrated view, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage4b_polish.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt()
    s.shot('s4b_00_front_before.png')
    # ---- Smooth: blend hard edges left by Draw/clay ridges
    s.set_brush('s', 'Smooth'); s.ensure_symmetry(True); s.set_fields(size=88, strength=0.60)
    for pts, dur, why in [
        ([(536, 584), (508, 612), (476, 640), (452, 655)], 1.0, 'Smooth jawline border crease'),
        ([(536, 584), (508, 612), (476, 640)], 0.9, 'Smooth jawline crease pass 2'),
        ([(512, 424), (519, 421), (525, 428)], 0.6, 'Smooth outer eye corner notch'),
        ([(524, 438), (517, 436), (510, 440)], 0.6, 'Smooth outer lower eye corner'),
        ([(540, 512), (504, 533), (472, 551)], 0.9, 'Smooth cheek hollow upper edge'),
        ([(520, 541), (494, 556), (468, 570)], 0.8, 'Smooth cheek hollow lower edge'),
        ([(372, 676), (398, 684), (424, 676)], 0.8, 'Smooth chin bottom round'),
        ([(438, 380), (478, 372), (522, 372)], 0.7, 'Smooth brow ridge top'),
    ]:
        print('%-40s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.set_fields(size=70, strength=0.50)
    print('nose side blend changed=%s' % s.stroke([(378, 438), (382, 468), (385, 495), (378, 512)], dur=0.9, why='Smooth nasal wall to cheek blend'), flush=True)
    s.shot('s4b_01_front_after_smooth.png')
    # ---- Grab: final chin trim & taper check
    s.set_brush('g', 'Grab'); s.ensure_symmetry(True); s.set_fields(size=92, strength=0.50)
    print('chin trim changed=%s' % s.stroke([(398, 682), (398, 679), (398, 675)], dur=0.5, why='final chin length trim'), flush=True)
    s.nudge(); s.relock_frame('after stage4b')
    s.shot('s4b_02_front_final.png')
    s.save(); s.snapshot('v7_s5_final.blend')
    print('STAGE4B_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
