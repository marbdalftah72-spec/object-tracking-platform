"""Geometry helpers: distances, angles, polygons, motion vectors."""
from __future__ import annotations
import math
from .models import Point, BoundingBox

def euclidean(a:Point,b:Point)->float: return math.hypot(a.x-b.x,a.y-b.y)
def manhattan(a,b): return abs(a.x-b.x)+abs(a.y-b.y)
def chebyshev(a,b): return max(abs(a.x-b.x),abs(a.y-b.y))
def iou(a:BoundingBox,b:BoundingBox)->float: return a.iou(b)
def centroid(points):
    if not points: raise ValueError("points must be non-empty")
    return Point(sum(p.x for p in points)/len(points),sum(p.y for p in points)/len(points))
def bounding_box_of(points):
    if not points: raise ValueError("points must be non-empty")
    xs=[p.x for p in points]; ys=[p.y for p in points]
    w=max(xs)-min(xs) or 1.0; h=max(ys)-min(ys) or 1.0
    return BoundingBox(min(xs),min(ys),w,h)
def velocity(p1:Point,p2:Point,dt:float):
    if dt<=0: raise ValueError("dt must be positive")
    return ((p2.x-p1.x)/dt,(p2.y-p1.y)/dt)
def speed(p1,p2,dt):
    vx,vy=velocity(p1,p2,dt); return math.hypot(vx,vy)
def heading_degrees(p1,p2):
    """0 = east, 90 = south (image coords, y down), normalized to [0,360)."""
    return math.degrees(math.atan2(p2.y-p1.y,p2.x-p1.x))%360
def angle_between(v1,v2):
    n1=math.hypot(*v1); n2=math.hypot(*v2)
    if n1==0 or n2==0: return 0.0
    cos=max(-1.0,min(1.0,(v1[0]*v2[0]+v1[1]*v2[1])/(n1*n2)))
    return math.degrees(math.acos(cos))
def predict_point(p:Point,vx,vy,dt): return Point(p.x+vx*dt,p.y+vy*dt)
def point_in_polygon(p:Point,polygon)->bool:
    if len(polygon)<3: raise ValueError("polygon needs >= 3 points")
    inside=False; n=len(polygon); j=n-1
    for i in range(n):
        xi,yi=polygon[i].x,polygon[i].y; xj,yj=polygon[j].x,polygon[j].y
        if ((yi>p.y)!=(yj>p.y)) and (p.x < (xj-xi)*(p.y-yi)/((yj-yi) or 1e-12)+xi):
            inside=not inside
        j=i
    return inside
def polygon_area(polygon)->float:
    if len(polygon)<3: return 0.0
    s=0.0
    for i in range(len(polygon)):
        a=polygon[i]; b=polygon[(i+1)%len(polygon)]; s+=a.x*b.y-b.x*a.y
    return abs(s)/2
def polygon_centroid(polygon): return centroid(polygon)
def path_length(points)->float:
    return sum(euclidean(points[i],points[i+1]) for i in range(len(points)-1))
def displacement(points)->float:
    return euclidean(points[0],points[-1]) if len(points)>=2 else 0.0
def smooth_points(points,window=3):
    if window<1: raise ValueError("window must be >= 1")
    if window==1 or len(points)<=2: return list(points)
    out=[]; half=window//2
    for i in range(len(points)):
        seg=points[max(0,i-half):min(len(points),i+half+1)]
        out.append(centroid(seg))
    return out
def interpolate(p1,p2,t):
    if not 0<=t<=1: raise ValueError("t must be in [0,1]")
    return Point(p1.x+(p2.x-p1.x)*t,p1.y+(p2.y-p1.y)*t)
def normalize_vector(v):
    n=math.hypot(*v); return (0.0,0.0) if n==0 else (v[0]/n,v[1]/n)
