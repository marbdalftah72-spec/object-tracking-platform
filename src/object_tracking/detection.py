"""Detection post-processing: filtering and non-maximum suppression."""
from __future__ import annotations
from .config import FilterConfig
from .models import Detection

def non_max_suppression(detections,iou_threshold=0.5,label_aware=True):
    """Greedy NMS: keep highest-confidence box, suppress overlapping ones."""
    if not 0<=iou_threshold<=1: raise ValueError("iou_threshold in [0,1]")
    ordered=sorted(detections,key=lambda d:d.confidence,reverse=True)
    kept=[]
    for det in ordered:
        suppressed=False
        for k in kept:
            if label_aware and k.label!=det.label: continue
            if k.bbox.iou(det.bbox)>iou_threshold: suppressed=True; break
        if not suppressed: kept.append(det)
    return kept

class DetectionFilter:
    def __init__(self,config:FilterConfig|None=None):
        self.config=config or FilterConfig()
        self.stats={"seen":0,"kept":0,"dropped_confidence":0,"dropped_label":0,"dropped_area":0}
    def accepts(self,det:Detection)->bool:
        c=self.config
        if det.confidence<c.min_confidence: return False
        if c.allowed_labels and det.label not in c.allowed_labels: return False
        if det.label in c.blocked_labels: return False
        if not (c.min_area<=det.bbox.area<=c.max_area): return False
        return True
    def apply(self,detections,apply_nms=True):
        c=self.config; out=[]
        for det in detections:
            self.stats["seen"]+=1
            if det.confidence<c.min_confidence: self.stats["dropped_confidence"]+=1; continue
            if (c.allowed_labels and det.label not in c.allowed_labels) or det.label in c.blocked_labels:
                self.stats["dropped_label"]+=1; continue
            if not (c.min_area<=det.bbox.area<=c.max_area):
                self.stats["dropped_area"]+=1; continue
            out.append(det)
        if apply_nms: out=non_max_suppression(out,c.nms_threshold)
        self.stats["kept"]+=len(out)
        return out
    def reset_stats(self):
        for k in self.stats: self.stats[k]=0

def group_by_label(detections):
    groups={}
    for d in detections: groups.setdefault(d.label,[]).append(d)
    return groups

def top_k(detections,k):
    if k<0: raise ValueError("k must be >= 0")
    return sorted(detections,key=lambda d:d.confidence,reverse=True)[:k]
