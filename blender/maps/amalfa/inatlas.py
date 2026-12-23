"""Stage 4d (CPU): interiors -> public shops.webp (10 x 8 cells, srgb) and shops_z.png (depth, half size)"""
import numpy as np, cv2, glob, os
W = os.path.dirname(os.path.abspath(__file__))+'/work/in/'; O = os.path.dirname(os.path.abspath(__file__))+'/../../../public/assets/maps/amalfa/'; NC, NR, w, h = 10, 8, 448, 376
A = np.zeros((NR*h, NC*w, 3), 'u1'); Z = np.zeros((NR*h//2, NC*w//2), 'u1')
for f in sorted(glob.glob(W+'*.npy')): i = int(os.path.basename(f)[:2]); a = np.load(f).astype('f4'); c = np.clip(a[..., :3], 0, None); c = c/(1+np.clip(c.max(-1, keepdims=True)-.7, 0, None)*.8); y, x = i//NC, i % NC; A[y*h:y*h+h, x*w:x*w+w] = np.clip(np.clip(c, 0, 1)**(1/2.2)*255+.5, 0, 255); Z[y*h//2:(y*h+h)//2, x*w//2:(x*w+w)//2] = np.clip(cv2.resize(a[..., 3], (w//2, h//2), interpolation=cv2.INTER_NEAREST)*255+.5, 0, 255)
cv2.imwrite(O+'shops.webp', A[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 84]); cv2.imwrite(O+'shops_z.png', Z); cv2.imwrite('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/shops.jpg', cv2.resize(A[..., ::-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)); print(os.path.getsize(O+'shops.webp')/1e6, os.path.getsize(O+'shops_z.png')/1e6)
