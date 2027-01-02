"""Upright boxes (x,y,z,length,width,height,yaw). Centre z, CCW radians."""
import math


def corners(box):
    x, y, _, length, width, _, yaw = box
    c, s = math.cos(yaw), math.sin(yaw)
    return [(x + c*u - s*v, y + s*u + c*v)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            for u, v in [(a*length/2, b*width/2)]]


def clip(poly, a, b):
    def side(p):
        return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])

    out = []
    for u, v in zip(poly[-1:] + poly[:-1], poly):
        su, sv = side(u), side(v)
        if (su >= 0) != (sv >= 0):
            t = su / (su - sv)
            out.append((u[0]+t*(v[0]-u[0]), u[1]+t*(v[1]-u[1])))
        if sv >= 0:
            out.append(v)
    return out


def quality(a, b):
    """Negative centre distance, 3D IoU and BEV IoU. Higher is better."""
    d = math.dist(a[:2], b[:2])
    if 2*d > math.hypot(*a[3:5]) + math.hypot(*b[3:5]):
        return -d, 0., 0.
    # Translate to the first centre to avoid cancellation with map coordinates.
    p = corners((0., 0., *a[2:]))
    q = corners((b[0]-a[0], b[1]-a[1], *b[2:]))
    for i in range(4):
        p = clip(p, q[i-1], q[i])
    area = abs(sum(p[i-1][0]*v - p[i-1][1]*u for i, (u, v) in enumerate(p)))/2
    aa, ab = a[3]*a[4], b[3]*b[4]
    top = min(a[2]+a[5]/2, b[2]+b[5]/2)
    bottom = max(a[2]-a[5]/2, b[2]-b[5]/2)
    vol = area * max(0., top-bottom)
    return -d, vol/(aa*a[5]+ab*b[5]-vol), area/(aa+ab-area)
