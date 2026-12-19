"""Bake portable base colours in UV space. The painted source mask stays unchanged."""
from pathlib import Path
import hashlib
import json
import bpy
import numpy as np
import uvmap

D=bpy.data
S=bpy.context.scene


def blend(a,b,w):
    m=np.clip(w,0.,1.)[...,None]
    return a+(b-a)*m


def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)


def falloff(x,y):
    return np.exp(-x*x-y*y)


def coordinates(size,window):
    x,y,w,h=window
    a=(np.arange(size,dtype='f')+.5)/size
    return (a[None,:]-x)/w,(a[:,None]-y)/h


def source_mask(path):
    image=D.images.load(str(path),check_existing=False)
    try:
        w,h=image.size
        if min(w,h)<32 or max(w,h)>4096:
            raise ValueError('Use a monochrome mask from 32 to 4096 px per side')
        raw=np.empty(w*h*4,dtype='f')
        image.pixels.foreach_get(raw)
        pixels=raw.reshape(h,w,4)
        return pixels[:,:,:3].mean(axis=2)*pixels[:,:,3]
    finally:
        D.images.remove(image)


def sample(mask,u,v):
    # Mirror the border in texture space so the original branch stays continuous.
    h,w=mask.shape
    x=(1-np.abs(1-u%2))*(w-1)
    y=(1-np.abs(1-v%2))*(h-1)
    i=x.astype(np.int32)
    j=y.astype(np.int32)
    k=np.minimum(i+1,w-1)
    l=np.minimum(j+1,h-1)
    p=x-i
    q=y-j
    return ((1-q)*(mask[j,i]*(1-p)+mask[j,k]*p)+q*(mask[l,i]*(1-p)+mask[l,k]*p)).astype('f')


def bake(zone,base,size,window,colors,card,mask,latitude=None):
    u,v=coordinates(size,window)
    rgb=np.empty((size,size,3),dtype='f')
    rgb[:]=base
    if zone=='Portrait':
        # Albedo marks use normalized head height, not raw texture latitude.
        if latitude is not None:
            v=np.interp(v,*latitude).astype('f')
        x=u-.5
        eye=.438+card['sculpt']['eye_level']
        lip=.16+card['sculpt']['lip_height']
        blush=falloff((abs(x)-.091)/.049,(v-eye+.10)/.068)
        lid=falloff((abs(x)-.067)/.044,(v-eye-.053)/.038)
        nose=falloff(x/.019,(v-.292)/.026)
        squint=falloff(x/.030,(v-lip)/.020)
        pigment=.27 if card['identity']['eye_open']>.75 else .125
        rgb=blend(rgb,colors['rose'],pigment*(blush+.66*nose+.59*lid))
        rgb=blend(rgb,colors['Lip'],.23*squint+.1*lid)
        rgb=blend(rgb,colors['Ivory'],.11*falloff(x/.016,(v-.311)/.017))
        rgb*=1-.045*smooth((v-.48)/.14)[...,None]
    elif zone in ('Iris','Halo'):
        theta=np.arctan2(v-.47,u-.5)
        edge=((u-.5)*2.)**2+((v-.5)*1.73)**2
        streaks=(.5+.5*np.cos(theta*33+np.sin(theta*8))**4)
        light=(.14+.86*(1-smooth((v-.08)/.83)))*streaks
        rgb=blend(rgb,colors['iris_light'],light*(.78 if zone=='Iris' else .46))
        rgb=blend(rgb,colors['eyes'],smooth((edge-.41)/.49)*.62)
        rgb=blend(rgb,colors['Ink'],.49*smooth((v-.53)/.48)+.16*smooth((edge-.67)/.33))
    elif zone in ('Lock','Shade','Crown'):
        # Root-to-tip gradients are shared, without baking a world-space lamp.
        t=np.clip(v,0,1)
        stripe=np.sin(97*u+2*np.sin(5*t))*.5+np.cos(187*u-4*t)*.35
        peak=t-.324-.018*np.sin(19*u)-stripe*.009
        fleck=(.44+.56*np.maximum(0,np.cos(64*u+np.sin(7*t)))**4)
        band=(.085*np.exp(-(peak/.073)**2)+.116*fleck*np.exp(-(peak/.016)**2))
        gain=.42 if zone=='Shade' else 1.
        rgb=blend(rgb,colors['shadow'],.53*(1-smooth(t/.21))+.28*falloff((t-.63)/.19,0))
        rgb=blend(rgb,colors['highlight'],gain*(band+.113*smooth((t-.67)/.39)+.015*(stripe+.9)))
    elif zone.startswith(('Sleeve','Skirt','Sash','Cuff')):
        inside=(u>=-.006)&(u<=1.006)&(v>=-.006)&(v<=1.006)
        skirt=zone=='Skirt'
        sleeve=zone.startswith('Sleeve')
        t=np.clip(v,0.,1.)
        hem=smooth((t-.05)/.8)
        light=(.056 if skirt else .028)*hem
        rgb=blend(rgb,colors['highlight'] if skirt else colors['ribbon'],light*inside)
        if mask is not None:
            # The repeat count follows each piece's physical proportions. Only the
            # outside of a cut receives print, with a clear seam allowance.
            aspect=window[2]/window[3]
            count=2 if sleeve else (4 if skirt else 1)
            density=count/aspect
            shift=.17 if zone.endswith('L') else .51
            pattern=sample(mask,u*count+shift,1.12-v*density)
            border=smooth((np.minimum(u,1-u)-.009)/.025)*smooth((np.minimum(v,1-v)-.012)/.027)
            if sleeve:
                border*=.24+.76*smooth((v-.43)/.25)
            if skirt:
                border*=.38+.62*smooth((v-.17)/.45)
            ink=colors['accent']*.70+colors['gold']*.30 if sleeve else colors['gold']*.63+colors['dress']*.37
            rgb=blend(rgb,ink,pattern*border*(.59 if sleeve else .85))
        # A thin woven line near the cuff or hem, well inside the piping.
        if skirt or sleeve:
            edge=.666 if skirt else .866
            line=falloff((v-edge)/.0026,0)+.55*falloff((v-edge-.011)/.0014,0)
            rgb=blend(rgb,colors['gold'],line*inside*.75)
    else:
        raise ValueError('Unsupported UV zone '+zone)
    return np.clip(rgb,0,1)


