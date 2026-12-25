import sys, json, time, uuid, urllib.request, urllib.error
sys.path.insert(0, r'F:\jayhooncse\character-production\_scrapped-2026-12-24\pixal3d-models\pipeline')
from run_pixal3d import build_prompt, post, get
def main():
    name = sys.argv[1]; indir = sys.argv[2]
    opts = dict(resolution=1024, remesh_res=512, decimate=400000, shape_steps=12, upsample_steps=8, tex_steps=8, structure_steps=10, uv_res=2048)
    for a in sys.argv[3:]:
        k, v = a.split('=', 1); opts[k] = int(v)
    prefix = '3d/face_ref/' + name
    prompt = build_prompt(name, {'front': indir + '/' + name + '.png'}, prefix, single=True, **opts)
    status, resp = post('/prompt', {'prompt': prompt, 'client_id': str(uuid.uuid4())})
    print('POST', name, status, flush=True)
    if status != 200:
        print(json.dumps(resp)[:1500], flush=True); sys.exit(1)
    pid = resp['prompt_id']; t0 = time.time(); last = ''
    while True:
        try:
            st = get('/queue'); running = any(q[1] == pid for q in st.get('queue_running', []))
            msg = '[%ds] running=%s' % (int(time.time()-t0), running)
            if msg != last: print(msg, flush=True); last = msg
        except Exception as e: print('qerr', e, flush=True)
        try:
            h = get('/history/' + pid).get(pid)
            if h:
                s = h.get('status', {}); print('STATUS', s.get('status_str'), 'completed', s.get('completed'), 'in %ds' % int(time.time()-t0), flush=True)
                if s.get('status_str') == 'error':
                    for m in s.get('messages', []):
                        if m[0] == 'execution_error': print('ERR', m[1].get('node_type'), m[1].get('exception_message'), flush=True)
                for nid, o in h.get('outputs', {}).items():
                    for k, v in o.items(): print('OUT', nid, k, json.dumps(v)[:400], flush=True)
                break
        except Exception as e: print('herr', e, flush=True)
        time.sleep(6)
main()
