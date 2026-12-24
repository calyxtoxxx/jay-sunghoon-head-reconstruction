"""gui_ctl_v7 — Win32 controller for interactive Blender 5.3 GUI sculpting (v7 Jay milestone).
Derived from blender-skill-audit/gui-v2/tools/gui_ctl_v2.py with an added localhousekeeping helper client (live_helper.py).
Features: PID-bound Blender window identification, focus guard with verification/recovery, minimize competing app windows,
topmost Blender, absolute mouse clicks/drags/wheel, key/modifier hold, clipboard text, F3 search, window-cropped screenshots.
No third-party modules; ctypes + PIL only.
"""
import ctypes, ctypes.wintypes as wt, time, os, subprocess, math
from PIL import ImageGrab
user32 = ctypes.windll.user32; kernel32 = ctypes.windll.kernel32
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception: pass
SW_MINIMIZE=6; SW_RESTORE=9; SW_SHOW=5
HWND_TOPMOST=-1
SWP_NOSIZE=0x0001; SWP_NOMOVE=0x0002; SWP_SHOWWINDOW=0x0040; SWP_NOACTIVATE=0x0010
INPUT_MOUSE=0; INPUT_KEYBOARD=1
MOUSEEVENTF_MOVE=0x0001; MOUSEEVENTF_LEFTDOWN=0x0002; MOUSEEVENTF_LEFTUP=0x0004; MOUSEEVENTF_RIGHTDOWN=0x0008; MOUSEEVENTF_RIGHTUP=0x0010; MOUSEEVENTF_WHEEL=0x0800
VK={'ctrl':0x11,'shift':0x10,'alt':0x12,'win':0x5B,'enter':0x0D,'esc':0x1B,'tab':0x09,'space':0x20,'backspace':0x08,'delete':0x2E,
    'home':0x24,'end':0x23,'left':0x25,'up':0x26,'right':0x27,'down':0x28,'pageup':0x21,'pagedown':0x22,'f2':0x71,'f3':0x72,'f4':0x73,'f5':0x74,'f6':0x75,'f9':0x78,'f10':0x79,'f11':0x7A,'f12':0x7B,
    'numpad1':0x61,'numpad2':0x62,'numpad3':0x63,'numpad4':0x64,'numpad5':0x65,'numpad6':0x66,'numpad7':0x67,'numpad8':0x68,'numpad9':0x69,'numpad0':0x60,'numpaddecimal':0x6E,'decimal':0x6E,'plus':0xBB,'minus':0xBD,'comma':0xBC,'period':0xBE,'slash':0xBF,'semicolon':0xBA,'grave':0xC0,'bracketleft':0xDB,'bracketright':0xDD}
def vk_of(k):
    k=k.lower()
    if k in VK: return VK[k]
    if len(k)==1: return ord(k.upper())
    raise ValueError(k)
def key_down(k):
    if k in ('win',): return
    user32.keybd_event(vk_of(k),0,0,0)
def key_up(k):
    if k in ('win',): return
    user32.keybd_event(vk_of(k),0,2,0)

