import cv2, numpy as np
from scipy import ndimage as ndi
src = cv2.imread("/home/user/Wan2.2/scene_pamgreen/shot2_start.png")
lab = np.load("lab.npy")
def save(idx, name):
    m = ndi.binary_fill_holes(lab == idx)
    m = cv2.dilate(m.astype(np.uint8), np.ones((3,3), np.uint8)).astype(np.float32)  # kleiner Saum
    a = cv2.GaussianBlur(m, (0,0), 1.0)
    ys, xs = np.where(m > 0)
    y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1
    rgba = np.dstack([src, (a*255).astype(np.uint8)])[y0:y1, x0:x1]
    cv2.imwrite(name, rgba); print(name, (x0, y0, x1, y1))
save(1, "char.png"); save(6, "box.png")
c = cv2.imread("char.png", cv2.IMREAD_UNCHANGED); b = cv2.imread("box.png", cv2.IMREAD_UNCHANGED)
canvas = np.full((1920, 1080, 3), (255,0,255), np.uint8)
for im, (x,y) in [(c,(27,500)), (b,(676,1227))]:
    a = im[:,:,3:4]/255.0
    canvas[y:y+im.shape[0], x:x+im.shape[1]] = (im[:,:,:3]*a + canvas[y:y+im.shape[0], x:x+im.shape[1]]*(1-a)).astype(np.uint8)
cv2.imwrite("check_cut.jpg", cv2.resize(canvas[450:1700], None, fx=0.5, fy=0.5))
