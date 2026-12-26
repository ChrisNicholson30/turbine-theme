"""Thin-film interference colour of TiO2 on titanium (Airy reflectance, D65, CIE 1931)."""
import numpy as np
lam=np.arange(390,731,5.)
# titanium n,k (Johnson & Christy 1974, interpolated)
L=np.array([388,413,430,450,471,496,521,549,582,617,660,705,756])
n=np.array([1.62,1.72,1.78,1.85,1.91,1.98,2.05,2.12,2.21,2.36,2.55,2.67,2.74])  # J&C approx
k=np.array([2.52,2.57,2.62,2.68,2.74,2.80,2.86,2.92,3.01,3.11,3.19,3.27,3.30])
nm=np.interp(lam,L,n)+1j*np.interp(lam,L,k)
# anodic TiO2 (amorphous) Cauchy
nf=2.27+0.0315/(lam/1000)**2
def refl(d,th=0.0):
    s=np.sin(th); c0=np.cos(th); cf=np.sqrt(1-(s/nf)**2+0j); cm=np.sqrt(1-(s/nm)**2+0j)
    def rs(a,ca,b,cb): return (a*ca-b*cb)/(a*ca+b*cb)
    def rp(a,ca,b,cb): return (b*ca-a*cb)/(b*ca+a*cb)
    ph=np.exp(2j*2*np.pi*nf*d*cf/lam); out=0
    for f in (rs,rp):
        r1=f(1.0,c0,nf,cf); r2=f(nf,cf,nm,cm)
        out=out+np.abs((r1+r2*ph)/(1+r1*r2*ph))**2/2
    return out
g=lambda x,m,a,b:np.exp(-0.5*((x-m)*np.where(x<m,a,b))**2)
X=1.056*g(lam,599.8,.0264,.0323)+.362*g(lam,442,.0624,.0374)-.065*g(lam,501.1,.049,.0382)
Y=.821*g(lam,568.8,.0213,.0247)+.286*g(lam,530.9,.0613,.0322)
Z=1.217*g(lam,437,.0845,.0278)+.681*g(lam,459,.0385,.0725)
T=6504; D=(lam**-5.)/(np.exp(1.4388e7/(lam*T))-1)
def xyz(R): 
    N=(Y*D).sum(); return np.array([(X*D*R).sum(),(Y*D*R).sum(),(Z*D*R).sum()])/N
M=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.204,1.057]])
W=M@xyz(np.ones_like(lam))
def lin(d,th=0.): return (M@xyz(refl(d,th)))/W
def enc(c): c=np.clip(c,0,1); return np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
def oklch(l):
    m1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]])
    m2=np.array([[.2104542553,.793617785,-.0040720468],[1.9779984951,-2.428592205,.4505937099],[.0259040371,.7827717662,-.808675766]])
    a=m2@np.cbrt(m1@l); return a[0],np.hypot(a[1],a[2]),np.degrees(np.arctan2(a[2],a[1]))%360
if __name__=='__main__':
    from PIL import Image,ImageDraw
    ds=np.arange(0,261,1); row=np.array([enc(lin(d)*1.0) for d in ds])
    im=Image.fromarray((np.repeat(row[None],120,0)*255).astype('uint8')).resize((1560,160))
    im.save('oxide.png')
    for d in range(0,261,10):
        l=lin(d); L_,C,h=oklch(np.clip(l,0,None)); r=(enc(l)*255).round().astype(int)
        print(f'{d:4d}nm #{r[0]:02X}{r[1]:02X}{r[2]:02X}  L{L_:.2f} C{C:.3f} h{h:5.1f}')
