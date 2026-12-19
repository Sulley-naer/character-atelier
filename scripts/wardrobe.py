"""Removable dress pieces for Atelier's Q dress. All coordinates in the template rest space."""
from math import cos, sin, pi, tau
import json
import bpy as b
from mathutils import Vector as V, Quaternion
from couture import SIDES, arm, H
import sample as core

NAME = '10   ATELIER  |  Embroidered overdress'
DETAILS = '11   ATELIER  |  Hair and boots'
PREFIX = 'SM_AT_'
PALETTES = {
    'apricot': ('E98048','A33923','FFF3E0','FFC767','48212B'),
    'midnight': ('333153','171429','FFF2D9','FFBF60','992F31'),
}
MATERIALS = ['AT_Silk','AT_Piping','AT_Lace','AT_Gilt','AT_Velvet','hair','highlight','shadow']
Z = V((0,0,1))
Y = V((0,1,0))


class Part:
    """Keep disconnected stitches in one editable mesh per role, material and bone."""
    def __init__(self, name, shade, bone):
        self.name = 'AT_'+name
        self.mat = MATERIALS[shade]
        self.bone = bone
        self.vertices, self.faces = [], []

    def strip(self, rows, close=True, caps=False):
        m = len(rows[0])
        start = len(self.vertices)
        for row in rows:
            self.vertices.extend(row)
        for i in range(len(rows)-1):
            a = start+i*m
            for k in range(m if close else m-1):
                j = (k+1)%m
                self.faces.append((a+k,a+j,a+m+j,a+m+k))
        if caps:
            self.faces.append(tuple(reversed(range(start,start+m))))
            self.faces.append(tuple(range(len(self.vertices)-m,len(self.vertices))))

    def string(self, points, width, taper=None, sides=6):
        points = list(map(V,points))
        rows = []
        prev = None
        for i,p in enumerate(points):
            t = (points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            if prev is None:
                u = t.orthogonal().normalized()
            else:
                u = (prev-t*prev.dot(t)).normalized()
                if u.length<.01:
                    u = t.orthogonal().normalized()
            v = t.cross(u)
            prev = u
            r = width*(taper[i] if taper else 1)
            rows.append([p+r*(u*cos(tau*j/sides)+v*sin(tau*j/sides)) for j in range(sides)])
        self.strip(rows,caps=True)

    def bead(self, p, r, axis=Z, length=None, steps=8):
        a = V(axis).normalized()
        u = a.orthogonal().normalized()
        v = a.cross(u)
        h = length or r
        rows = []
        for k in range(7):
            f = pi*(.998*k/6-.499)
            rows.append([V(p)+a*(h*sin(f))+r*cos(f)*(u*cos(tau*j/steps)+v*sin(tau*j/steps))
                         for j in range(steps)])
        self.strip(rows,caps=True)

    def build(self):
        if not self.vertices:
            return
        obj = core.mesh(self.name,self.vertices,self.faces,self.mat,self.bone)
        if obj.name!='SM_'+self.name or obj.data.validate():
            raise ValueError('Invalid part '+self.name)


def overskirt():
    # A scalloped overskirt with the two flower pins left exposed.
    fabric = Part('Silk',0,'spine_01')
    edge = Part('Braid',1,'spine_01')
    gold = Part('Embroidery',3,'spine_01')
    lace = Part('Pearls',2,'spine_01')
    def point(a,t,offset=0):
        # t=0 hem, t=1 waist
        h = .777 + .039*cos(8*a) + .057*cos(4*a) + .024*cos(16*a)
        z = h+(1.264-h)*t
        r = .702-.57*(z-.625)-.125*((z-.625)/.64)**4
        r += .021*sin(16*a)*(1-.8*t)+.006*cos(32*a)*(1-t)+offset
        return V((sin(a)*r,-cos(a)*r*.795,z+.076*cos(a)*r))
    def band(part,lo,hi,off):
        part.strip([[point(tau*j/256,t,off) for j in range(256)] for t in (lo,(lo+hi)/2,hi)])
    fabric.strip([[point(tau*j/256,k/16) for j in range(256)] for k in range(17)])
    band(edge,.0,.076,.003)
    for level in [.005,.075,.113]:
        gold.string([point(tau*j/256,level,.008) for j in range(257)],.0036)
    for i in range(16):
        a = tau*i/16
        def pos(u,t,d=.009):
            return point(a+u,t,d)
        gold.string([pos(0,.13),pos(0,.22),pos(0,.33),pos(0,.43)],.0034,[1,1,.76,.08])
        for s,_ in SIDES:
            for h in [.15,.255]:
                gold.string([pos(0,h),pos(.033*s,h+.058),pos(.054*s,h+.121)],
                             .008,[.2,1,.03])
            gold.string([pos(s*j*.014,.138+.073*sin(pi*j/14)) for j in range(15)],.0028)
            for j in range(5):
                lace.bead(pos(s*(.035+.037*j),.038,.012),.0065)
        lace.bead(pos(0,.45),.011)
        lace.bead(pos(0,.006),.014,Z,.018)
    for p in (fabric,edge,gold,lace):
        p.build()


def wrists():
    for s,t in SIDES:
        a,v = arm(s)
        rot = Z.rotation_difference(-v)
        silk = Part('Cuff'+t,0,'forearm'+t)
        braid = Part('CuffThread'+t,3,'forearm'+t)
        ivory = Part('CuffLace'+t,2,'forearm'+t)
        def circle(theta,d,r):
            return a+v*d+rot@V((r*cos(theta),r*sin(theta),0))
        silk.strip([[circle(tau*j/48,d,r) for j in range(48)]
                    for d,r in [(.575,.083),(.564,.091),(.521,.092),(.512,.088)]])
        for d in [.521,.565]:
            braid.string([circle(tau*j/48,d,.092) for j in range(49)],.0037)
        braid.string([circle(tau*j/120,.544+.014*sin(tau*j/10),.093) for j in range(121)],.0032)
        for j in range(12):
            ivory.bead(circle(tau*j/12,.544,.094),.006)
        for p in (silk,braid,ivory):
            p.build()


def accessories(pin):
    for s,t in SIDES:
        boot = Part('BootVelvet'+t,4,'shin'+t)
        thread = Part('BootThread'+t,3,'shin'+t)
        bow = Part('BootRibbon'+t,0,'shin'+t)
        def ankle(f,z,r):
            return V((s*.138+r*sin(f),-.96*r*cos(f),z))
        boot.strip([[ankle(tau*k/48,z,r) for k in range(48)]
                    for z,r in [(.217,.098),(.255,.098),(.268,.096)]])
        for h in [.222,.261]:
            thread.string([ankle(tau*j/48,h,.099) for j in range(49)],.0034)
        center = ankle(s*.38,.239,.115)
        for sign in [-1,1]:
            axis=V((sign,.25*sign*s,.43)).normalized()
            bow.bead(center+axis*.037,.022,axis,.046,12)
            thread.string([center+axis*.012-Y*.021,center+axis*.052-Y*.022,center+axis*.075-Y*.012],.0032)
            bow.string([center,(center.x+sign*.034,-.12,.198),(center.x+sign*.048,-.126,.157)],.012,[.8,1,.45])
        thread.bead(center-Y*.022,.016,steps=12)
        for p in (boot,thread,bow):
            p.build()
    if pin not in ('left','right'):
        return
    s=1 if pin=='left' else -1
    tilt=Quaternion(Z,s*.603)
    flower=V((s*.565,-.469,2.59))
    gilt=Part('Filigree',3,H)
    pearls=Part('PinPearls',2,H)
    def radial(a,r,front):
        return flower+tilt@V((sin(a)*r,-front,cos(a)*r))
    for i in range(18):
        a=tau*i/18
        gilt.string([radial(a,.061,.022),radial(a,.114,.023),radial(a,.182,.013)],
                    .004,[.8,1,.06])
        pearls.bead(radial(a,.069,.026),.008)
    gilt.string([radial(tau*i/48,.054,.041) for i in range(49)],.004)
    for j in range(3):
        x=.617+.046*j+.017
        z=1.903-j*.104
        y=-.199+j*.044-.021
        for h in [.024,.043]:
            gilt.string([(s*(x+.077*k/8),y,z+h+.009*cos(pi*k/4)) for k in range(-8,9)],.0032)
        for k in range(-2,3):
            pearls.bead((s*(x+.029*k),y,z+.009),.006)
    gilt.build()
    pearls.build()


def check_base():
    scene=b.context.scene
    if not scene.get('design'):
        raise ValueError('Expected a Character Atelier Q dress project')
    card=json.loads(scene['design'])
    if card.get('outfit','gown')!='gown':
        raise ValueError('This overdress requires the gown base')
    if any(c.name.startswith(('10   ATELIER','11   ATELIER')) for c in b.data.collections) or any(
            o.name.startswith(PREFIX) for o in b.data.objects) or any(k in b.data.materials for k in MATERIALS[:5]):
        raise ValueError('Outfit already installed or conflicting name')
    rigs=[o for o in scene.objects if o.type=='ARMATURE']
    if len(rigs)!=1 or len(rigs[0].data.bones)!=22 or not rigs[0].matrix_world.is_identity:
        raise ValueError('Expected the original 22-bone rig in template space')
    from mathutils import Matrix
    anchors={'Skirt':(1536,1344),'Blouse':(200,162),'Corset':(200,162)}
    for _,t in SIDES:
        anchors.update({'Cuff'+t:(192,146),'Boot'+t:(160,122),'Puff'+t:(336,290)})
    if card['pin'] in ('left','right'):
        anchors['SunGem']=(220,202)
    for name,(nv,nf) in anchors.items():
        obj=scene.objects.get('SM_'+name)
        if (not obj or obj.type!='MESH' or obj.find_armature()!=rigs[0] or not obj.visible_get()
            or obj.hide_render or obj.matrix_world!=Matrix.Identity(4)
            or (len(obj.data.vertices),len(obj.data.polygons))!=(nv,nf)):
            raise ValueError('Missing or incompatible base surface: '+name)
    if b.data.libraries or any(i.source in {'FILE','TILED','MOVIE','SEQUENCE'} and not i.packed_file
                               for i in b.data.images):
        raise ValueError('Use a local copy with packed resources')
    return card


def dress(palette):
    card=check_base()
    core.collection(NAME)
    for n,h in zip(MATERIALS[:5],PALETTES[palette]):
        core.material(n,h,.27 if n=='AT_Gilt' else .54,.5 if n=='AT_Gilt' else 0)
    overskirt()
    wrists()
    core.col['palette']=palette
    core.collection(DETAILS)
    accessories(card['pin'])
    if card['hair']=='cascade':
        ringlets()
    from fit import fit_meshes
    fit_meshes(card,[o for n in (NAME,DETAILS) for o in b.data.collections[n].objects])
    return {n:sorted(o.name for o in b.data.collections[n].objects) for n in (NAME,DETAILS)}


def ringlets():
    def smooth(pts):
        a=[V(p) for p in pts]
        x=[a[0]]+a+[a[-1]]
        result=[]
        for i in range(len(a)-1):
            p,q,r,s=x[i:i+4]
            for k in range(5):
                t=k/5
                result.append(q+.5*t*((r-p)+t*(2*p-5*q+4*r-s+t*(3*(q-r)+s-p))))
        return result+[a[-1]]
    for s,t in SIDES:
        hair=Part('Ringlets'+t,5,H)
        sheen=Part('AmberStrand'+t,6,H)
        low=Part('CopperStrand'+t,7,H)
        def lock(points,width,part=hair):
            curve=smooth([(s*x,y,z,w) for x,y,z,w in points])
            part.string([q.xyz for q in curve],width,[max(.02,q.w) for q in curve],10)
        lock([(.04,.315,2.913,.05),(.17,.593,2.665,.98),(.228,.662,2.283,1),
              (.231,.678,1.935,.98),(.322,.689,1.533,.9),(.514,.63,1.213,.83),
              (.571,.619,.955,.61),(.465,.615,.825,.48),(.416,.614,.883,.02)],.071)
        lock([(.277,.451,2.727,.01),(.411,.531,2.335,.85),(.49,.508,1.979,1),
              (.539,.581,1.554,.87),(.755,.54,1.061,.81),(.767,.533,.808,.71),
              (.619,.546,.654,.55),(.511,.574,.693,.03)],.05)
        lock([(.092,.487,2.751,.02),(.118,.664,2.442,.6),(.125,.683,2.003,.76),
              (.155,.697,1.628,.86),(.262,.694,1.332,1),(.441,.699,1.023,.82),
              (.411,.705,.811,.61),(.341,.7,.796,.04)],.016)
        lock([(.419,.349,2.61,.03),(.522,.406,2.251,.86),(.566,.454,1.771,1),
              (.637,.527,1.414,.88),(.817,.474,1.187,.69),(.799,.394,1.102,.03)],.018,low)
        lock([(.349,.251,2.764,.04),(.588,.35,2.517,.79),(.649,.393,2.088,.98),
              (.711,.361,1.665,1),(.946,.283,1.195,.94),(.913,.222,.865,.82),
              (.813,.26,.573,.68),(.902,.365,.434,.41),(.984,.372,.526,.02)],.038)
        lock([(.562,.075,2.624,.09),(.625,.185,2.338,.75),(.653,.249,1.853,1),
              (.691,.361,1.599,.78),(.959,.507,1.044,.77),(.98,.481,.771,.6),
              (.854,.437,.622,.03)],.015)
        lock([(.168,.664,2.645,.03),(.195,.73,2.382,.85),(.206,.743,2.119,1),
              (.225,.748,1.973,.02)],.005,sheen)
        lock([(.355,.376,2.795,.02),(.466,.535,2.497,.62),(.503,.55,2.243,1),
              (.525,.531,2.058,.03)],.007,sheen)
        lock([(.525,-.068,2.156,.03),(.588,-.081,1.864,.74),(.737,-.111,1.523,1),
              (.978,-.169,1.294,.71),(1.048,-.167,1.164,.02)],.008,sheen)
        for part in (hair,sheen,low):
            part.build()
