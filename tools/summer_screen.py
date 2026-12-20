"""Recover the screen material of room 30 from the local recording.

Run with regular Python, NumPy and OpenCV before building the Blender scene.
Only the screen's UV rectangle is saved. Its bottom edge is behind the couch.
"""
from pathlib import Path
import argparse

import cv2 as cv
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT.parent / "scenes_todo" / "20" / "P1 录播 上.mp4"
OUTPUT = ROOT / ".work" / "todo20"
W, H, PERIOD = 1200, 512, 864
RECT = np.float32([[0, 0], [W, 0], [W, H], [0, H]])

# Four corners on the glass in three different shots. 00:41 exposes the
# bottom-left corner, including its rim, letting us estimate the hidden edge.
FRONT = [[355, 110], [1556, 107], [1551, 618], [360, 621]]
LEFT = [[680, 104], [1869, 108], [1856, 611], [684, 613]]
WIDE = [[553, 199], [1328, 199], [1326, 526], [557, 526]]


def rectify(image, corners):
    transform = cv.getPerspectiveTransform(np.float32(corners), RECT)
    return cv.warpPerspective(image, transform, (W, H), flags=cv.INTER_CUBIC)


def shot(video, second):
    video.set(cv.CAP_PROP_POS_FRAMES, second * 30)
    ok, frame = video.read()
    if not ok:
        raise ValueError(f"Missing frame at {second}s")
    return frame


def separate(video):
    # The moving light repeats after ~302 frames (06:10 to 06:20.07). Sample
    # every second frame. The lower temporal quantile recovers the fixed logo.
    video.set(cv.CAP_PROP_POS_FRAMES, 370 * 30)
    series = []
    for i in range(151):
        ok, frame = video.read()
        if not ok:
            raise ValueError("Incomplete 06:10 shot")
        if i == 0:
            base = rectify(frame, FRONT)
        series.append(rectify(frame, FRONT)[134:369].copy())
        video.grab()
    sample = np.array(series)
    middle = np.partition(sample, 34, axis=0)[34]
    base[134:369] = middle

    # Unwrap the periodic wave using a strip of blue to the left of the
    # lettering. Red provides the best contrast. Align samples in phase before
    # taking the median so neither foreground nor logo enters the wave mask.
    red = sample[:, :, :300, 2].astype(np.float32)
    blue = middle[:, :300, 2].astype(np.float32)
    alpha = np.clip((red - blue - 2) / np.maximum(242 - blue, 20), 0, 1)
    observations = []
    x = np.arange(PERIOD)
    for center in range(100, 230, 3):
        times = np.rint((center - x) * len(sample) / PERIOD).astype(int)
        columns = x + np.rint(times * PERIOD / len(sample)).astype(int)
        observations.append(alpha[times % len(sample), :, columns].T)
    wave = np.zeros((H, PERIOD), np.float32)
    wave[134:369] = np.median(observations, axis=0)
    padded = np.pad(wave, ((0, 0), (8, 8)), mode="wrap")
    smooth = cv.GaussianBlur(padded, (15, 3), sigmaX=1.65, sigmaY=0.6)
    smooth += 0.35 * (smooth - cv.GaussianBlur(smooth, (7, 7), 1.6))
    return base.astype(np.float32), np.clip(smooth[:, 8:-8] * 1.04 - .008, 0, 1)


def fill_lower(video, base):
    # The 12:14 and 24:16 wide views uncover opposite sides of the display.
    # 00:41 supplies the lower right as well as the far left. Keep all joins
    # within unobstructed areas, below the moving highlights where possible.
    left = rectify(shot(video, 41), LEFT).astype(np.float32)
    wide1 = rectify(shot(video, 734), WIDE).astype(np.float32)
    wide2 = rectify(shot(video, 1456), WIDE).astype(np.float32)
    y, x = np.mgrid[:H, :W]

    def mix(a, b, factor):
        return a + np.clip(factor[..., None], 0, 1) * (b - a)

    lower = mix(base, wide1, (x - 174) / 56)
    lower = mix(lower, wide2, (x - 510) / 64)
    lower = mix(lower, left, (x - 872) / 30)
    lower = mix(lower, left, (62 - x) / 16)
    cutoff = np.interp(x, [0, 235, 262, 630, 668, 845, 884, 1075, 1095, W],
                       [379, 379, 321, 321, 303, 303, 345, 350, 310, 310])
    plate = mix(base, lower, (y - cutoff) / 10)
    # The original screen is partly below the sofa. Continue only the colour
    # bands in that narrow area, along their observed directions.
    bottom = np.interp(x, [0, 28, 62, 100, 152, 214, 400, W],
                       [505, 495, 440, 440, 440, 436, 430, 430])
    drift = np.interp(x, [0, 180, 250, 400, 590, 795, 878, 936, 1010, W],
                      [0, .03, .3, .3, 2.05, 2.05, .65, .5, .1, 0])
    dy = np.maximum(y - bottom + 7, 0)
    extension = cv.remap(plate, (x - drift * dy).astype(np.float32),
                          (y - dy).astype(np.float32), cv.INTER_LINEAR,
                          borderMode=cv.BORDER_REPLICATE)
    extension = cv.GaussianBlur(extension, (13, 13), 2.3)
    plate = mix(plate, extension, dy / 6)
    # Discard compression bleed from the metal edge of the display.
    plate = cv.copyMakeBorder(plate[4:-3, 5:-5], 4, 3, 5, 5, cv.BORDER_REPLICATE)
    plate = cv.bilateralFilter(plate.astype(np.float32), 7, 12, 3)
    return plate + .32 * (plate - cv.GaussianBlur(plate, (7, 7), 1.65))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, default=VIDEO)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    video = cv.VideoCapture(str(args.video))
    if not video.isOpened():
        raise OSError(args.video)
    base, wave = separate(video)
    base = fill_lower(video, base)
    video.release()
    alpha = wave[:, np.arange(W) % PERIOD, None]
    still = base + (np.float32([255, 251, 248]) - base) * alpha
    args.output.mkdir(parents=True, exist_ok=True)
    bands = cv.vconcat([still, base, cv.cvtColor(cv.resize(wave,(W,H)),cv.COLOR_GRAY2BGR)*255])
    for name, pixels in [("screen-atlas", bands), ("screen-base", base), ("screen-wave", wave * 255),
                         ("screen", still)]:
        path = args.output / (name + ".png")
        ok, png = cv.imencode(".png", np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
        if not ok:
            raise OSError(path)
        path.write_bytes(png.tobytes())
        print(path.name)


if __name__ == "__main__":
    main()
