import cv2, numpy as np
im = cv2.imread('F:/jhcse/jay/sunghoon/refs/side.jpg')
x0, x1, y0, y1 = 695, 905, 360, 615
c = im[y0:y1, x0:x1].copy(); sc = 4
c = cv2.resize(c, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
for x in range(700, x1, 10):
    col = (0, 255, 0) if x % 50 == 0 else (120, 120, 120)
    cv2.line(c, ((x - x0) * sc, 0), ((x - x0) * sc, c.shape[0]), col, 1)
    if x % 20 == 0: cv2.putText(c, str(x), ((x - x0) * sc + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
for y in range(360, y1, 10):
    col = (0, 255, 0) if y % 50 == 0 else (120, 120, 120)
    cv2.line(c, (0, (y - y0) * sc), (c.shape[1], (y - y0) * sc), col, 1)
    if y % 20 == 0: cv2.putText(c, str(y), (2, (y - y0) * sc - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
cv2.imwrite('F:/jhcse/recovery_work/side_zoom_grid.jpg', c, [cv2.IMWRITE_JPEG_QUALITY, 90])
print(c.shape)
