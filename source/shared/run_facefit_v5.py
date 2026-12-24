import os, sys, json, time
FF=r'F:\jayhooncse\character-production\blender-model\tools\facefit-mpfb'
sys.path.insert(0, FF)
os.environ['FACEFIT_EYE_TEMPLATE']=r'C:/Users/ADMIN/AppData/Roaming/Blender Foundation/Blender/5.3/extensions/.user/user_default/mpfb/data/eyes/materials/brown_eye.png'
from facefit.session import FaceFitSession
root=r'F:\jayhooncse\character-production\blender-model\reconstruction\facefit'
refs=r'F:\jayhooncse\character-production\blender-model\references\views'
for char in ['jay','sunghoon']:
    out=os.path.join(root,char); os.makedirs(out,exist_ok=True)
    t0=time.time()
    S=FaceFitSession(port=9876, workdir=out)
    S.bl.call('create_human')
    S.load_reference_image(os.path.join(refs,char,'ref_head_front.png'))
    r=S.detect_landmarks(); print(char,'landmarks',r.get('count'),'iod',round(r.get('inter_ocular_px',0),1),flush=True)
    cands=[dict(gender=1.0, age=0.39, muscle=0.6, weight=w, asian=a, proportions=p) for a in (0.85,1.0) for p in (0.6,0.82,1.0) for w in (0.36,0.46)]
    mac=S.fit_macros(candidates=cands, depth_weight=0.25)
    print(char,'macros',json.dumps(mac['best']),json.dumps(mac['fit_error']),flush=True)
    S.set_parameters({'ear-flap-decr-incr':0.55})
    rr=S.vertex_refine(passes=2, full_head=False)
    print(char,'refine',json.dumps(rr['error_after']),flush=True)
    S.bl.call('reframe')
    S.render_view(os.path.join(out,'clay_front.png'))
    S.render_view(os.path.join(out,'overlay.png'),overlay=True,markers=True)
    S.save_state('fitted')
    S.export_model(os.path.join(out,'fitted_head.obj'))
    S.export_model(os.path.join(out,'fitted_head.glb'))
    err=S.get_landmark_error(); err.pop('per_point_px',None)
    json.dump(err,open(os.path.join(out,'fit_error.json'),'w'),indent=1)
    print(char,'DONE',round(time.time()-t0,1),json.dumps(err),flush=True)