def texture(name,rgb,folder):
    """Write the albedo once, reopen the PNG and embed those exact bytes."""
    h,w=rgb.shape[:2]
    temp=D.images.new('Atelier Bake',width=w,height=h,alpha=False,float_buffer=True)
    path=folder/('AT_'+name+'.png')
    if path.exists():
        raise FileExistsError(path)
    try:
        pixels=np.ones((h,w,4),dtype='f')
        pixels[:,:,:3]=rgb
        temp.pixels.foreach_set(pixels.ravel())
        temp.update()
        temp.file_format='PNG'
        # Save a display-referred albedo without the scene's exposure or look.
        temp.filepath_raw=str(path)
        temp.save()
    finally:
        D.images.remove(temp)
    image=D.images.load(str(path),check_existing=False)
    image.pack()
    image.filepath='//textures/'+path.name
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if not image.packed_file or hashlib.sha256(image.packed_file.data).hexdigest()!=digest:
        raise ValueError('Packing failed '+name)
    return image,dict(size=[w,h],file='textures/'+path.name,sha256=digest)


def zone_for(obj):
    key=obj.name
    if key=='SM_Face':return 'Portrait'
    if key.startswith('SM_Iris.'):return 'Iris'
    if key.startswith('SM_Halo.'):return 'Halo'
    if key=='SM_Crown':return 'Crown'
    if obj.get('atelier_role')=='hair':
        return 'Shade' if obj.data.materials[0].name=='shadow' else 'Lock'
    if key=='SM_Skirt':return 'Skirt'
    if key in ('SM_Sleeve.L','SM_Sleeve.R','SM_Cuff.L','SM_Cuff.R'):
        return key[3:].replace('.','')
    if key=='SM_Sash':return 'Sash'


