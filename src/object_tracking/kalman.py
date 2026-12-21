"""Constant-velocity Kalman-style predictor for 2-D centroids.

A compact diagonal-covariance implementation (stdlib only): state is
[x, y, vx, vy]; process/measurement noise are scalars. It is deliberately
simple and deterministic so behaviour is easy to test and explain.
"""
from __future__ import annotations
from .models import Point

class Kalman2D:
    def __init__(self,initial:Point,process_noise=1.0,measurement_noise=4.0):
        if process_noise<0 or measurement_noise<=0:
            raise ValueError("noise parameters invalid")
        self.x,self.y=initial.x,initial.y; self.vx=self.vy=0.0
        self.q=process_noise; self.r=measurement_noise
        self.px=self.py=10.0; self.pvx=self.pvy=10.0
        self.updates=0
    @property
    def position(self): return Point(self.x,self.y)
    @property
    def velocity(self): return (self.vx,self.vy)
    def predict(self,dt=1.0):
        if dt<0: raise ValueError("dt must be >= 0")
        self.x+=self.vx*dt; self.y+=self.vy*dt
        self.px+=self.pvx*dt*dt+self.q; self.py+=self.pvy*dt*dt+self.q
        return self.position
    def update(self,measurement:Point,dt=1.0):
        if dt<=0: raise ValueError("dt must be positive")
        # velocity observation from displacement
        obs_vx=(measurement.x-self.x)/dt; obs_vy=(measurement.y-self.y)/dt
        kx=self.px/(self.px+self.r); ky=self.py/(self.py+self.r)
        self.x+=kx*(measurement.x-self.x); self.y+=ky*(measurement.y-self.y)
        kvx=self.pvx/(self.pvx+self.r*4); kvy=self.pvy/(self.pvy+self.r*4)
        self.vx+=kvx*(obs_vx-self.vx); self.vy+=kvy*(obs_vy-self.vy)
        self.px*=(1-kx); self.py*=(1-ky); self.pvx*=(1-kvx); self.pvy*=(1-kvy)
        self.updates+=1
        return self.position
    def predict_ahead(self,steps,dt=1.0):
        return Point(self.x+self.vx*dt*steps,self.y+self.vy*dt*steps)
    def reset(self,point:Point):
        self.x,self.y=point.x,point.y; self.vx=self.vy=0.0
        self.px=self.py=self.pvx=self.pvy=10.0; self.updates=0
    def to_dict(self):
        return {"x":self.x,"y":self.y,"vx":self.vx,"vy":self.vy,"updates":self.updates}
