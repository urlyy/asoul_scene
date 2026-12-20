"""Only sample the two flat printed panels. Run with Python and OpenCV."""
from pathlib import Path
import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
dest = root/'.work/record'
dest.mkdir(parents=True, exist_ok=True)
capture = cv.VideoCapture(str(next((root.parent/'scenes_todo/12').glob('*温度*.mp4'))))
ok, frame = capture.read()
assert ok
capture.release()


def rectify(coords, width, height):
    pts = np.float32([(0,0),(width,0),(width,height),(0,height)])
    m = cv.getPerspectiveTransform(np.float32(coords)*2, pts)
    return cv.warpPerspective(frame, m, (width,height),flags=cv.INTER_LANCZOS4)


def save(name, pixels):
    sharpened = cv.addWeighted(pixels,1.6,cv.GaussianBlur(pixels,(0,0),1.7),-.6,0)
    cv.imencode('.png',sharpened)[1].tofile(dest/(name+'.png'))


save('shop',rectify([(209,164),(741,163),(748,325),(202,326)],1620,486))
# Upper music poster is only visible along the bottom edge. Remove the four
# foreground lamp stems, then extend the staff motif behind the shop sign.
music = rectify([(42,0),(903,0),(920,188),(28,190)],1800,390)
mask = np.zeros(music.shape[:2],np.uint8)
for x in [298,410,538,648]:
    cv.rectangle(mask,(int((x-48)*2.04),198),(int((x-11)*2.04),380),255,-1)
cv.rectangle(mask,(320,289),(1514,389),255,-1)
cv.rectangle(mask,(1550,310),(1799,389),255,-1)
music = cv.inpaint(music,mask,6,cv.INPAINT_TELEA)
save('music',music)
