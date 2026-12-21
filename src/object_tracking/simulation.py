"""Deterministic synthetic scene generator for demos and tests."""
from __future__ import annotations
import math, random
from .models import BoundingBox, Detection, Frame

class MovingObject:
    def __init__(self,label,x,y,vx,vy,w=50,h=50,confidence=0.95):
        self.label=label; self.x=x; self.y=y; self.vx=vx; self.vy=vy
        self.w=w; self.h=h; self.confidence=confidence
    def step(self,frame_w,frame_h):
        self.x+=self.vx; self.y+=self.vy
        if self.x<0 or self.x+self.w>frame_w: self.vx=-self.vx; self.x=max(0,min(self.x,frame_w-self.w))
        if self.y<0 or self.y+self.h>frame_h: self.vy=-self.vy; self.y=max(0,min(self.y,frame_h-self.h))
    def detection(self,frame_id,timestamp):
        return Detection(frame_id,timestamp,BoundingBox(self.x,self.y,self.w,self.h),
                         self.label,self.confidence)

def default_scene():
    return [MovingObject("person",100,200,6,1,50,110,0.96),
            MovingObject("person",800,600,-5,2,50,110,0.93),
            MovingObject("vehicle",200,800,12,0,140,70,0.97),
            MovingObject("bicycle",1500,300,-8,3,70,60,0.9)]

def generate_frames(num_frames=60,fps=10.0,frame_w=1920,frame_h=1080,objects=None,seed=42,jitter=0.0):
    if num_frames<0: raise ValueError("num_frames >= 0")
    rng=random.Random(seed)
    objs=objects if objects is not None else default_scene()
    frames=[]
    for i in range(num_frames):
        ts=i/fps; frame=Frame(i,ts,frame_w,frame_h)
        for obj in objs:
            det=obj.detection(i,ts)
            if jitter:
                dx=rng.uniform(-jitter,jitter); dy=rng.uniform(-jitter,jitter)
                det=Detection(i,ts,det.bbox.translate(dx,dy),det.label,det.confidence)
            frame.add(det); obj.step(frame_w,frame_h)
        frames.append(frame)
    return frames

def circular_scene(num_frames=40,radius=200,cx=960,cy=540,label="person"):
    frames=[]
    for i in range(num_frames):
        angle=2*math.pi*i/max(1,num_frames)
        x=cx+radius*math.cos(angle); y=cy+radius*math.sin(angle)
        frame=Frame(i,i/10.0)
        frame.add(Detection(i,i/10.0,BoundingBox.from_center(x,y,50,50),label,0.95))
        frames.append(frame)
    return frames
