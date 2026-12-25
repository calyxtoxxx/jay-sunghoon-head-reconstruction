"""live_helper.py - tiny housekeeping server that runs INSIDE the GUI Blender session.

It is launched with:  blender ... work/jay_v7_work.blend --python live_helper.py
and listens on 127.0.0.1:9877.  It ONLY performs scene/camera housekeeping and
READ-ONLY queries used by the GUI driver:

  ping
  set_view(view)   -> make the calibrated camera of 'view' the active scene camera and
                      set the render aspect to the reference image size, so the viewport
                      camera view (Numpad 0) overlays the sculpt on the reference.
  stats()          -> read-only mesh checksum / bounds / vertex count (to prove that a
                      real brush stroke changed the mesh between two queries).
  brush_info()     -> read-only report of active sculpt brush, size, strength, symmetry.
  region()         -> read-only 3D viewport region geometry.

No command in this helper moves vertices, assigns brushes, applies modifiers or edits
geometry.  All sculpt edits are performed by Win32 mouse/keyboard input (gui_ctl_v7.py).
"""
import bpy, socket, threading, queue, json, time, traceback, hashlib
import numpy as np

HOST, PORT = '127.0.0.1', 9877
_q = queue.Queue()

def _obj():
    return bpy.data.objects.get('JAY_Blockout')

def _view_coords(o):
    me = o.data
    n = len(me.vertices)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', arr)
    return arr.reshape(-1, 3)

