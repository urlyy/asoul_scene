"""Small, masked green leaf sprays for scene 2."""
from math import sin, cos, tau
from pathlib import Path
from random import Random

import cv2
import numpy as np


OUT = Path(__file__).resolve().parents[1] / '.work/extend2/maps'


def spray(tone):
    rng = Random(41 + tone)
    # Background edge bleed prevents black outlines when minified.
    base = (
            (36, 51, 27), (49, 66, 35), (65, 85, 47))
    image = np.full((1024, 1024, 4), (*base[tone][::-1], 0), np.uint8)
    ellipse = cv2.ellipse
    roots = []
    for i in range(17):
        f = i / 16
        angle = (f - .5)*3.58 + rng.uniform(-.1, .1)
        length = rng.uniform(.57, 1.02)
        a = int(500+410*sin(angle)*length), int(506-395*cos(angle)*length)
        b = int(510+230*sin(angle)*length), int(590-245*cos(angle)*length)
        cv2.line(image, (511, 921), b, (50, 39, 53, 255), 8)
        cv2.line(image, b, a, (66, 56, 79, 255), 5)
        for j in range(10):
            s = rng.random()
            p = (int(a[0]*s+b[0]*(1-s)+rng.uniform(-55, 55)),
                 int(a[1]*s+b[1]*(1-s)+rng.uniform(-57, 59)))
            cv2.line(image, (int(a[0]*s+b[0]*(1-s)), int(a[1]*s+b[1]*(1-s))),
                     p, (58, 45, 68, 255), 4)
            roots.append(p)
    for i in range(35):
        roots.append((rng.randint(320, 710), rng.randint(555, 812)))
    rng.shuffle(roots)
    for i, (x, y) in enumerate(roots):
        light = .6+.45*i/len(roots)+.21*(.5-y/1024)+rng.uniform(-.16, .15)
        for k in range(4):
            a = rng.random()*tau
            d = rng.uniform(3, 57)
            px, py = x+int(d*cos(a)), y+int(d*sin(a))
            cv2.line(image, (x, y), (px, py), (64, 50, 64, 255), 3)
            value = .53+.47*(light+rng.uniform(-.17, .28))
            def tint(f):
                return (*[max(0, min(255, int(c*value*f))) for c in base[tone][::-1]], 255)
            r = rng.randint(22, 47)
            t = rng.uniform(.3, .64)*r
            def p(u,v):
                return (px+int(r*u*cos(a)-t*v*sin(a)),py+int(r*u*sin(a)+t*v*cos(a)))
            for side, scale in ((1, .91), (-1, 1.09)):
                cv2.fillConvexPoly(image, np.array([p(-1,0), p(-.45,side*.85),
                    p(-.15,side), p(.36,side*.77), p(1,0)], np.int32), tint(scale))
            cv2.line(image, p(-1,0), p(.71,0), tint(1.38), 2)
    small = cv2.resize(image, (384,384), interpolation=cv2.INTER_AREA)
    cv2.imencode('.png', small, [cv2.IMWRITE_PNG_COMPRESSION, 8])[1].tofile(
        str(OUT / ('leaf' + str(tone) + '.png')))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True, parents=True)
    for i in range(3):
        spray(i)
