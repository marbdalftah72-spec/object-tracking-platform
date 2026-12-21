"""Aggregate analytics: counts, heatmaps, speed and dwell statistics."""
from __future__ import annotations
import statistics
from collections import Counter
from .trajectory import TrajectoryAnalyzer

def counts_by_label(tracks):
    return dict(Counter(t.label for t in tracks))
def confirmed_counts_by_label(tracks):
    return dict(Counter(t.label for t in tracks if t.is_confirmed))
def mean_track_length(tracks):
    return statistics.fmean([len(t.detections) for t in tracks]) if tracks else 0.0
def longest_track(tracks):
    return max(tracks,key=lambda t:len(t.detections)) if tracks else None
def speed_statistics(tracks):
    speeds=[]
    for t in tracks: speeds.extend(TrajectoryAnalyzer(t).segment_speeds())
    if not speeds: return {"count":0,"mean":0.0,"median":0.0,"max":0.0,"min":0.0}
    return {"count":len(speeds),"mean":round(statistics.fmean(speeds),3),
            "median":round(statistics.median(speeds),3),
            "max":round(max(speeds),3),"min":round(min(speeds),3)}
def heatmap(tracks,frame_w,frame_h,cols=16,rows=9):
    if cols<1 or rows<1: raise ValueError("grid must be >= 1")
    grid=[[0]*cols for _ in range(rows)]
    for t in tracks:
        for d in t.detections:
            c=min(cols-1,max(0,int(d.center.x/frame_w*cols)))
            r=min(rows-1,max(0,int(d.center.y/frame_h*rows)))
            grid[r][c]+=1
    return grid
def heatmap_hotspots(grid,top=5):
    cells=[(grid[r][c],r,c) for r in range(len(grid)) for c in range(len(grid[r])) if grid[r][c]>0]
    cells.sort(reverse=True)
    return [{"count":n,"row":r,"col":c} for n,r,c in cells[:top]]
def dwell_statistics(tracks):
    durations=[TrajectoryAnalyzer(t).duration() for t in tracks]
    if not durations: return {"count":0,"mean":0.0,"max":0.0,"total":0.0}
    return {"count":len(durations),"mean":round(statistics.fmean(durations),3),
            "max":round(max(durations),3),"total":round(sum(durations),3)}
def confidence_statistics(tracks):
    vals=[d.confidence for t in tracks for d in t.detections]
    if not vals: return {"count":0,"mean":0.0,"min":0.0,"max":0.0}
    return {"count":len(vals),"mean":round(statistics.fmean(vals),4),
            "min":min(vals),"max":max(vals)}
def label_share(tracks):
    counts=counts_by_label(tracks); total=sum(counts.values())
    if not total: return {}
    return {k:round(v/total,4) for k,v in sorted(counts.items())}
def analytics_summary(tracks,frame_w=1920,frame_h=1080,cols=16,rows=9):
    grid=heatmap(tracks,frame_w,frame_h,cols,rows)
    return {"tracks":len(tracks),"counts_by_label":counts_by_label(tracks),
            "label_share":label_share(tracks),
            "mean_track_length":round(mean_track_length(tracks),2),
            "speed":speed_statistics(tracks),"dwell":dwell_statistics(tracks),
            "confidence":confidence_statistics(tracks),
            "heatmap_hotspots":heatmap_hotspots(grid)}
