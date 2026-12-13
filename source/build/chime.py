"""Orbit, an original short startup motif generated from sine partials."""
import math,struct,wave
from pathlib import Path
out=Path(__file__).resolve().parents[1]/"desktop/usr/share/lad/orbit.wav"
rate=44100
notes=[(0,293.665,.62),(.13,440,.5),(.30,554.365,.43),(.51,659.255,.4),(.53,220,.25)]
with wave.open(str(out),"wb") as w:
    w.setparams((2,2,rate,0,"NONE",""))
    frames=bytearray()
    for i in range(2*rate):
        t=i/rate
        sample=0
        for start,f,gain in notes:
            x=t-start
            if x<0:continue
            phase=math.tau*f*x
            sample+=gain*(1-math.exp(-100*x))*math.exp(-3.2*x)*(math.sin(phase)+.16*math.sin(2.003*phase)+.05*math.sin(3*phase))
        v=round(12000*sample*min(1,(2-t)*6))
        frames.extend(struct.pack("<hh",v,v))
    w.writeframes(frames)