def assign(root,profile):
    if not S.get('atelier_construction') or S.get('atelier_clay'):
        raise ValueError('Use a reviewed construction master')
    card=json.loads(S['design'])
    pieces=[o for o in S.objects if o.type=='MESH' and o.find_armature()]
    folder=root/'textures'
    folder.mkdir(exist_ok=False)
    src=Path(__file__).resolve().parents[1]/'assets'/'wind-plum.png'
    mask=source_mask(src) if profile=='plum' else None
    from sample import rgb as to_linear
    colors={key:np.array(to_linear(code)[:3],dtype='f') for key,code in card['palette'].items()}
    colors.update({m.name:np.array(m.diffuse_color[:3],dtype='f') for m in D.materials})
    materials={}
    images={}
    charts={}
    mapping={}
    for o in pieces:
        charts[o.name]=uvmap.build(o,fit_face='portrait' in card)
        zone=zone_for(o)
        if not zone:continue
        old=o.data.materials[0]
        if zone not in materials:
            window=tuple(o['atelier_chart'])
            if zone in ('Lock','Shade'):
                window=(0.,.09,1.,.89)
            size=2048 if zone=='Skirt' else (1024 if zone in ('Portrait','SleeveL','SleeveR','Sash') else 512)
            latitude=None
            if charts[o.name]['layout']=='portrait':
                latitude=(o['atelier_face_v'],o['atelier_face_z'])
            rgb=bake(zone,colors[old.name],size,window,colors,card,mask,latitude)
            image,record=texture(zone,rgb,folder)
            mat=old.copy()
            mat.name='AT_'+zone
            mat['atelier_role']=old.name
            mat['atelier_map']=image.name
            materials[zone]=mat
            images[zone]=dict(record,material=mat.name,objects=[])
        mat=materials[zone]
        if mat['atelier_role']!=old.name:
            raise ValueError('Different palette roles in zone '+zone+' '+o.name+' '+old.name)
        o.data.materials[0]=mat
        images[zone]['objects'].append(o.name)
        mapping[o.name]=zone
    for mat in list(D.materials):
        if mat.get('atelier_cel') and mat.users:
            shade(mat)
    S['atelier_surface']=profile
    return dict(schema='atelier-surface-1',profile=profile,status='pass',charts=charts,
                mask_sha256=hashlib.sha256(src.read_bytes()).hexdigest() if mask is not None else None,
                textures=images,objects=len(pieces),textured=len(mapping),
                scope='Per object UV layout. Different objects may share texture space. Albedo only.')

