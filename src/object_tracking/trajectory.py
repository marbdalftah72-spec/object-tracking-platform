"""Trajectory analysis: speed, distance, direction, dwell, simplification."""
from __future__ import annotations
import math, statistics
from .geometry import euclidean, path_length, displacement, heading_degrees, angle_between, smooth_points
from .models import Track

class TrajectoryAnalyzer:
    def __init__(self,track:Track): self.track=track
    @property
    def points(self): return self.track.centers()
    @property
    def timestamps(self): return [d.timestamp for d in self.track.detections]
    def total_distance(self): return path_length(self.points)
    def displacement(self): return displacement(self.points)
    def duration(self):
        ts=self.timestamps; return ts[-1]-ts[0] if len(ts)>=2 else 0.0
    def segment_speeds(self):
        pts,ts=self.points,self.timestamps; out=[]
        for i in range(len(pts)-1):
            dt=ts[i+1]-ts[i]
            out.append(euclidean(pts[i],pts[i+1])/dt if dt>0 else 0.0)
        return out
    def mean_speed(self):
        s=self.segment_speeds(); return statistics.fmean(s) if s else 0.0
    def max_speed(self):
        s=self.segment_speeds(); return max(s) if s else 0.0
    def median_speed(self):
        s=self.segment_speeds(); return statistics.median(s) if s else 0.0
    def headings(self):
        pts=self.points
        return [heading_degrees(pts[i],pts[i+1]) for i in range(len(pts)-1)
                if euclidean(pts[i],pts[i+1])>0]
    def direction_changes(self,min_angle=45.0):
        pts=self.points; count=0
        for i in range(1,len(pts)-1):
            v1=(pts[i].x-pts[i-1].x,pts[i].y-pts[i-1].y)
            v2=(pts[i+1].x-pts[i].x,pts[i+1].y-pts[i].y)
            if angle_between(v1,v2)>=min_angle: count+=1
        return count
    def straightness(self):
        d=self.total_distance()
        return self.displacement()/d if d>0 else 1.0
    def is_stationary(self,radius=5.0):
        pts=self.points
        if not pts: return True
        c=pts[0]; return all(euclidean(c,p)<=radius for p in pts)
    def smoothed(self,window=3): return smooth_points(self.points,window)
    def bounding_region(self):
        from .geometry import bounding_box_of
        return bounding_box_of(self.points) if self.points else None
    def summary(self):
        return {"track_id":self.track.track_id,"label":self.track.label,
                "points":len(self.points),"duration":round(self.duration(),3),
                "distance":round(self.total_distance(),2),
                "displacement":round(self.displacement(),2),
                "mean_speed":round(self.mean_speed(),2),
                "max_speed":round(self.max_speed(),2),
                "straightness":round(self.straightness(),3),
                "direction_changes":self.direction_changes(),
                "stationary":self.is_stationary()}

def analyze_tracks(tracks):
    return [TrajectoryAnalyzer(t).summary() for t in tracks]
