"""Local survey coordinates for scene 2.

Fit of 10 views (B 8, 24, 36, 44, 50, 52, 88, 106, 152, 154).
The line of bollards is Y=0.  North points towards the original display.
Their measured centre spacing is our 1.8-unit gauge. In Blender the existing
6.4 cm curb faces, 7.60 m lane and display at Y=45.32 set the absolute size.
The two short crossings are perpendicular to the two angled storefronts.
"""
from math import cos,sin,pi
S = 1.36
Y = -16.55
LEVEL = .11/S
SEAM = (-8-Y)/S

def pos(x,y,z=0):
    return x*S, y*S+Y, z*S

def frame(g, x=0, y=0, z=0, angle=0, size=1, paint='paint'):
    if isinstance(size,tuple):
        size = tuple(k*S for k in size)
    else:
        size *= S
    g.reset_frame(pos(x,y,z),angle,size,paint)

def anchor(g, u, v, x, y, a, size=1, z=0):
    # Keep the chosen corner fixed through the survey-to-model transform.
    frame(g,x-size*(u*cos(a)-v*sin(a)),y-size*(u*sin(a)+v*cos(a)),angle=a,size=size,z=z)

def face_point(x,y,angle,u,depth=0):
    """Distance u along a wall, positive depth on the interior side."""
    c,s=cos(angle),sin(angle)
    return x+u*c-depth*s,y+u*s+depth*c

# Shelter and its planting strip share one axis. Tree wells stay behind
# the 3.09-wide roof and the raised paving is the datum for the supports.
SHELTER = (30.02,-63.99,1.19)
STOP_SCALE = .862

EAST = (7.30,-.43,-pi/4)
WEST = (-10.04,-2.85,pi/4)