def shade(mat):
    """Two paint bands plus highlights. Keep a live Principled branch for GLB and local edits."""
    tree=mat.node_tree
    nodes=tree.nodes
    link=tree.links.new
    bs=nodes.get('Principled BSDF')
    out=next(x for x in nodes if x.type=='OUTPUT_MATERIAL')
    for item in list(nodes):
        if item not in (bs,out):nodes.remove(item)
    role=mat.get('atelier_role',mat.name)
    texture_name=mat.get('atelier_map')
    bs.location=(200,-260)
    bs.label='Portable finish'
    out.location=(860,120)
    skin=role=='skin'
    hair=role in ('hair','shadow','highlight')
    eye=role in ('Ivory','eyes','iris_light','Ink','Lip','rose')
    gloss=role in ('boots','ribbon','accent')
    bs.inputs['Roughness'].default_value=(.26 if role=='gold' else .34 if gloss else
        .39 if hair else .67 if skin else .50 if role=='dress' else .61)
    def node(kind,name,x,y):
        item=nodes.new('ShaderNode'+kind)
        item.location=x,y
        item.label=item.name=name
        return item
    if texture_name:
        image=node('TexImage','Base colour',-1190,-260)
        image.image=D.images[texture_name]
        image.extension='EXTEND'
        image.interpolation='Linear'
        uv=node('UVMap','Unwrapped piece',-1430,-250)
        uv.uv_map=uvmap.LAYER
        link(uv.outputs[0],image.inputs[0])
        link(image.outputs[0],bs.inputs['Base Color'])
        base=image.outputs[0]
    else:
        swatch=node('RGB','Local colour',-780,-240)
        swatch.outputs[0].default_value=mat.diffuse_color
        base=swatch.outputs[0]
    geom=node('NewGeometry','Normal',-1350,440)
    dot=node('VectorMath','Paint light',-1130,440)
    dot.operation='DOT_PRODUCT'
    dot.inputs[1].default_value=(-.413,-.698,.585)
    link(geom.outputs['Normal'],dot.inputs[0])
    bands=node('ValToRGB','Paint bands',-890,440)
    shades=bands.color_ramp
    shades.interpolation='EASE'
    dark=(.97,.74,.77) if skin else ((.85,.85,.91) if eye else (.47,.52,.66) if hair else (.58,.61,.73))
    mid=(1.,.93,.92) if skin else (.92,.93,.97)
    lo=.045 if skin else .16
    hi=.58 if skin else .64
    stops=shades.elements
    stops[0].position=lo
    stops[0].color=(*dark,1.)
    stops[1].position=hi+.095
    stops[1].color=(1.055,1.05,1.04,1.)
    stops.new(lo+.085).color=(*mid,1.)
    stops.new(hi).color=(*mid,1.)
    link(dot.outputs['Value'],bands.inputs[0])
    edges=node('LayerWeight','Facing',-858,137)
    edge=node('ValToRGB','Edge colour',-625,128)
    edge.color_ramp.elements[0].position=.65 if not skin else .76
    edge.color_ramp.elements[1].position=.89
    link(edges.outputs['Facing'],edge.inputs[0])
    mix=node('MixRGB','Grazing shade',-318,387)
    mix.inputs[2].default_value=(.70,.47,.54,1.) if skin else (.37,.35,.44,1.)
    link(edge.outputs[0],mix.inputs[0])
    link(bands.outputs[0],mix.inputs[1])
    multiply=node('MixRGB','Paint over colour',-95,122)
    multiply.blend_type='MULTIPLY'
    multiply.inputs[0].default_value=1
    link(base,multiply.inputs[1])
    link(mix.outputs[0],multiply.inputs[2])
    emission=node('Emission','Paint',175,153)
    link(multiply.outputs[0],emission.inputs[0])
    shader=node('MixShader','Atelier finish',573,130)
    shader.inputs[0].default_value=(.60 if role=='gold' else .30 if gloss else
                    .05 if eye else .105 if skin else .145 if hair else .24)
    link(emission.outputs[0],shader.inputs[1])
    link(bs.outputs[0],shader.inputs[2])
    link(shader.outputs[0],out.inputs['Surface'])
    mat['atelier_painted']=1


def neutral():
    """Change the test light and tilt the painted key in memory for matching front shots."""
    for mat in D.materials:
        if mat.get('atelier_painted'):
            mat.node_tree.nodes['Paint light'].inputs[1].default_value=(.48,-.806,.34)
    for lamp in S.objects:
        if lamp.type=='LIGHT':
            lamp.location.x*=-1
            lamp.rotation_euler=(bpy.data.objects['SM_Face'].matrix_world.translation-lamp.location).to_track_quat('-Z','Y').to_euler()
            lamp.data.color=(1,1,1)
    world=S.world.node_tree.nodes.get('Background')
    world.inputs[0].default_value=(.91,.91,.91,1)


def checker():
    """Apply a procedural UV test to a disposable scene. Never persist this material."""
    mat=D.materials.new('UV scale test')
    mat.use_nodes=True
    tree=mat.node_tree
    link=tree.links.new
    checker=tree.nodes.new('ShaderNodeTexChecker')
    checker.inputs[1].default_value=(.05,.23,.28,1)
    checker.inputs[2].default_value=(.88,.9,.78,1)
    checker.inputs['Scale'].default_value=24
    coords=tree.nodes.new('ShaderNodeUVMap')
    coords.uv_map=uvmap.LAYER
    link(coords.outputs[0],checker.inputs[0])
    link(checker.outputs[0],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    for o in S.objects:
        if o.type=='MESH' and o.find_armature():
            for slot in o.material_slots:slot.material=mat
