"""The Turbine wallpapers.  python wallpapers.py SCENE WIDTH HEIGHT SAMPLES out.png [x0,x1,y0,y1]

    throat  4900 4900 SPP      mac-burner  6016 3384 SPP      iphone  1766 3840 SPP
    ipad-landscape  3840 2647 SPP      ipad-portrait  2647 3840 SPP      watch  1688 2056 SPP

The optional window (fractions of the frame, y up) renders just that part, for tests.
export.py crops the shipped sizes out of these.
"""
import sys
import scene
from scene import *
sc=sys.argv[1]; W,H,spp=map(int,sys.argv[2:5]); out=sys.argv[5]
L=lambda a,b,p=1.:(lambda u:a+(b-a)*u**p)
scene.GRAIN=900; scene.ADAPT=.022; s=reset(W,H,spp); FIRST=[(0,57),(.20,50),(.40,42),(.58,33),(.76,23),(1,11)]
def rotor(N,r0,R,film=FIRST,phase=.35,rough=.2,noise=3.5,z=0,ch=(.62,1.95),st=(.92,1.22),sweep=1.22,mix=.20):
    ti=titanium('ti',film_ramp(film,mix=('chordpos',mix)),rough=rough,aniso=.5,noise_amt=noise)
    for i in range(N): blade(f'b{i}',ti,r0,R,L(*ch,.85),L(*st),lambda u:-sweep*u**1.2,L(.075,.022),L(.15,.075),lambda u:z+.05*u,phase=2*math.pi*i/N+phase,tipround=.24,nr=220,n=80)
def core(z=0,GN=.7,r=.50):
    lathe('burn',[(r*1.2,z-.93),(.02,z-.95)],hot('hot',[(0,(1,.03,.004),.25),(.30,(1,.055,.006),1.0),(.68,(1,.095,.012),2.2),(1,(1,.16,.025),3.6)],GN))
    vm=titanium('vane',film_ramp([(0,20),(1,30)]),rough=.22,brush=0,noise_amt=1)
    for i in range(11): blade(f'v{i}',vm,.13,r+.02,lambda u:.09+.12*u,L(.4,.82),lambda u:.75*u,L(.12,.06),L(.1,.1),lambda u:z-.50,phase=2*math.pi*i/11,nr=30,n=24)
    lathe('hub2',[(max(1e-4,.15*math.sin(q)),.20*math.cos(q)+z-.48) for q in np.linspace(0,math.pi/2,40)]+[(.15,z-.8)],titanium('h2',film_ramp([(0,30),(1,20)]),rough=.18,brush=0,noise_amt=1))
    lathe('lip',[(r+.005+.022*math.cos(a),z-.10+.022*math.sin(a)) for a in np.linspace(0,2*math.pi,40)],titanium('lip',film_ramp([(0,3),(1,3)]),rough=.14,brush=0,noise_amt=1))
SB=[(-.75,.85,1.25,.75,.8,.75,(1.9,1.85,1.78)),(1.05,-.15,.10,1.5,.10,-.35,(4.2,4.6,5.4)),(.1,-1.15,1.5,.10,.12,.1,(3.6,3.0,2.4)),(-.05,.05,.9,.9,1.4,0,(.30,.30,.34))]
fl=lambda z=-1.0: lathe('floor',[(9,z),(.9,z),(1e-4,z)],dark('fl',(.006,.006,.008),.42))
def nest(z2=-.4,zc=-.8):   # three stages, one inside the other, down to the flame
    rotor(9,1.45,3.4,z=.6,ch=(1.1,2.9),noise=5); rotor(9,.50,1.66,z=z2,phase=.1); core(z=zc); fl(-1.9)
def drum(top=.16,r=.56):  # solid turned hub with the fire down inside it
    w=.055; prof=[(r,-1.2)]+[(r-w/2+w/2*math.cos(a),top+w/2*math.sin(a)) for a in np.linspace(0,math.pi,24)]+[(r-w,-1.2)]
    lathe('drum',prof,titanium('drum',film_ramp([(0,52),(.45,50),(.6,34),(.8,20),(1,26)]),rough=.18,brush=.3,noise_amt=2))
    lathe('burn',[(r-w-.004,-.42),(.02,-.46)],hot('hot',[(0,(1,.05,.006),.9),(.30,(1,.075,.009),1.8),(.68,(1,.11,.014),3.0),(1,(1,.17,.026),4.2)],.85))
    vm=titanium('vane',film_ramp([(0,30),(1,40)]),rough=.22,brush=0,noise_amt=1)
    for i in range(11): blade(f'v{i}',vm,.13,r-w-.01,lambda u:.10+.12*u,L(.4,.82),lambda u:.75*u,L(.12,.06),L(.1,.1),lambda u:-.12,phase=2*math.pi*i/11,nr=40,n=30)
    lathe('hub2',[(max(1e-4,.15*math.sin(q)),.20*math.cos(q)-.10) for q in np.linspace(0,math.pi/2,40)]+[(.15,-.5)],titanium('h2',film_ramp([(0,50),(1,38)]),rough=.18,brush=0,noise_amt=1))
# scene: (lens, shift, black). The lens and shift are measured along the longer side of the frame. On an
# OLED screen (black) the camera does not see the floor, so those pixels switch off; the blades still reflect it.
BURNER={'mac-burner':(54,(0,0),0),'ipad-landscape':(58,(-.02,.02),0),'ipad-portrait':(70,(.03,.10),0),'iphone':(66,(.052,.155),1),'watch':(70,(.03,.095),1)}
if sc=='throat':    # front-on. Orthographic, so every crop of it is a valid view: the Mac wallpaper and the site's images come from this
    nest(); studio(SB,ambient=(.03,.031,.036)); camera((0,0,14),(0,0,0),ortho=7.)
elif sc in BURNER:    # macro with a solid drum, framed for each screen
    rotor(9,.55,2.3,noise=5,ch=(.70,2.35)); drum(); fl()
    lens,shift,black=BURNER[sc]; bpy.data.objects['floor'].visible_camera=not black
    studio(SB,ambient=(.03,.031,.036)); camera((-2.5,-3.2,3.9),(-.30,-.02,.05),lens=lens,shift=shift,dof=(5.1,2.4),roll=math.radians(-6))
if len(sys.argv)>6:
    r=s.render; r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=map(float,sys.argv[6].split(','))
render(out)
