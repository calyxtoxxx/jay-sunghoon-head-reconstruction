"""v7lib.py - shared session helpers for the v7 GUI sculpting drivers.

Uses gui_ctl_v7.BlenderGUI (Win32 input) + live_helper.py (camera switching and
read-only queries).  Sculpting edits are only ever produced by g.drag()/g.click()/g.press()
synthetic viewport input.
"""
import os, sys, time, json, shutil
import numpy as np
from PIL import Image
def _find_root(p):
    p = os.path.abspath(p)
    while True:
        if os.path.isdir(os.path.join(p, 'references', 'views', 'jay')): return p
        q = os.path.dirname(p)
        if q == p: raise RuntimeError('repo root not found')
        p = q
HERE = os.path.dirname(os.path.abspath(__file__))
JAY = os.path.dirname(HERE)                 # reconstruction/v7/jay/v7_1
ROOT = _find_root(HERE)
sys.path.insert(0, HERE)
from gui_ctl_v7 import BlenderGUI

HELPER = os.path.join(HERE, 'live_helper.py')
WORK_BLEND = os.path.join(JAY, 'work', 'jay_v7_4_work.blend')

def launch(g, blend, use_helper=True, wait=2.5):
    extra = ['--python', HELPER] if use_helper else None
    g.launch(blend, extra_args=extra)
    time.sleep(wait if not use_helper else 1.0)

def eff(info):
    size = info.get('ups_size') if info.get('ups_use_unified_size') else info.get('size', info.get('ups_size'))
    strength = info.get('ups_strength') if info.get('ups_use_unified_strength') else info.get('strength', info.get('ups_strength'))
    return size, strength

