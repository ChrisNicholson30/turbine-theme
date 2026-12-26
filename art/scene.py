"""Scene library for the Turbine art: parametric rotor, heat-tinted titanium, forged composite.

Runs on Blender's Python module (pip install bpy). The blade colour is not painted: it is a
physical titanium conductor under a TiO2 thin film whose thickness, in nm, varies along the blade.
"""
import bpy, math, numpy as np
from mathutils import Vector

ADAPT=.012
def reset(w,h,samples,cam_samples_denoise=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; r=s.render
    r.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=samples
    c.use_adaptive_sampling=True; c.adaptive_threshold=ADAPT; c.use_denoising=cam_samples_denoise
    c.max_bounces=8; c.glossy_bounces=6; c.diffuse_bounces=2; c.caustics_reflective=False; c.caustics_refractive=False
    c.sample_clamp_indirect=6
    r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    r.image_settings.file_format='PNG'; r.image_settings.color_depth='16'
    w_=bpy.data.worlds.new('w'); s.world=w_; w_.use_nodes=True
    w_.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
    w_.node_tree.nodes['Background'].inputs[1].default_value=0
    return s

def grid_mesh(name,P,close_u=False,uv=None,mat=None,attrs=None):
    """P: (nu,nv,3) lattice -> quad mesh. close_u wraps first axis."""
    nu,nv,_=P.shape; idx=np.arange(nu*nv).reshape(nu,nv)
    a=idx if close_u else idx[:-1]; b=np.roll(idx,-1,0) if close_u else idx[1:]
    F=np.stack([a[:,:-1],b[:,:-1],b[:,1:],a[:,1:]],-1).reshape(-1,4)
    m=bpy.data.meshes.new(name); m.from_pydata(P.reshape(-1,3).tolist(),[],F.tolist())
    m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    for k,v in (attrs or {}).items():
        at=m.attributes.new(k,'FLOAT','POINT'); at.data.foreach_set('value',np.asarray(v,dtype='f').ravel())
    m.update(); o=bpy.data.objects.new(name,m); bpy.context.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o

def section(n=48,t=.06,camber=.05,le=.5):
    """closed aerofoil, chord on x 0..1 (LE at 0), y thickness; returns (2n,2) and chord fraction"""
    b=np.linspace(0,np.pi,n); x=(1-np.cos(b))/2
    yt=5*t*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1015*x**4)+.0015
    yc=camber*4*x*(1-x)
    up=np.stack([x,yc+yt],1); lo=np.stack([x,yc-yt],1)[::-1]
    return np.concatenate([up,lo]),np.concatenate([x,x[::-1]])

def blade(name,mat,r0,r1,chord,stagger,sweep,thick,camber,rake,nr=90,n=48,phase=0.,tipround=.0,squash=1.):
    """each arg after r1 is f(u) with u in 0..1 root->tip. angles in rad."""
    U=np.linspace(0,1,nr); P=np.zeros((2*n,nr,3)); A=np.zeros((2*n,nr)); R=np.zeros((2*n,nr))
    for j,u in enumerate(U):
        S,x=section(n,thick(u),camber(u)); c=chord(u); r=r0+(r1-r0)*u
        if tipround and u>1-tipround:
            k=(u-(1-tipround))/tipround; c*=math.sqrt(max(1e-4,1-k**2.6))
        X=(S[:,0]-.5)*c; Y=S[:,1]*c; b=stagger(u)
        tang=X*math.sin(b)+Y*math.cos(b); ax=(-X*math.cos(b)+Y*math.sin(b))*squash
        th=phase+sweep(u)+tang/r
        P[:,j,0]=r*np.cos(th); P[:,j,1]=r*np.sin(th); P[:,j,2]=ax+rake(u)
        A[:,j]=x; R[:,j]=u
    return grid_mesh(name,P,close_u=True,mat=mat,attrs={'chordpos':A,'span':R})

