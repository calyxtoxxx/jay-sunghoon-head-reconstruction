import sys, json, numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
task = 'F:/jhcse/jay-sunghoon-head-reconstruction/tools/facefit-mpfb/testdata/face_landmarker.task'
opts = vision.FaceLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=task), output_face_blendshapes=False, output_facial_transformation_matrixes=False, num_faces=1, running_mode=vision.RunningMode.IMAGE)
lm = vision.FaceLandmarker.create_from_options(opts)
def detect(path, out):
    bgr = cv2.imread(path); rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB); h, w = rgb.shape[:2]
    img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
    res = lm.detect(img)
    if not res.face_landmarks:
        print(path, 'NO FACE'); return None
    pts = [[float(p.x * w), float(p.y * h), float(p.z)] for p in res.face_landmarks[0]]
    print(path, 'OK', len(pts))
    json.dump({'image': path, 'width': w, 'height': h, 'count': len(pts), 'landmarks': pts}, open(out, 'w'))
    return pts
if __name__ == '__main__':
    for path, out in zip(sys.argv[1::2], sys.argv[2::2]):
        pts = detect(path, out)
        if pts:
            # draw
            bgr = cv2.imread(path); h, w = bgr.shape[:2]
            for i, p in enumerate(pts):
                cv2.circle(bgr, (int(p[0]), int(p[1])), 3, (0, 255, 0), -1)
            cv2.imwrite(out.replace('.json', '_viz.jpg'), bgr)