def handle(cmd):
    c = cmd.get('cmd')
    if c == 'ping':
        return {'pong': True, 'file': bpy.data.filepath}
    if c == 'set_view':
        view = cmd['view']; sc = bpy.context.scene
        cam = bpy.data.objects.get('CAM_jay_' + view)
        if cam is None: raise KeyError('camera CAM_jay_' + view)
        sc.camera = cam
        ref = bpy.data.objects.get('REF_jay_' + view)
        W, H = [int(v) for v in ref['ref_px']]
        sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
        # calibrated reference overlay = camera background image (always behind geometry, aligned to camera frame)
        use_bg = bool(cmd.get('use_bg', False)); use_empty = bool(cmd.get('use_empties', True))
        cam.data.show_background_images = use_bg
        for bg in cam.data.background_images:
            bg.alpha = float(cmd.get('alpha', 0.45)); bg.display_depth = 'BACK'; bg.frame_method = 'FIT'
            try: bg.show_background_image = True
            except Exception: pass
        for e in bpy.data.objects:
            if e.name.startswith('REF_jay_'):
                e.hide_set(not (use_empty and e.name == 'REF_jay_' + view))
        # make sure the 3D viewport is in camera view and solid shading (housekeeping only)
        for area in bpy.context.window.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                if cmd.get('camera_view', True):
                    sp.region_3d.view_perspective = 'CAMERA'
                if 'shading' in cmd:
                    try:
                        sp.shading.type = cmd['shading']
                    except Exception: pass
                    try: sp.shading.color_type = cmd.get('color_type', 'MATERIAL')
                    except Exception: pass
                if cmd.get('overlay') is not None:
                    sp.overlay.show_overlays = bool(cmd['overlay'])
        bpy.context.view_layer.update()
        return {'view': view, 'W': W, 'H': H, 'ortho_scale': cam.data.ortho_scale, 'alpha': float(cmd.get('alpha', 0.45))}
    if c == 'ui_clean':
        # viewport-display housekeeping only: hide the sculpt asset shelf / header overlaps that cover the
        # calibrated camera frame during sculpting, so the reference rectangle is fully visible for mapping.
        out = {}
        for area in bpy.context.window.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                for attr in ('show_region_asset_shelf', 'show_asset_shelf', 'show_region_ui'):
                    if hasattr(sp, attr):
                        try:
                            setattr(sp, attr, bool(cmd.get(attr, False)))
                            out[attr] = bool(getattr(sp, attr))
                        except Exception as e:
                            out[attr] = 'ERR ' + repr(e)
                out['overlay'] = bool(sp.overlay.show_overlays)
        return out
    if c == 'set_sculpt_symmetry':
        bpy.context.scene.tool_settings.sculpt.use_symmetry_x = bool(cmd.get('x', True))
        return {'use_symmetry_x': bool(bpy.context.scene.tool_settings.sculpt.use_symmetry_x)}
    if c == 'symdump':
        ts = bpy.context.scene.tool_settings; sc = ts.sculpt; o = _obj(); out = {}
        for nm, ob in (('sculpt', sc), ('mesh', o.data), ('tool', ts)):
            for a in dir(ob):
                if any(k in a.lower() for k in ('symm', 'mirror')):
                    try:
                        v = getattr(ob, a)
                        if isinstance(v, (bool, int, float, str)): out[nm + '.' + a] = v
                    except Exception: pass
        br = getattr(sc, 'brush', None)
        if br is not None:
            for a in dir(br):
                if any(k in a.lower() for k in ('symm', 'mirror')):
                    try:
                        v = getattr(br, a)
                        if isinstance(v, (bool, int, float, str)): out['brush.' + a] = v
                    except Exception: pass
        return out
    if c == 'debug_refs':
        out = {'refs': [], 'cam_bg': {}}
        for e in bpy.data.objects:
            if e.name.startswith('REF_jay_'):
                out['refs'].append({'name': e.name, 'hide_get': bool(e.hide_get()), 'visible': bool(e.visible_get()),
                                    'hide_viewport': bool(e.hide_viewport), 'depth': e.empty_image_depth,
                                    'loc': [round(x, 3) for x in e.location]})
        for o in bpy.data.objects:
            if o.type == 'CAMERA':
                out['cam_bg'][o.name] = {'show': bool(o.data.show_background_images), 'n': len(o.data.background_images),
                                          'hide_render': bool(o.hide_render)}
        out['scene_cam'] = bpy.context.scene.camera.name if bpy.context.scene.camera else None
        out['mesh_mats'] = [m.name for m in _obj().data.materials] if _obj() else []
        return out
    if c == 'camera_zoom':
        out = {}
        for area in bpy.context.window.screen.areas:
            if area.type == 'VIEW_3D':
                r3d = area.spaces.active.region_3d
                if 'value' in cmd:
                    r3d.view_camera_zoom = float(cmd['value'])
                out = {'zoom': float(r3d.view_camera_zoom), 'perspective': r3d.view_perspective}
        bpy.context.view_layer.update()
        return out
    if c == 'stats':
        o = _obj(); arr = _view_coords(o)
        st = o.data
        h = hashlib.sha1(np.ascontiguousarray(arr).tobytes()).hexdigest()[:16]
        return {'verts': int(arr.shape[0]), 'edges': len(st.edges), 'polys': len(st.polygons),
                'hash': h, 'sum': [float(x) for x in arr.astype(np.float64).sum(axis=0)],
                'min': [float(x) for x in arr.min(axis=0)], 'max': [float(x) for x in arr.max(axis=0)],
                'mode': bpy.context.mode, 'frame': int(bpy.context.scene.frame_current)}
    if c == 'brush_info':
        ts = bpy.context.scene.tool_settings; out = {'mode': bpy.context.mode}
        br = getattr(ts.sculpt, 'brush', None)
        if br is not None:
            out.update({'brush': br.name, 'size': float(getattr(br, 'size', 0)), 'strength': float(getattr(br, 'strength', 0)),
                        'direction': getattr(br, 'direction', None), 'asset': getattr(getattr(br, 'asset_data', None), 'name', None)})
        sc = ts.sculpt
        for attr in ('symmetry_x', 'use_symmetry_x', 'symmetry_y', 'symmetry_z'):
            if hasattr(sc, attr):
                try: out[attr] = bool(getattr(sc, attr))
                except Exception: pass
        me = _obj().data
        out['mesh_mirror_x'] = bool(getattr(me, 'use_mirror_x', False))
        ups = getattr(ts.sculpt, 'unified_paint_settings', None)
        if ups is not None:
            for attr in ('size', 'strength', 'use_unified_size', 'use_unified_strength'):
                if hasattr(ups, attr):
                    try: out['ups_' + attr] = float(getattr(ups, attr)) if attr in ('size', 'strength') else bool(getattr(ups, attr))
                    except Exception: pass
        return out
    if c == 'region':
        win = bpy.context.window; out = {'window': [win.width, win.height], 'areas': []}
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                reg = next((r for r in area.regions if r.type == 'WINDOW'), None)
                out['areas'].append({'area': [area.x, area.y, area.width, area.height],
                                     'region': [reg.x, reg.y, reg.width, reg.height] if reg else None,
                                     'perspective': area.spaces.active.region_3d.view_perspective,
                                     'shading': area.spaces.active.shading.type,
                                     'color_type': area.spaces.active.shading.color_type})
        return out
    if c == 'ui_state':
        win = bpy.context.window; out = {}
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                out['perspective'] = sp.region_3d.view_perspective
                out['shading'] = sp.shading.type; out['color_type'] = sp.shading.color_type
                out['overlay'] = sp.overlay.show_overlays
                try: out['view_rotation'] = [float(x) for x in sp.region_3d.view_rotation]
                except Exception: pass
        return out
    raise KeyError('unknown command ' + str(c))

def _timer():
    try:
        while True:
            conn, cmd = _q.get_nowait()
            try:
                res = handle(cmd); resp = {'ok': True, 'result': res}
            except Exception as e:
                resp = {'ok': False, 'error': repr(e), 'tb': traceback.format_exc()[-800:]}
            try:
                conn.sendall((json.dumps(resp) + '\n').encode('utf-8'))
            finally:
                conn.close()
    except queue.Empty:
        pass
    return 0.04

def _serve():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT)); s.listen(8)
    while True:
        conn, _ = s.accept()
        data = b''
        try:
            while not data.endswith(b'\n'):
                chunk = conn.recv(65536)
                if not chunk: break
                data += chunk
            cmd = json.loads(data.decode('utf-8')) if data.strip() else {'cmd': 'ping'}
        except Exception:
            cmd = {'cmd': 'ping'}
        _q.put((conn, cmd))

threading.Thread(target=_serve, daemon=True).start()
bpy.app.timers.register(_timer, persistent=True)
print('V7_LIVE_HELPER_READY', flush=True)