class BlenderGUI:
    def __init__(self, workdir=None, log_path=None):
        self.workdir=workdir or os.getcwd(); self.log_path=log_path; self.log=[]; self.popen=None; self.hwnd=None; self.pid=None
        self.helper_port=9877; self.helper_ready=False
    def note(self, kind, msg, shot=None):
        e=dict(t=round(time.time(),3), kind=kind, msg=msg); 
        if shot: e['shot']=shot
        self.log.append(e); self._flush(); return e
    def _flush(self):
        if self.log_path:
            import json; json.dump(self.log, open(self.log_path,'w'), indent=1)
    # ---- local housekeeping helper (camera switching + read-only queries only)
    def helper(self, cmd, timeout=10.0):
        import socket, json as _json
        last=None
        for attempt in range(6):
            try:
                s=socket.create_connection(('127.0.0.1',self.helper_port), timeout=timeout)
                s.sendall((_json.dumps(cmd)+'\n').encode('utf-8')); data=b''
                while not data.endswith(b'\n'):
                    ch=s.recv(65536)
                    if not ch: break
                    data+=ch
                s.close(); r=_json.loads(data.decode('utf-8'))
                if not r.get('ok'): raise RuntimeError('helper error: '+str(r.get('error'))+' '+str(r.get('tb','')))
                return r['result']
            except (ConnectionRefusedError, ConnectionResetError, OSError) as e:
                last=e; time.sleep(0.5)
        raise RuntimeError('helper unreachable on port %s: %r'%(self.helper_port,last))
    def helper_wait(self, timeout=40.0):
        t0=time.time()
        while time.time()-t0<timeout:
            try:
                r=self.helper({'cmd':'ping'}); self.helper_ready=True; self.note('helper','helper ready file=%s'%r.get('file')); return r
            except Exception: time.sleep(0.5)
        raise RuntimeError('live helper did not become ready')
    def set_view(self, view, alpha=0.45, camera_view=True, shading=None, color_type='MATERIAL', overlay=None, **kw):
        cmd={'cmd':'set_view','view':view,'alpha':alpha,'camera_view':camera_view}
        if shading: cmd['shading']=shading
        cmd['color_type']=color_type
        if overlay is not None: cmd['overlay']=overlay
        cmd.update(kw)
        r=self.helper(cmd); time.sleep(0.35); self.note('set_view','active camera -> %s (ref %dx%d, ortho %.4f m, alpha %.2f)'%(view,r['W'],r['H'],r['ortho_scale'],alpha)); return r
    def stats(self):
        return self.helper({'cmd':'stats'})
    def brush_info(self):
        return self.helper({'cmd':'brush_info'})
    def region_info(self):
        return self.helper({'cmd':'region'})
    def ui_state(self):
        return self.helper({'cmd':'ui_state'})
    # ---- window management
    def window_pid(self,h):
        p=wt.DWORD(); user32.GetWindowThreadProcessId(h,ctypes.byref(p)); return int(p.value)
    def window_title(self,h):
        n=user32.GetWindowTextLengthW(h); b=ctypes.create_unicode_buffer(n+1); user32.GetWindowTextW(h,b,n+1); return b.value
    def window_class(self,h):
        b=ctypes.create_unicode_buffer(256); user32.GetClassNameW(h,b,256); return b.value
    def window_rect(self,h=None):
        h=h or self.hwnd; r=wt.RECT(); user32.GetWindowRect(h,ctypes.byref(r)); return (r.left,r.top,r.right,r.bottom)
    def client_rect(self,h=None):
        h=h or self.hwnd; r=wt.RECT(); user32.GetClientRect(h,ctypes.byref(r)); tl=wt.POINT(0,0); user32.ClientToScreen(h,ctypes.byref(tl)); return (tl.x,tl.y,tl.x+r.right,tl.y+r.bottom)
    def visible_windows(self):
        out=[]
        @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
        def cb(h,l):
            if user32.IsWindowVisible(h):
                t=self.window_title(h)
                if t: out.append((h,int(self.window_pid(h)),t,self.window_class(h)))
            return True
        user32.EnumWindows(cb,0); return out
    def launch(self, blend=None, extra_args=None):
        b=r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
        args=[b,'--factory-startup','--window-geometry','40','40','1280','900']
        if extra_args: args+=list(extra_args)
        if blend: args.append(os.path.abspath(blend))
        self.popen=subprocess.Popen(args); self.pid=self.popen.pid
        t0=time.time(); self.hwnd=None
        while time.time()-t0<35:
            for h,pid,t,cls in self.visible_windows():
                if pid==self.pid and 'Blender 5.3.1' in t and user32.GetWindowRect(h,ctypes.byref(wt.RECT())) is not None:
                    r=self.window_rect(h)
                    if r[2]-r[0]>800 and r[3]-r[1]>600:
                        self.hwnd=h; break
            if self.hwnd: break
            time.sleep(0.5)
        if not self.hwnd: raise RuntimeError('Blender main window not found for PID %s'%self.pid)
        self.note('launch','Launched Blender GUI pid=%s hwnd=%s rect=%s args=%s'%(self.pid,self.hwnd,self.window_rect(),args)); time.sleep(2.5); self.ensure_focus()
        try: self.helper_wait(45.0)
        except Exception as e: self.note('helper_warning',str(e))
        return self.hwnd
    def foreground(self): return int(user32.GetForegroundWindow())
    def focused(self): return self.hwnd is not None and self.foreground()==self.hwnd
    def _minimize_competitors(self):
        mine=self.hwnd; hidden=0
        for h,pid,t,cls in self.visible_windows():
            if h==mine: continue
            if cls in ('Progman','WorkerW','Shell_TrayWnd','Windows.UI.Core.CoreWindow','ApplicationFrameWindow','TaskListThumbnailWnd','MultitaskingViewFrame','XamlExplorerHostIslandWindow','ForegroundStaging'): continue
            if pid==self.pid: continue
            low=t.lower()
            if any(k in low for k in ('blender','opencode','edge','chatgpt','tft','file explorer','notepad','powershell','windows terminal','cmd.exe','visual studio')) or cls in ('Chrome_WidgetWin_1','ApplicationFrameWindow','CASCADIA_HOSTING_WINDOW_CLASS'):
                user32.ShowWindow(h,SW_MINIMIZE); hidden+=1
        return hidden
    def _force(self, source='guard'):
        bh=self.hwnd
        if not bh or not user32.IsWindow(bh): raise RuntimeError('Blender window missing')
        self._minimize_competitors()
        user32.ShowWindow(bh,SW_RESTORE); time.sleep(0.05)
        user32.SetWindowPos(bh,HWND_TOPMOST,0,0,0,0,SWP_NOSIZE|SWP_NOMOVE|SWP_SHOWWINDOW); time.sleep(0.08)
        # alt tap to release foreground lock, then attach input and set
        user32.keybd_event(0x12,0,0,0); user32.keybd_event(0x12,0,2,0)
        fg=user32.GetForegroundWindow(); ft=self.window_pid(fg); ct=kernel32.GetCurrentThreadId()
        user32.AttachThreadInput(ct,user32.GetWindowThreadProcessId(fg,None),True)
        user32.BringWindowToTop(bh); user32.SetForegroundWindow(bh); user32.SetActiveWindow(bh); user32.SetFocus(bh)
        user32.AttachThreadInput(ct,user32.GetWindowThreadProcessId(fg,None),False)
        time.sleep(0.15)
        if not self.focused():
            # clicking the title bar is a user-style activation that cannot be refused by the foreground lock
            l,t,r,b=self.window_rect(bh); tx=l+min(300,max(80,(r-l)//3)); ty=t+14
            user32.SetCursorPos(int(tx),int(ty)); time.sleep(0.05); user32.mouse_event(MOUSEEVENTF_LEFTDOWN,0,0,0,0); time.sleep(0.04); user32.mouse_event(MOUSEEVENTF_LEFTUP,0,0,0,0); time.sleep(0.2)
            user32.SetForegroundWindow(bh); time.sleep(0.15)
        return self.focused()
    def ensure_focus(self, strict=True):
        if self.focused():
            # keep topmost and focus verified; still minimize popups that may cover
            user32.SetWindowPos(self.hwnd,HWND_TOPMOST,0,0,0,0,SWP_NOSIZE|SWP_NOMOVE|SWP_SHOWWINDOW)
            return True
        ok=self._force()
        if strict and not ok:
            self.note('focus_warning','Foreground is hwnd=%s (%s) after recovery; Blender hwnd=%s'%(self.foreground(),self.window_title(self.foreground()),self.hwnd))
        return ok
    def activate(self):
        """Ensure Blender is foreground and verified before an interaction."""
        ok=self.ensure_focus(strict=False)
        if not ok: time.sleep(0.3); ok=self.ensure_focus(strict=False)
        return ok
    # ---- mouse
    def move(self,x,y,dur=0.0):
        if dur<=0: user32.SetCursorPos(int(x),int(y)); return
        pt=wt.POINT(); user32.GetCursorPos(ctypes.byref(pt)); x0,y0=pt.x,pt.y; steps=max(2,int(dur*90))
        for i in range(1,steps+1):
            t=i/steps; user32.SetCursorPos(int(x0+(x-x0)*t),int(y0+(y-y0)*t)); time.sleep(dur/steps)
    def click(self,x,y,button='left',double=False,hold=0.06,why=''):
        self.activate(); self.move(x,y); time.sleep(0.05)
        for _ in range(2 if double else 1):
            if button=='left': user32.mouse_event(MOUSEEVENTF_LEFTDOWN,0,0,0,0); time.sleep(hold); user32.mouse_event(MOUSEEVENTF_LEFTUP,0,0,0,0)
            else: user32.mouse_event(MOUSEEVENTF_RIGHTDOWN,0,0,0,0); time.sleep(hold); user32.mouse_event(MOUSEEVENTF_RIGHTUP,0,0,0,0)
            time.sleep(0.06)
        self.note('click', 'click %s at (%d,%d)%s'%(button,x,y,(' why='+why) if why else '')); return True
    def drag(self,pts,dur=0.35,button='left',mods=(),why='',steps_per_leg=18):
        self.activate()
        for m in mods: key_down(m); time.sleep(0.04)
        x0,y0=pts[0]; self.move(x0,y0); time.sleep(0.08)
        pt=wt.POINT(); user32.GetCursorPos(ctypes.byref(pt)); curx,cury=int(pt.x),int(pt.y)
        if button=='left': user32.mouse_event(MOUSEEVENTF_LEFTDOWN,0,0,0,0)
        else: user32.mouse_event(MOUSEEVENTF_RIGHTDOWN,0,0,0,0)
        time.sleep(0.05)
        legs=len(pts)-1; segdur=dur/max(1,legs); n=max(6,int(segdur*90)); okf=True
        for li in range(legs):
            a=pts[li]; b=pts[li+1]
            for i in range(1,n+1):
                t=i/n; t=t*t*(3-2*t)
                tx=int(round(a[0]+(b[0]-a[0])*t)); ty=int(round(a[1]+(b[1]-a[1])*t))
                user32.SetCursorPos(tx,ty); time.sleep(segdur/n)
                user32.mouse_event(MOUSEEVENTF_MOVE, 0, 0, 0, 0); curx,cury=tx,ty; time.sleep(segdur/n*0.35)
        time.sleep(0.04)
        if button=='left': user32.mouse_event(MOUSEEVENTF_LEFTUP,0,0,0,0)
        else: user32.mouse_event(MOUSEEVENTF_RIGHTUP,0,0,0,0)
        for m in reversed(mods): key_up(m); time.sleep(0.03)
        self.note('drag','%s drag pts=%s dur=%.2fs mods=%s%s'%(button,pts,dur,list(mods),(' why='+why) if why else '')); time.sleep(0.1); return True
    def wheel(self,x,y,clicks):
        self.activate(); self.move(x,y); time.sleep(0.05)
        for _ in range(abs(clicks)): user32.mouse_event(MOUSEEVENTF_WHEEL,0,0,120 if clicks>0 else -120,0); time.sleep(0.05)
        self.note('wheel','wheel %d at (%d,%d)'%(clicks,x,y)); time.sleep(0.1)
    # ---- keyboard
    def key_down(self,k): key_down(k)
    def key_up(self,k): key_up(k)
    def press(self,k,n=1,hold=0.045,why=''):
        self.activate()
        for _ in range(n):
            key_down(k); time.sleep(hold); key_up(k); time.sleep(0.035)
        self.note('key','press %s%s'%(k,(' why='+why) if why else ''))
    def hotkey(self,*keys,hold=0.06,why=''):
        self.activate()
        for k in keys: key_down(k); time.sleep(0.025)
        time.sleep(hold)
        for k in reversed(keys): key_up(k); time.sleep(0.025)
        time.sleep(0.05); self.note('hotkey','hotkey %s%s'%('+'.join(keys),(' why='+why) if why else ''))
    def hold(self,*keys): self.activate(); [key_down(k) or time.sleep(0.02) for k in keys]
    def release(self,*keys): [key_up(k) or time.sleep(0.02) for k in reversed(keys)]
    def type_chars(self,s,delay=0.025,why=''):
        self.activate()
        for ch in s:
            v=user32.VkKeyScanW(ord(ch)); vk=v&0xFF; shift=(v>>8)&1
            if shift: user32.keybd_event(0x10,0,0,0); time.sleep(0.01)
            user32.keybd_event(vk,0,0,0); time.sleep(delay); user32.keybd_event(vk,0,2,0); time.sleep(delay)
            if shift: user32.keybd_event(0x10,0,2,0)
        self.note('type','typed %r%s'%(s,(' why='+why) if why else ''))
    def clipboard_set(self,text):
        subprocess.run(['powershell','-NoProfile','-Command','Set-Clipboard -Value @\'\n' + text.replace("'", "''") + '\n\'@'], check=False); time.sleep(0.12)
    def paste(self,text,why=''):
        self.activate(); self.clipboard_set(text); time.sleep(0.08); self.hotkey('ctrl','v',why=('paste '+(why or text[:30])))
    def search_op(self,text,wait=0.35,why=''):
        self.activate(); self.press('f3',why='operator search'); time.sleep(0.25); self.paste(text); time.sleep(0.25); self.press('enter',why='confirm '+text); time.sleep(wait)
    def _raw_tap(self, vk, mods=()):
        for m in mods: user32.keybd_event(vk_of(m),0,0,0); time.sleep(0.02)
        user32.keybd_event(vk,0,0,0); time.sleep(0.04); user32.keybd_event(vk,0,2,0); time.sleep(0.03)
        for m in reversed(mods): user32.keybd_event(vk_of(m),0,2,0); time.sleep(0.02)
    def modal_value(self, opener, text, why=''):
        """Set a Blender modal numeric field (F radius, Shift+F strength) without disturbing the modal operator."""
        self.activate(); time.sleep(0.12)
        if opener=='f': self._raw_tap(0x46)
        elif opener=='shift+f': self._raw_tap(0x46, mods=('shift',))
        time.sleep(0.28)
        for ch in text:
            v=user32.VkKeyScanW(ord(ch)); vk=v&0xFF; sh=(v>>8)&1
            if sh: user32.keybd_event(0x10,0,0,0); time.sleep(0.01)
            user32.keybd_event(vk,0,0,0); time.sleep(0.03); user32.keybd_event(vk,0,2,0); time.sleep(0.03)
            if sh: user32.keybd_event(0x10,0,2,0); time.sleep(0.01)
        time.sleep(0.12); self._raw_tap(0x0D); time.sleep(0.25)
        # verify focus did not change, but do not refocus mid-modal
        self.note('modal','%s -> %s%s'%(opener,text,(' why='+why) if why else '')); return True
    # ---- screenshots
    def shot(self,path,crop=True):
        self.activate(); time.sleep(0.15)
        im=ImageGrab.grab(all_screens=False)
        if crop: im=im.crop(self.window_rect())
        os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True); im.save(path); self.note('shot','screenshot '+path); return im
    def close(self):
        try:
            if self.hwnd and user32.IsWindow(self.hwnd):
                user32.PostMessageW(self.hwnd,0x0010,0,0)  # WM_CLOSE
            time.sleep(0.8)
            if self.popen and self.popen.poll() is None:
                self.popen.terminate(); time.sleep(0.4)
            if self.popen and self.popen.poll() is None: self.popen.kill()
        except Exception as e: self.note('close_error',str(e))

