"""The Turbine icon.

    python icon.py 2048 96 tile.png         # rounded tile, transparent outside
    python icon.py 2048 96 full.png full    # square, bled to the edges
"""
import sys
from scene import *
px,spp,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; full=len(sys.argv)>4
L=lambda a,b,p=1.:(lambda u:a+(b-a)*u**p)
s=reset(px,px,spp); s.render.film_transparent=True; FIRST=[(0,57),(.20,50),(.40,42),(.58,33),(.76,23),(1,11)]
N=7; R=1.66; r0=.50
ti=titanium('ti',film_ramp(FIRST,mix=('chordpos',.20)),rough=.20,aniso=.5,noise_amt=3.5)
for i in range(N):
    blade(f'b{i}',ti,r0,R,L(.62,1.95,.85),L(.92,1.22),lambda u:-1.22*u**1.2,L(.075,.022),L(.15,.075),lambda u:.05*u,phase=2*math.pi*i/N+.35,tipround=.24,nr=160,n=64)
tile=forged('fc',scale=1.5,base=.055,tilt=.07)
housing(4. if full else 2.05,.5,1.76,1.3,tile)
lathe('chamfer',[(1.772,.008),(1.735,.008),(1.70,-.04),(1.70,-1.2)],titanium('cm',film_ramp([(0,3),(1,3)]),rough=.16,brush=0,noise_amt=1))
lathe('floor',[(1.75,-1.0),(.9,-1.0),(1e-4,-1.0)],dark('fl',(.010,.010,.013),.42))
# look down the throat: a second stage silhouetted against the combustor
lathe('burn',[(.60,-.93),(.02,-.95)],hot('hot',[(0,(1,.03,.004),.25),(.30,(1,.055,.006),1.0),(.68,(1,.095,.012),2.2),(1,(1,.16,.025),3.6)],.7))
vm=titanium('vane',film_ramp([(0,20),(1,30)]),rough=.22,brush=0,noise_amt=1)
for i in range(11): blade(f'v{i}',vm,.13,.52,lambda u:.09+.12*u,L(.4,.82),lambda u:.75*u,L(.12,.06),L(.1,.1),lambda u:-.50,phase=2*math.pi*i/11,nr=30,n=24)
lathe('hub2',[(max(1e-4,.15*math.sin(q)),.20*math.cos(q)-.48) for q in np.linspace(0,math.pi/2,40)]+[(.15,-.8)],titanium('h2',film_ramp([(0,30),(1,20)]),rough=.18,brush=0,noise_amt=1))
lathe('lip',[(.505+.022*math.cos(a),-.10+.022*math.sin(a)) for a in np.linspace(0,2*math.pi,40)],titanium('lip',film_ramp([(0,3),(1,3)]),rough=.14,brush=0,noise_amt=1))
studio([(-.75,.85,1.25,.75,.8,.75,(1.9,1.85,1.78)),(1.05,-.15,.10,1.5,.10,-.35,(4.2,4.6,5.4)),(.1,-1.15,1.5,.10,.12,.1,(3.6,3.0,2.4)),(-.05,.05,.9,.9,1.4,0,(.30,.30,.34))],ambient=(.05,.051,.058))
area((-4.5,5,3.2),(0,0,0),1.5,420,(1,.96,.9)); area((5,-2.5,2.2),(0,0,0),1.,160,(.75,.86,1))
camera((0,0,14),(0,0,0),ortho=3.98 if full else 4.12)
render(out)