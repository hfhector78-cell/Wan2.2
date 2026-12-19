import cv2, numpy as np
from scipy import ndimage as ndi
src = cv2.imread("/home/user/Wan2.2/scene_pamgreen/shot2_start.png")
h, w = src.shape[:2]
# Hintergrund per Flood-Fill (gleitende Toleranz wegen Vignette) von allen Rändern
mask = np.zeros((h+2, w+2), np.uint8)
img = src.copy()
for (x, y) in [(2,2),(w-3,2),(2,h-3),(w-3,h-3),(w//2,2),(w//2,h-3),(2,h//2),(w-3,h//2)]:
    cv2.floodFill(img, mask, (x, y), (0,0,0), (6,6,6), (6,6,6), cv2.FLOODFILL_MASK_ONLY | (255 << 8))
bg = mask[1:-1, 1:-1] > 0
fg = ~bg
fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3,3), np.uint8))
fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5,5), np.uint8)).astype(bool)
lab, n = ndi.label(fg)
areas = ndi.sum(fg, lab, range(1, n+1))
order = np.argsort(areas)[::-1]
print("components:", [(int(i+1), int(areas[i]), ndi.find_objects(lab)[i]) for i in order[:8]])
np.save("/home/user/Wan2.2/scene_pamgreen/v2/build/lab.npy", lab)
np.save("/home/user/Wan2.2/scene_pamgreen/v2/build/order.npy", order+1)