def lathe(name,prof,mat,n=256):
    prof=np.asarray(prof,float); th=np.linspace(0,2*np.pi,n,endpoint=False)
    P=np.zeros((n,len(prof),3)); P[:,:,0]=np.cos(th)[:,None]*prof[:,0]; P[:,:,1]=np.sin(th)[:,None]*prof[:,0]; P[:,:,2]=prof[:,1]
    return grid_mesh(name,P,close_u=True,mat=mat,attrs={'span':np.repeat(np.linspace(0,1,len(prof))[None],n,0),'chordpos':np.zeros((n,len(prof)))})

def nd(nt,t,**kw):
    x=nt.nodes.new(t)
    for k,v in kw.items(): setattr(x,k,v)
    return x

GRAIN=420
def titanium(name,film,rough=.16,aniso=.55,brush=.35,scale=1.,bump=.02,noise_amt=5.,rot=0.):
    """film(nt)->socket giving oxide thickness in nm. Physical conductor + TiO2 film + brushed grain."""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nd(nt,'ShaderNodeOutputMaterial'); b=nd(nt,'ShaderNodeBsdfMetallic',fresnel_type='PHYSICAL_CONDUCTOR')
    b.inputs['IOR'].default_value=(2.54,2.12,1.80); b.inputs['Extinction'].default_value=(3.18,2.92,2.65)
    b.inputs['Roughness'].default_value=rough; b.inputs['Anisotropy'].default_value=aniso
    b.inputs['Thin Film IOR'].default_value=2.38
    t=film(nt)
    n=nd(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.7*scale; n.inputs['Detail'].default_value=5
    tc=nd(nt,'ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
    k=nd(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); k.inputs[1].default_value=noise_amt*2; k.inputs[2].default_value=-noise_amt
    nt.links.new(n.outputs[0],k.inputs[0]); a=nd(nt,'ShaderNodeMath',operation='ADD'); nt.links.new(t,a.inputs[0]); nt.links.new(k.outputs[0],a.inputs[1])
    mx=nd(nt,'ShaderNodeMath',operation='MAXIMUM'); mx.inputs[1].default_value=0; nt.links.new(a.outputs[0],mx.inputs[0])
    nt.links.new(mx.outputs[0],b.inputs['Thin Film Thickness'])
    if brush:
        # fine lathe-turned grain: noise stretched along the span / circumferential
        at=nd(nt,'ShaderNodeAttribute',attribute_name='span'); at2=nd(nt,'ShaderNodeAttribute',attribute_name='chordpos')
        cb=nd(nt,'ShaderNodeCombineXYZ'); 
        s1=nd(nt,'ShaderNodeMath',operation='MULTIPLY'); s1.inputs[1].default_value=GRAIN*scale; nt.links.new(at.outputs['Fac'],s1.inputs[0])
        s2=nd(nt,'ShaderNodeMath',operation='MULTIPLY'); s2.inputs[1].default_value=5; nt.links.new(at2.outputs['Fac'],s2.inputs[0])
        nt.links.new(s1.outputs[0],cb.inputs[0]); nt.links.new(s2.outputs[0],cb.inputs[1])
        g=nd(nt,'ShaderNodeTexNoise'); g.inputs['Scale'].default_value=1; g.inputs['Detail'].default_value=3; nt.links.new(cb.outputs[0],g.inputs['Vector'])
        mr=nd(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.7
        mr.inputs[3].default_value=rough*(1-brush); mr.inputs[4].default_value=rough*(1+brush); nt.links.new(g.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],b.inputs['Roughness'])
        bp=nd(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.01; nt.links.new(g.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    nt.links.new(b.outputs[0],out.inputs[0]); return m

def film_ramp(stops,attr='span',mix=None):
    """piecewise ramp over attribute. stops [(pos,nm)]; mix=(attr2,weight): coordinate = a*(1-w)+b*w"""
    def f(nt):
        a=nd(nt,'ShaderNodeAttribute',attribute_name=attr); s=a.outputs['Fac']
        if mix:
            b=nd(nt,'ShaderNodeAttribute',attribute_name=mix[0]); m=nd(nt,'ShaderNodeMix'); m.inputs[0].default_value=mix[1]
            nt.links.new(s,m.inputs[2]); nt.links.new(b.outputs['Fac'],m.inputs[3]); s=m.outputs[0]
        c=nd(nt,'ShaderNodeFloatCurve'); cu=c.mapping.curves[0]; mx=max(v for _,v in stops)*1.0001 or 1
        pts=cu.points
        for i,(p,v) in enumerate(stops):
            if i<2: pts[i].location=(p,v/mx)
            else: pts.new(p,v/mx)
        c.mapping.update(); nt.links.new(s,c.inputs['Value'])
        k=nd(nt,'ShaderNodeMath',operation='MULTIPLY'); k.inputs[1].default_value=mx; nt.links.new(c.outputs[0],k.inputs[0]); return k.outputs[0]
    return f

def dark(name,col=(.012,.012,.014),rough=.35,metal=1.,coat=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat
    return m

def area(loc,target,size,power,col=(1,1,1),size_y=None,spread=180,cam=False):
    l=bpy.data.lights.new('a','AREA'); l.energy=power; l.color=col; l.size=size; l.spread=math.radians(spread)
    if size_y: l.shape='RECTANGLE'; l.size_y=size_y
    o=bpy.data.objects.new('a',l); bpy.context.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; return o

def camera(loc,target,lens=85,ortho=None,roll=0,dof=None,shift=(0,0)):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(o); o.location=loc
    q=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y'); o.rotation_euler=q.to_euler(); o.rotation_euler.rotate_axis('Z',roll)
    c.lens=lens; c.shift_x,c.shift_y=shift; c.clip_end=500
    if ortho: c.type='ORTHO'; c.ortho_scale=ortho
    if dof: c.dof.use_dof=True; c.dof.focus_distance=dof[0]; c.dof.aperture_fstop=dof[1]; c.dof.aperture_blades=9
    bpy.context.scene.camera=o; return o

def render(path):
    import time; t=time.time(); import os; bpy.context.scene.render.filepath=os.path.abspath(path); bpy.ops.render.render(write_still=True); print('RENDERED',path,round(time.time()-t,1),'s',flush=True)

def studio(boxes,ambient=(.02,.02,.024),strength=1.,res=(1024,512),lower=(.004,.004,.005)):
    """Reflection-only environment. boxes on a ceiling plane z=1: (cx,cy,hw,hh,soft,rot,rgb)"""
    W,H=res; az=(np.arange(W)+.5)/W*2*np.pi-np.pi; el=(np.arange(H)+.5)/H*np.pi-np.pi/2
    AZ,EL=np.meshgrid(az,el); x=np.cos(EL)*np.cos(AZ); y=np.cos(EL)*np.sin(AZ); z=np.sin(EL)
    img=np.zeros((H,W,4),'f'); img[...,3]=1; img[...,:3]=np.where(z[...,None]>0,ambient,lower)
    zz=np.maximum(z,1e-3); px,py=x/zz,y/zz; ss=lambda e:np.clip(e,0,1)**2*(3-2*np.clip(e,0,1))
    for cx,cy,hw,hh,soft,rot,rgb in boxes:
        u=(px-cx)*math.cos(rot)+(py-cy)*math.sin(rot); v=-(px-cx)*math.sin(rot)+(py-cy)*math.cos(rot)
        m=ss((hw-np.abs(u))/soft+.5)*ss((hh-np.abs(v))/soft+.5)*(z>0); img[...,:3]+=m[...,None]*np.array(rgb)
    im=bpy.data.images.new('env',W,H,float_buffer=True,alpha=False); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(img.ravel()); im.update()
    nt=bpy.context.scene.world.node_tree; nt.nodes.clear()
    o=nd(nt,'ShaderNodeOutputWorld'); e=nd(nt,'ShaderNodeTexEnvironment'); e.image=im; b=nd(nt,'ShaderNodeBackground'); lp=nd(nt,'ShaderNodeLightPath'); 
    m=nd(nt,'ShaderNodeMath',operation='SUBTRACT'); m.inputs[0].default_value=1; nt.links.new(lp.outputs['Is Camera Ray'],m.inputs[1])
    k=nd(nt,'ShaderNodeMath',operation='MULTIPLY'); k.inputs[1].default_value=strength; nt.links.new(m.outputs[0],k.inputs[0])
    nt.links.new(e.outputs[0],b.inputs[0]); nt.links.new(k.outputs[0],b.inputs[1]); nt.links.new(b.outputs[0],o.inputs[0])

def housing(half,corner,bore,depth,mat,floor_mat=None,n=720,ch=.035,pw=5.):
    """superellipse-cornered slab with a turned bore. top at z=0."""
    th=np.linspace(0,2*np.pi,n,endpoint=False); c,s_=np.cos(th),np.sin(th)
    rs=half/((np.abs(c)**pw+np.abs(s_)**pw)**(1/pw))
    rings=[]
    def outer(off,z): r=rs-off; rings.append(np.stack([r*c,r*s_,np.full(n,z)],1))
    def inner(r,z): rings.append(np.stack([r*c,r*s_,np.full(n,z)],1))
    outer(0,-depth); outer(0,-ch*1.6)
    for a in np.linspace(0,np.pi/2,10): outer(ch*1.6*(1-math.cos(a)),-ch*1.6*(1-math.sin(a)))
    for t in np.linspace(.03,.97,24): 
        r=(rs-ch*1.6)*(1-t)+(bore+ch)*t; rings.append(np.stack([r*c,r*s_,np.zeros(n)],1))
    for a in np.linspace(0,np.pi/2,10): inner(bore+ch*(1-math.sin(a)),-ch*(1-math.cos(a)))
    inner(bore,-depth)
    P=np.stack(rings,1); return grid_mesh('housing',P,close_u=True,mat=mat,attrs={'span':np.zeros(P.shape[:2]),'chordpos':np.zeros(P.shape[:2])})

def hot(name,stops,gain=1.):
    """incandescence along 'span' : stops [(pos,(r,g,b),strength)]"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nd(nt,'ShaderNodeOutputMaterial'); e=nd(nt,'ShaderNodeEmission'); a=nd(nt,'ShaderNodeAttribute',attribute_name='span'); r=nd(nt,'ShaderNodeValToRGB'); r.color_ramp.interpolation='B_SPLINE'
    el=r.color_ramp.elements
    for i,(p,c,k) in enumerate(stops):
        q=el[i] if i<2 else el.new(p); q.position=p; q.color=tuple(x*k for x in c)+(1,)
    nt.links.new(a.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],e.inputs[0]); e.inputs[1].default_value=gain; nt.links.new(e.outputs[0],o.inputs[0]); return m

def forged(name,scale=3.,tilt=.06,base=.03,rough=.30,contrast=.5,grain=70.,coat=.35):
    """forged composite v2: soft-edged tow flakes; each flake has its own fibre heading"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); l=nt.links.new
    out=nd(nt,'ShaderNodeOutputMaterial'); b=nd(nt,'ShaderNodeBsdfPrincipled'); b.inputs['Metallic'].default_value=1
    tc=nd(nt,'ShaderNodeTexCoord'); P=tc.outputs['Object']
    def math_(op,a,bv=None,c=None):
        x=nd(nt,'ShaderNodeMath',operation=op)
        for i,q in enumerate((a,bv,c)):
            if q is None: continue
            if isinstance(q,(int,float)): x.inputs[i].default_value=q
            else: l(q,x.inputs[i])
        return x.outputs[0]
    wn=nd(nt,'ShaderNodeTexNoise'); wn.inputs['Scale'].default_value=scale*1.3; wn.inputs['Detail'].default_value=6; wn.inputs['Roughness'].default_value=.62; l(P,wn.inputs['Vector'])
    s=nd(nt,'ShaderNodeVectorMath',operation='SUBTRACT'); s.inputs[1].default_value=(.5,.5,.5); l(wn.outputs['Color'],s.inputs[0])
    k=nd(nt,'ShaderNodeVectorMath',operation='SCALE'); k.inputs['Scale'].default_value=.9/scale; l(s.outputs[0],k.inputs[0])
    a=nd(nt,'ShaderNodeVectorMath',operation='ADD'); l(P,a.inputs[0]); l(k.outputs[0],a.inputs[1])
    tone=None; nrm=None
    for i,(rot,sx,sy) in enumerate(((.55,1.,2.7),(-.8,1.25,3.1))):
        mp=nd(nt,'ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,rot); mp.inputs['Scale'].default_value=(scale*sx,scale*sy,.01); mp.inputs['Location'].default_value=(i*7.3,i*3.1,0); l(a.outputs[0],mp.inputs['Vector'])
        v=nd(nt,'ShaderNodeTexVoronoi',distance='EUCLIDEAN'); v.inputs['Scale'].default_value=1; l(mp.outputs[0],v.inputs['Vector'])
        sp=nd(nt,'ShaderNodeSeparateColor'); l(v.outputs['Color'],sp.inputs[0])
        vr=nd(nt,'ShaderNodeVectorRotate',rotation_type='Z_AXIS'); l(P,vr.inputs['Vector']); l(math_('MULTIPLY',sp.outputs[0],3.1416),vr.inputs['Angle'])
        g=nd(nt,'ShaderNodeMapping'); g.inputs['Scale'].default_value=(grain*.05,grain,1); l(vr.outputs[0],g.inputs['Vector'])
        n=nd(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=3; l(g.outputs[0],n.inputs['Vector'])
        # tone = flake value * fibre streak
        t=math_('MULTIPLY_ADD',sp.outputs[1],contrast,1-contrast/2); t=math_('MULTIPLY',t,math_('MULTIPLY_ADD',n.outputs[0],1.5,.25))
        q=nd(nt,'ShaderNodeVectorMath',operation='SUBTRACT'); q.inputs[1].default_value=(.5,.5,.5); l(v.outputs['Color'],q.inputs[0])
        if tone is None: tone,nrm=t,q.outputs[0]
        else:
            f=nd(nt,'ShaderNodeTexNoise'); f.inputs['Scale'].default_value=scale*1.4; f.inputs['Detail'].default_value=3; l(a.outputs[0],f.inputs['Vector'])
            fr=nd(nt,'ShaderNodeMapRange'); fr.inputs[1].default_value=.46; fr.inputs[2].default_value=.54; l(f.outputs[0],fr.inputs[0])
            x=nd(nt,'ShaderNodeMix'); l(fr.outputs[0],x.inputs[0]); l(tone,x.inputs[2]); l(t,x.inputs[3]); tone=x.outputs[0]
            y=nd(nt,'ShaderNodeMix',data_type='VECTOR'); l(fr.outputs[0],y.inputs[0]); l(nrm,y.inputs[4]); l(q.outputs[0],y.inputs[5]); nrm=y.outputs[1]
    ge=nd(nt,'ShaderNodeNewGeometry'); z=nd(nt,'ShaderNodeVectorMath',operation='SCALE'); z.inputs['Scale'].default_value=tilt*2; l(nrm,z.inputs[0])
    w=nd(nt,'ShaderNodeVectorMath',operation='ADD'); l(ge.outputs['Normal'],w.inputs[0]); l(z.outputs[0],w.inputs[1]); u=nd(nt,'ShaderNodeVectorMath',operation='NORMALIZE'); l(w.outputs[0],u.inputs[0]); l(u.outputs[0],b.inputs['Normal'])
    c=nd(nt,'ShaderNodeCombineColor'); l(math_('MULTIPLY',tone,base),c.inputs[0]); l(math_('MULTIPLY',tone,base*1.01),c.inputs[1]); l(math_('MULTIPLY',tone,base*1.12),c.inputs[2]); l(c.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.12
    l(b.outputs[0],out.inputs[0]); return m