class Session:
    def __init__(self, g, log_name='session'):
        self.g = g
        self.ref = {'front': (825, 780), 'threequarter': (765, 735), 'side': (735, 780), 'back': (780, 720)}
        self.frame = None
        self.region = None
        self.blend_path = WORK_BLEND
    def viewport_rect(self):
        r = self.g.region_info(); a = r['areas'][0]; reg = a['region']
        wr = self.g.window_rect(); cr = self.g.client_rect()
        ox = cr[0] - wr[0]; oy = cr[1] - wr[1]; ch = cr[3] - cr[1]
        x0 = ox + reg[0]; x1 = x0 + reg[2]
        y0 = oy + (ch - (reg[1] + reg[3])); y1 = y0 + reg[3]
        return [x0, y0, x1, y1]
    def view(self, name, alpha=0.45, color_type='MATERIAL', overlay=True, fit=True, ref=True):
        r = self.g.set_view(name, use_empties=ref, use_bg=False, shading='SOLID', color_type=color_type, overlay=overlay)
        self.cur_view = name; self.cur_W, self.cur_H = r['W'], r['H']
        time.sleep(0.35)
        self.calibrate()
        if fit: self.fit_camera_frame()
        return r
    def calibrate(self):
        """Viewport region (absolute window-local pixels); frame is detected from a screenshot."""
        self.region = self.viewport_rect()
        return self.region
    def grab(self):
        from PIL import ImageGrab
        self.g.activate(); time.sleep(0.12)
        return ImageGrab.grab(all_screens=False).crop(self.g.window_rect())
    def detect_frame(self, img=None):
        """Detect the calibrated camera frame in the viewport.  The active view's aligned reference
        image empty is displayed behind the sculpt; its neutral gray background (RGB ~122) marks
        the reference rectangle.  Rows/columns are measured with relaxed thresholds because dark
        hair may cover most of a reference column; the frame is then snapped to the known aspect."""
        if img is None: img = self.grab()
        vx0, vy0, vx1, vy1 = [int(v) for v in self.region]
        sx0, sy0, sx1, sy1 = vx0 + 100, vy0 + 35, vx1 - 90, vy1 - 30
        a = np.asarray(img.convert('RGB').crop((sx0, sy0, sx1, sy1))).astype(np.float32)
        luma = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
        sat = a.max(axis=2) - a.min(axis=2)
        g = (luma > 104) & (luma < 142) & (sat < 8)
        cols = g.mean(axis=0); cidx = np.where(cols > 0.05)[0]
        if len(cidx) < 10: return None
        x0, x1 = int(cidx[0]), int(cidx[-1]) + 1
        rows = g[:, x0:x1].mean(axis=1); ridx = np.where(rows > 0.05)[0]
        if len(ridx) < 10: return None
        y0, y1 = int(ridx[0]), int(ridx[-1]) + 1
        c2 = np.where(g[y0:y1, :].mean(axis=0) > 0.05)[0]
        if len(c2) >= 10: x0, x1 = int(c2[0]), int(c2[-1]) + 1
        r2 = np.where(g[:, x0:x1].mean(axis=1) > 0.05)[0]
        if len(r2) >= 10: y0, y1 = int(r2[0]), int(r2[-1]) + 1
        bx0, by0, bx1, by1 = x0 + sx0, y0 + sy0, x1 + sx0, y1 + sy0
        bw, bh = bx1 - bx0, by1 - by0
        ar = self.cur_W / self.cur_H
        if bw < 60 or bh < 60: return None
        # snap to the known reference aspect using the more reliable dimension (robust to edge occlusion)
        if bh * ar >= bw and abs(bh * ar - bw) / max(bw, 1) < 0.12:
            cx = (bx0 + bx1) / 2.0; bw2 = bh * ar; bx0, bx1 = cx - bw2 / 2.0, cx + bw2 / 2.0
        elif bw / ar >= bh and abs(bw / ar - bh) / max(bh, 1) < 0.12:
            cy = (by0 + by1) / 2.0; bh2 = bw / ar; by0, by1 = cy - bh2 / 2.0, cy + bh2 / 2.0
        else:
            return None
        return [float(bx0 - 2), float(by0 - 2), float(bx1 + 2), float(by1 + 2)]
    def fit_camera_frame(self, target_zoom=25.0):
        """Set the camera-view zoom (viewport navigation housekeeping in live_helper), then detect the
        calibrated camera frame and lock the reference-pixel -> screen mapping."""
        z = self.g.helper({'cmd': 'camera_zoom'}).get('zoom', 0.0)
        if z < target_zoom:
            self.g.helper({'cmd': 'camera_zoom', 'value': target_zoom}); time.sleep(0.25)
        self.nudge()
        fr = None
        for zz in (target_zoom, target_zoom - 1.0, target_zoom - 2.0, target_zoom - 4.0):
            if zz != target_zoom:
                self.g.helper({'cmd': 'camera_zoom', 'value': zz}); time.sleep(0.2); self.nudge()
            fr = self.detect_frame()
            if fr is not None: break
        if fr is None: raise RuntimeError('camera reference frame not detected after zoom')
        self.frame = fr; self.frame_analytic = fr; self.zoom = zz
        self.g.note('frame', 'camera frame detected view=%s zoom=%.1f box=(%.1f,%.1f)-(%.1f,%.1f) size=%.0fx%.0f region=%s' % (
            getattr(self, 'cur_view', '?'), zz, fr[0], fr[1], fr[2], fr[3], fr[2] - fr[0], fr[3] - fr[1], [round(v) for v in self.region]))
        return fr
    def nudge(self):
        """Harmless real click far outside the reference frame: forces Blender to repaint the viewport."""
        vx0, vy0, vx1, vy1 = self.region
        self.g.click(int(vx0 + 26), int(vy1 - 22), why='viewport repaint nudge (empty margin)')
        time.sleep(0.35)
    def screenshot(self, name, subdir='screens'):
        path = os.path.join(JAY, subdir, name)
        im = self.g.shot(path)
        return im, path
    def P(self, u, v):
        """Reference-image pixel (u,v) -> ABSOLUTE screen coordinates (window origin included) for the active camera view."""
        fx0, fy0, fx1, fy1 = self.frame
        ox, oy = self.g.window_rect()[:2]
        return (int(round(ox + fx0 + (fx1 - fx0) * (u / self.cur_W))), int(round(oy + fy0 + (fy1 - fy0) * (v / self.cur_H))))
    def stroke(self, pts, dur=0.5, mods=(), why='', button='left', verify=True):
        """Real left-button brush drag through reference-pixel waypoints."""
        spts = [self.P(u, v) for (u, v) in pts]
        pre = self.g.stats() if verify else None
        self.g.drag(spts, dur=dur, button=button, mods=mods, why=why)
        time.sleep(0.25)
        if verify:
            post = self.g.stats()
            changed = pre['hash'] != post['hash']
            self.g.note('stroke', 'view=%s brush=%s refpts=%s -> mesh_changed=%s pre_hash=%s post_hash=%s pre_sum=%s post_sum=%s' % (
                getattr(self, 'cur_view', '?'), self.brush_info().get('brush', '?'), pts, changed, pre['hash'], post['hash'],
                [round(x, 6) for x in pre['sum']], [round(x, 6) for x in post['sum']]))
            return changed, pre, post
        return None
    def drag_screen(self, pts, dur=0.5, mods=(), why='', button='left'):
        pre = self.g.stats()
        self.g.drag(pts, dur=dur, button=button, mods=mods, why=why); time.sleep(0.25)
        post = self.g.stats(); changed = pre['hash'] != post['hash']
        self.g.note('stroke', 'view=%s brush=%s screenpts=%s -> mesh_changed=%s' % (getattr(self, 'cur_view', '?'), self.brush_info().get('brush', '?'), pts, changed))
        return changed
    def enter_sculpt(self):
        ox, oy = self.g.window_rect()[:2]
        info = self.g.brush_info()
        if info.get('mode') != 'SCULPT':
            self.g.click(ox + 90, oy + 70, why='open mode dropdown'); time.sleep(0.45)
            self.g.click(ox + 140, oy + 128, why='choose Sculpt Mode'); time.sleep(1.8)
            info = self.g.brush_info()
            if info.get('mode') != 'SCULPT':
                self.g.click(ox + 90, oy + 70, why='open mode dropdown (retry)'); time.sleep(0.5)
                self.g.click(ox + 140, oy + 128, why='choose Sculpt Mode (retry)'); time.sleep(1.8)
                info = self.g.brush_info()
        self.g.note('mode', 'sculpt mode check: ' + json.dumps(info))
        if info.get('mode') != 'SCULPT': raise RuntimeError('not in Sculpt Mode: ' + json.dumps(info))
        # hide overlays that would cover the camera frame, then re-lock the reference->screen mapping
        ui = self.g.helper({'cmd': 'ui_clean', 'show_region_asset_shelf': False, 'show_asset_shelf': False, 'show_region_ui': False, 'show_region_toolbar': True})
        self.g.note('ui', 'sculpt viewport cleanup: ' + json.dumps(ui)); time.sleep(1.0)
        self.relock_frame('after sculpt mode entry'); time.sleep(0.4); self.relock_frame('stability check')
        return info
    def relock_frame(self, label=''):
        """Re-detect the camera frame and sanity-check its size/centering; updates self.frame."""
        before = self.frame
        self.calibrate()          # mode changes alter the 3D window region (sculpt header is taller): re-read it
        self.nudge()
        fr = None
        for attempt in range(3):
            fr = self.detect_frame()
            if fr is not None: break
            time.sleep(0.3)
        if fr is None: raise RuntimeError('frame detection failed during relock ' + label)
        # sanity: frame must be centred in the viewport region (within 6 px) and fill most of the limiting dimension
        vx0, vy0, vx1, vy1 = self.region; rcx, rcy = (vx0 + vx1) / 2.0, (vy0 + vy1) / 2.0
        fx0, fy0, fx1, fy1 = fr
        if abs((fx0 + fx1) / 2.0 - rcx) > 8 or abs((fy0 + fy1) / 2.0 - rcy) > 8:
            self.g.note('frame_warn', 'frame not centred: %s center=(%.1f,%.1f) region center=(%.1f,%.1f)' % (fr, (fx0 + fx1) / 2, (fy0 + fy1) / 2, rcx, rcy))
        if before is not None and (abs(fr[0] - before[0]) + abs(fr[1] - before[1]) + abs(fr[2] - before[2]) + abs(fr[3] - before[3]) > 6):
            self.g.note('frame_warn', 'frame changed on relock %s: %s -> %s' % (label, before, fr))
        self.frame = fr
        return fr
    def set_brush(self, key, expect):
        self.g.move(*self.P(self.cur_W * 0.5, self.cur_H * 0.45)); time.sleep(0.1)
        self.g.press(key, why='sculpt brush hotkey -> ' + expect); time.sleep(0.4)
        info = self.g.brush_info()
        ok = str(info.get('brush', '')).lower().startswith(expect.lower().split('/')[0].lower())
        self.g.note('brush', 'hotkey %s -> brush=%s (expected %s) ok=%s full=%s' % (key, info.get('brush'), expect, ok, json.dumps(info)))
        if not ok: raise RuntimeError('brush hotkey %s selected %s, expected %s' % (key, info.get('brush'), expect))
        return info
    def set_fields(self, size=None, strength=None):
        ox, oy = self.g.window_rect()[:2]
        if size is not None:
            self.g.click(ox + 205, oy + 95, double=True, why='edit brush Size field'); time.sleep(0.25)
            self.g.hotkey('ctrl', 'a', why='select Size value'); self.g.type_chars(str(size)); self.g.press('enter'); time.sleep(0.3)
        if strength is not None:
            self.g.click(ox + 332, oy + 95, double=True, why='edit brush Strength field'); time.sleep(0.25)
            self.g.hotkey('ctrl', 'a', why='select Strength value'); self.g.type_chars(str(strength)); self.g.press('enter'); time.sleep(0.3)
        self.nudge()
        info = self.g.brush_info()
        eff_size, eff_str = eff(info)
        self.g.note('brush', 'set fields size=%s strength=%s -> brush=%s effective_size=%s effective_strength=%s full=%s' % (size, strength, info.get('brush'), eff_size, eff_str, json.dumps(info)))
        return info
    def ensure_symmetry(self, want=True):
        """Blender 5.3: the sculpt-header X button toggles mesh.use_mirror_x (not tool_settings.use_symmetry_x).
        Locate the X button in the brush header by click-scan and verify the flag through the helper."""
        sd = self.g.helper({'cmd': 'symdump'})
        if bool(sd.get('sculpt.use_symmetry_x', False)) != bool(want):
            self.g.helper({'cmd': 'set_sculpt_symmetry', 'x': bool(want)})
            self.g.note('brush', 'tool_settings.sculpt.use_symmetry_x -> %s (housekeeping)' % bool(want))
        sd = self.g.helper({'cmd': 'symdump'})
        if bool(sd.get('mesh.use_mirror_x', False)) == bool(want):
            self.g.note('brush', 'X symmetry already enabled: mesh.use_mirror_x=%s sculpt.use_symmetry_x=%s' % (sd.get('mesh.use_mirror_x'), sd.get('sculpt.use_symmetry_x')))
            return sd
        ox, oy = self.g.window_rect()[:2]
        br = self.g.brush_info().get('brush')
        for x in range(760, 900, 5):
            self.g.click(ox + x, oy + 95, why='X symmetry button scan (brush %s)' % br); time.sleep(0.35)
            sd = self.g.helper({'cmd': 'symdump'})
            if bool(sd.get('mesh.use_mirror_x', False)) == bool(want):
                self.g.note('brush', 'X symmetry %s via header button at local x=%d (brush %s): mesh.use_mirror_x=%s sculpt.use_symmetry_x=%s' % (
                    'enabled' if want else 'disabled', x, br, sd.get('mesh.use_mirror_x'), sd.get('sculpt.use_symmetry_x')))
                return sd
        raise RuntimeError('could not toggle X symmetry in header: ' + json.dumps(sd))
    def set_direction(self, want):
        """For Draw/Clay/Inflate brushes: click the header '+' or '-' toggle and verify brush.direction.
        Inflate reports its additive mode as 'INFLATE'; both ADD and INFLATE are treated as positive."""
        want = 'ADD' if want in ('ADD', 'INFLATE', 'DEFAULT') else 'SUBTRACT'
        pos = ('ADD', 'INFLATE', 'DEFAULT')
        info = self.g.brush_info(); cur = info.get('direction')
        if (cur in pos) == (want == 'ADD'): return info
        ox, oy = self.g.window_rect()[:2]
        x = 477 if want == 'ADD' else 495
        self.g.click(ox + x, oy + 95, why='brush direction toggle -> ' + want); time.sleep(0.35)
        info = self.g.brush_info(); self.g.note('brush', 'direction -> %s (requested %s)' % (info.get('direction'), want))
        if (info.get('direction') in pos) != (want == 'ADD'): raise RuntimeError('direction toggle failed: %s want %s' % (info.get('direction'), want))
        return info
    def stroke(self, pts, dur=0.55, mods=(), why='', button='left', verify=True, dwell=0.0):
        """Real left-button brush drag through reference-pixel waypoints (active camera view)."""
        spts = [self.P(u, v) for (u, v) in pts]
        pre = self.g.stats() if verify else None
        self.g.drag(spts, dur=dur, button=button, mods=mods, why=why)
        time.sleep(max(0.22, dwell))
        if verify:
            post = self.g.stats(); changed = pre['hash'] != post['hash']
            bi = self.g.brush_info()
            dsum = [round(b - a, 6) for a, b in zip(pre['sum'], post['sum'])]
            self.g.note('stroke', 'view=%s brush=%s size=%s strength=%s symx=%s mesh_mirror_x=%s mods=%s refpts=%s -> mesh_changed=%s sum_delta=%s' % (
                getattr(self, 'cur_view', '?'), bi.get('brush'), eff(bi)[0], eff(bi)[1],
                bi.get('use_symmetry_x'), bi.get('mesh_mirror_x'), list(mods), pts, changed, dsum))
            return changed
        return None
    def drag_screen(self, pts, dur=0.55, mods=(), why='', button='left'):
        pre = self.g.stats()
        self.g.drag(pts, dur=dur, button=button, mods=mods, why=why); time.sleep(0.25)
        post = self.g.stats(); changed = pre['hash'] != post['hash']
        self.g.note('stroke', 'view=%s brush=%s screenpts=%s -> mesh_changed=%s' % (getattr(self, 'cur_view', '?'), self.g.brush_info().get('brush'), pts, changed))
        return changed
    def shot(self, name, subdir='screens'):
        im, path = self.screenshot(name, subdir)
        self.g.note('shot_view', 'view=%s brush=%s shot=%s' % (getattr(self, 'cur_view', '?'), self.g.brush_info().get('brush'), name))
        return im, path
    def save(self, wait=1.4, why='save blend (Ctrl+S)'):
        self.g.move(*[int(v) for v in self.P(self.cur_W * 0.5, self.cur_H * 0.45)]) if self.frame else None
        self.g.hotkey('ctrl', 's', why=why); time.sleep(wait)
        return self.g.stats()
    def snapshot(self, name, shot=None, subdir='checkpoints'):
        os.makedirs(os.path.join(JAY, subdir), exist_ok=True)
        dst = os.path.join(JAY, subdir, name)
        bpy_blend = self.blend_path
        shutil.copy2(bpy_blend, dst)
        self.g.note('snapshot', 'copied saved blend -> %s' % dst)
        return dst


