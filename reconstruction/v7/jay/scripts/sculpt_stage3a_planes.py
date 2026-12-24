"""Stage 3a GUI sculpt: facial planes in calibrated FRONT view.
Brushes: Grab (eye rims, alae, chin), Clay Strips ADD (brow ridge, orbital rim, cheekbones, nose bridge),
Draw (bridge/tip ADD, buccal hollow SUBTRACT). X symmetry ON for all bilateral strokes."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage3a_planes_front.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt()
    print('front frame', [round(v,1) for v in s.frame], flush=True)
    s.shot('s3a_00_front_before.png')

    # ---------- 1. eye opening: narrow the oversized sockets with Grab ----------
    s.set_brush('g', 'Grab'); s.ensure_symmetry(True); s.set_fields(size=58, strength=0.62)
    for i, (pts, why) in enumerate([
        ([(480, 403), (480, 408), (480, 413)], 'upper socket rim down (centre)'),
        ([(459, 406), (459, 411), (460, 415)], 'upper socket rim down (inner)'),
        ([(501, 406), (501, 411), (501, 415)], 'upper socket rim down (outer)'),
        ([(480, 460), (480, 455), (480, 449)], 'lower socket rim up (centre)'),
        ([(459, 457), (459, 452), (460, 447)], 'lower socket rim up (inner)'),
        ([(501, 457), (501, 452), (501, 447)], 'lower socket rim up (outer)'),
    ]):
        print('rim %d %-36s changed=%s' % (i, why, s.stroke(pts, dur=0.5, why=why)), flush=True)
    s.shot('s3a_01_front_after_eye_rims.png')

    # ---------- 2. alae narrowing + chin shape with Grab ----------
    s.set_fields(size=42, strength=0.66)
    print('alae', s.stroke([(446, 519), (440, 518), (434, 517)], dur=0.5, why='nasal ala inward (narrow nose)'), flush=True)
    s.set_fields(size=34, strength=0.60)
    print('alar base', s.stroke([(432, 530), (427, 531), (422, 531)], dur=0.45, why='alar base inward'), flush=True)
    s.set_fields(size=80, strength=0.55)
    print('chin shorten', s.stroke([(398, 684), (398, 679), (398, 675)], dur=0.5, why='shorten overly pointed chin tip'), flush=True)
    s.set_fields(size=70, strength=0.5)
    print('chin widen', s.stroke([(432, 662), (437, 661), (442, 660)], dur=0.45, why='soften chin side / widen slightly'), flush=True)

    # ---------- 3. brow ridge + orbital rim + cheekbones with Clay Strips ----------
    s.set_brush('c', 'Clay Strips'); s.ensure_symmetry(True); s.set_direction('ADD')
    s.set_fields(size=46, strength=0.50)
    print('brow ridge', s.stroke([(450, 388), (474, 379), (506, 372), (538, 376), (562, 388)], dur=0.9, why='Clay Strips brow ridge'), flush=True)
    print('brow ridge 2', s.stroke([(462, 392), (490, 384), (522, 379), (548, 384)], dur=0.8, why='Clay Strips brow ridge second pass'), flush=True)
    s.set_fields(size=34, strength=0.38)
    print('upper lid', s.stroke([(452, 404), (476, 397), (506, 397), (532, 404)], dur=0.85, why='Clay Strips upper eyelid/orbital rim mass'), flush=True)
    print('lower lid', s.stroke([(456, 448), (480, 443), (506, 443), (528, 447)], dur=0.8, why='Clay Strips lower orbital rim'), flush=True)
    s.set_fields(size=48, strength=0.46)
    print('zygo arch', s.stroke([(448, 480), (486, 468), (528, 458), (572, 450)], dur=0.9, why='Clay Strips zygomatic arch'), flush=True)
    print('cheekbone', s.stroke([(452, 494), (486, 482), (524, 471)], dur=0.8, why='Clay Strips cheekbone body'), flush=True)
    s.shot('s3a_02_front_after_clay_ridges.png')

    # ---------- 4. nose bridge with Clay Strips ----------
    s.set_fields(size=26, strength=0.36)
    print('nasal wall', s.stroke([(377, 432), (380, 456), (384, 480), (384, 502)], dur=0.8, why='Clay Strips lateral nasal wall (bridge slimming)'), flush=True)
    print('nasal wall 2', s.stroke([(376, 440), (380, 465), (383, 488)], dur=0.7, why='Clay Strips lateral nasal wall second pass'), flush=True)

    # ---------- 5. Draw: bridge/tip ADD, buccal hollow SUBTRACT ----------
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('ADD')
    s.set_fields(size=24, strength=0.30)
    print('bridge draw', s.stroke([(398, 424), (398, 450), (399, 478), (399, 498)], dur=0.8, why='Draw nasal bridge ADD'), flush=True)
    s.set_fields(size=28, strength=0.34)
    print('tip draw', s.stroke([(398, 502), (398, 509), (398, 515)], dur=0.5, why='Draw nose tip ADD'), flush=True)
    s.shot('s3a_03_front_after_bridge.png')
    # buccal hollow
    s.set_direction('SUBTRACT'); s.set_fields(size=62, strength=0.30)
    print('hollow 1', s.stroke([(545, 516), (512, 534), (480, 552)], dur=0.8, why='Draw SUBTRACT buccal hollow'), flush=True)
    print('hollow 2', s.stroke([(528, 540), (498, 558), (470, 572)], dur=0.8, why='Draw SUBTRACT buccal hollow second pass'), flush=True)
    s.nudge(); s.relock_frame('after stage3a')
    s.shot('s3a_04_front_after_planes.png')
    s.save(); s.snapshot('v7_s3a_planes_front.blend')
    print('STAGE3A_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
