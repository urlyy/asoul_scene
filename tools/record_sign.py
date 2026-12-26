"""Recover the store sign of 26 and reuse the complete upper print of 33."""
from pathlib import Path
import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
dest = root/'.work/record'
dest.mkdir(parents=True, exist_ok=True)
source = next((root.parent/'scenes_todo/12').glob('*温度*.mp4'),None)
if source:
    capture = cv.VideoCapture(str(source))
    ok,frame = capture.read()
    capture.release()
    if not ok:
        raise OSError(source)
    corners = np.float32([(209,164),(741,163),(748,325),(202,326)])*2
    target = np.float32([(0,0),(1620,0),(1620,486),(0,486)])
    pixels = cv.warpPerspective(frame,cv.getPerspectiveTransform(corners,target),
                                (1620,486),flags=cv.INTER_LANCZOS4)
    sharpened = cv.addWeighted(pixels,1.6,cv.GaussianBlur(pixels,(0,0),1.7),-.6,0)
    cv.imencode('.png',sharpened)[1].tofile(dest/'shop.png')
elif not (dest/'shop.png').is_file():
    raise FileNotFoundError('Missing local shop print and source video for 26')

# Do not reconstruct occluded areas from the bottom strip of the video.
# Preserve the precise compressed image and aspect used on the billboard of 33.
trio = root/'.work/33/textures/Trio.jpg'
if trio.is_file():
    (dest/'music.jpg').write_bytes(trio.read_bytes())
elif not (dest/'music.jpg').is_file():
    raise FileNotFoundError(trio)
