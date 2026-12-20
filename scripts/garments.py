"""Fitted double-skin garment patterns, cut around a separate base suit."""
from math import asin, sin, cos, pi
from couture import SIDES, collection, oval, path, B, V
from figure import mapped
from weave import TAU, ease, bump, interp, mix, spine, sleeve_bind, arm_point, shell, Net
from tailor import bind
from construction_review import ARMHOLE_SEGMENTS
from uniform import legs, star, torso


def ridge(d):
    """A ridge with shallow troughs on both sides, localized at a tension line."""
    return bump(d)-.39*bump((d-1.42)/1.08)-.25*bump((d+1.61)/1.19)


# Width and depth at the shoulder include the seam allowance. Each sleeve uses
# precisely the same edge loop as the front and back cuts, including its weights.
COAT=[
    (3.86,.690,.429,.012),(4.09,.627,.398,.012),(4.27,.546,.353,.012),
    (4.43,.491,.332,.013),(4.57,.508,.351,.016),(4.76,.509,.343,.015),
    (4.99,.530,.36,.007),(5.22,.593,.407,-.001),(5.41,.619,.413,-.009),
    (5.63,.656,.381,-.004),(5.78,.670,.33,.008),(5.91,.648,.279,.019),
    (6.018,.559,.227,.024),(6.061,.398,.217,.026),(6.095,.251,.207,.027)]
LOW, HIGH = 5.22, 6.018
ARC=ARMHOLE_SEGMENTS//2


class Jacket:
    def __init__(self,c):
        self.card=c
        self.courier=c['outfit']=='courier'
        self.hem=3.92 if self.courier else 4.09
        self.slack=c['construction']['ease']
        self.amp=c['construction']['folds']
        self.finish=c.get('relief')

    def section(self,z):
        w,d,mid=interp(COAT,z)
        waist=bump((z-4.57)/.65)
        loose=(.080*(self.slack-1)-(.0 if self.courier else .045)*waist)*ease((6.08-z)/.38)
        # The waist must enclose both the foundation and the inner garment.
        allowance=(.069 if self.card['outfit'] in ('orbit','haori') else .019)*ease((4.39-z)/.277)
        return w+loose+allowance,d+loose*.66+allowance*.85,mid

    def opening(self,s,z):
        if self.courier:
            return .074+.40*ease((z-4.20)/1.88)+s*(.018+.039*bump((z-self.hem)/.23))
        return s*(.017+.465*ease((z-5.06)/.795)+.126*bump((z-self.hem)/.17))

    def point(self,a,z,lift=0):
        w,d,mid=self.section(z)
        u,v=sin(a),cos(a)
        w-=(.043 if not self.courier else .058)*bump((z-LOW)/.202)*abs(u)**6
        ax=abs(u)
        # Diagonal pull from the button line towards the armhole. Folds settle
        # asymmetrically above the belt and dissolve at the chest.
        crease=.023*ridge((z-4.53-.13*ax+.047*u)/.063)*(.55+.45*ax)
        crease+=.017*ridge((z-4.754-.10*u+.061*v)/.082)*bump((ax-.72)/.41)
        crease+=.020*ridge((z-4.86-.51*ax-.04*u)/.073)*bump((ax-.84)/.32)
        crease-=.009*bump((ax-.60+.062*v)/.060)*bump((z-5.09)/.54)
        if v<0:
            crease+=.019*bump((ax-.36)/.101)*bump((z-5.09)/.66)
        lift+=self.amp*crease
        drop=.031 if self.card['outfit'] in ('orbit','haori') else .070
        z+=(-drop*(1-v)+.04*ax+.027*u)*bump((z-self.hem)/.24)
        z+=lift*.37*ease((z-5.78)/.26)
        return (u*(w+lift),mid-v*(d+lift),z)

    def layer(self,a,z,up=0,thick=.013):
        wt=spine(z)
        if LOW<z<HIGH and abs(a)<pi/2:
            factor=ease((abs(a)-self.seam(z)+.52)/.52)
            weight=.34*factor*bump((z-5.57)/.218)*ease((z-LOW)/.17)
            wt={B:1-weight,'upper_arm'+('.L' if a>0 else '.R'):weight}
        if self.finish and 4.96<z<6.06:
            # Lift both sides of the underarm smoothly. The back panel uses
            # angles around pi, so measure the opening in either quadrant.
            theta=asin(min(1.,abs(sin(a))))
            edge=ease((theta-self.seam(z)+.58)/.58)
            k=edge*(.245*bump((z-5.33)/.292)+.106*bump((z-5.81)/.24))
            k*=ease((z-4.946)/.246)*ease((6.06-z)/.11)
            if k:
                wt={B:1-k,'upper_arm'+('.L' if sin(a)>0 else '.R'):k}
        return self.point(a,z,up),self.point(a,z,up-thick),wt

    def seam(self,z):
        if not LOW<z<HIGH:
            return pi/2
        t=(z-LOW)/(HIGH-LOW)
        y=.242*(4*t*(1-t))**.51
        return pi/2-asin(y/self.section(z)[1])

    def panels(self):
        # Angle sampling keeps an even edge density near both ends of the hole.
        station=[LOW+(HIGH-LOW)*(.5-.5*cos(pi*i/ARC)) for i in range(ARC+1)]
        station[0],station[-1]=LOW,HIGH
        zs=[self.hem,self.hem+.019,self.hem+.068]
        zs.extend(self.hem+.128+(LOW-self.hem-.128)*i/22 for i in range(22))
        armhole_row=len(zs)
        zs.extend([*station,6.041,6.06,6.078,6.095])
        for s,t in SIDES:
            panel=[]
            for z in zs:
                start,stop=self.opening(s,z),s*self.seam(z)
                panel.append([self.layer(start+(stop-start)*j/18,z) for j in range(19)])
            front=shell('Front'+t,panel,'dress','front',False)
            front['atelier_armhole_row']=armhole_row
        back=[]
        for z in zs:
            a=self.seam(z)
            back.append([self.layer(pi+a*(i/20-1),z) for i in range(41)])
        rear=shell('Back',back,'dress','back',False)
        rear['atelier_armhole_row']=armhole_row
        bib=[[self.layer(a,z,-.019,.008) for a in
              [(-.14 if self.courier else -.72)+i*(.86 if self.courier else 1.44)/18 for i in range(19)]]
             for z in zs]
        shell('Underlap',bib,'ribbon' if self.courier else 'dress','insert',False)
        for s,t in SIDES:
            rim=[]
            for i in range(2*ARC):
                z=station[min(i,2*ARC-i)]
                a=self.seam(z)
                a=pi-a if i<=ARC else a
                rim.append(self.layer(s*a,z))
            self.sleeve(s,t,rim)

    def sleeve(self,s,t,rim):
        # The cap is set into the cut armhole. Warp the first stations into
        # the direction of the arm, then transition to the elbow and wrist.
        card=self.card
        cut=card.get('sleeve_form')
        if cut:
            import sleeve_form
        def ready(o,i,w):
            return mapped(o,card),mapped(i,card),w
        rows=[[ready(*p) for p in rim]]
        def fabric(d,a):
            u,v=-cos(a),sin(a)
            r,h=interp([(.22,.218,.221),(.46,.204,.208),(.70,.185,.195),
                        (.87,.174,.181),(1.05,.162,.17),(1.20,.157,.16),
                        (1.38,.174,.181),(1.61,.171,.168),(1.85,.164,.151),
                        (2.01,.158,.141),(2.095,.119,.105),(2.28,.097,.084)],d)
            fold=.012*ridge((d-.676+.193*u-.079*v*s)/.081)*(.62-.38*u)
            fold+=.019*ridge((d-.994+.117*u+.045*v*s)/.061)*(.72-.28*u)
            fold+=.017*ridge((d-1.266-.149*u-.036*v)/.061)*(.58+.42*v*v)
            fold+=.011*ridge((d-1.481-.128*u+.081*v)/.087)*(.65+.35*v)
            fold+=.023*ridge((d-1.947-.073*u+.052*v)/.059)*(.59+.41*v*v)
            fold+=.012*ridge((d-1.79+.118*v+.037*s)/.075)*(.64+.36*u)
            fold+=.009*cos(5*a+2.9*d)*bump((d-2.008)/.131)
            if self.finish:
                # Bias compression towards the inside of the elbow. Release
                # the opposing diagonal across the forearm, then gather the
                # surplus fabric into the fixed circumference of the cuff.
                fit=self.finish['sleeve_fit']
                grip=self.finish['crease']
                pressure=.54+.36*u-.10*v
                line=d-1.096-.138*u-.086*v+.021*s
                detail=.018*ridge(line/.058)*pressure
                detail+=.014*ridge((line+.144-.077*v)/.052)*(.71-.28*u)
                detail+=.019*ridge((d-1.307+.128*u-.156*v)/.066)*(.53-.47*v)
                detail+=.013*ridge((d-1.473-.131*u+.113*v)/.075)*(.51+.49*v)
                detail+=.013*ridge((d-.562+.226*u+.108*v)/.065)*bump((u+.57)/.53)
                detail+=.010*ridge((d-.372-.128*u+.044*s)/.086)*bump((v+.78)/.47)
                gather=bump((d-1.941)/.143)
                detail+=gather*(.012*cos(4*a+3.2*d+.38*s)+.006*cos(7*a-1.93*d))
                detail+=.021*ridge((d-1.937-.058*u+.088*v*s)/.06)*(.63-.37*u)
                # A descending pair of folds changes direction from the
                # elbow to the cuff. Their ends fade at the side seams.
                outer=bump((v+.82)/.49)
                detail+=outer*(.015*ridge((d-1.10+.161*u+.029*s)/.044)
                              +.012*ridge((d-1.45-.183*u)/.052))
                detail+=.012*ridge((d-1.851+.113*u-.034*s)/.049)*outer
                fold=.38*fold+detail*grip
                r-=.015*fit*bump((d-.414)/.411)*(.60+.40*u)
                h-=.016*fit*bump((d-.431)/.433)
                # A low shoulder needs more fabric behind the deltoid when
                # the arm travels forward. Localize it to the back quadrant.
                breath=(.028+.023*ease(self.card['physique']['shoulder_drop']/.10))
                pad=breath*bump((d-.29)/.293)*ease((v+.03)/.74)
                r+=pad*.76
                h+=pad
                r+=.009*bump((d-1.216)/.196)
                h+=.008*bump((d-1.199)/.177)
                # Ease is always positive, even for close cuts with deep folds.
                fold=max(-.017,fold)
            if 'silhouette' in card:
                gain=.055 if card['outfit'] in ('haori','gi') else .0
                fullness=gain+.085*(card['silhouette']['sleeve']-1)
                puff=ease((d-1.18)/.53)*ease((2.076-d)/.21)
                r+=fullness*puff*(.97+.28*u+.134*cos(6*a+d))
                h+=fullness*puff*(1+.147*sin(5*a-d))
            delta=(self.slack-1)*.054+self.amp*fold
            if cut:
                return sleeve_form.fabric(d,a,s,r+delta,h+delta,cut)
            return r+delta,h+delta
        def ring(d,a,r,h,thickness=.011):
            u,v=-cos(a),sin(a)
            def p(offset):
                x=u*(r+offset)+.009*bump((d-1.49)/.23)
                y=v*(h+offset)+.017*bump((d-1.20)/.15)-.012*bump((d-.65)/.30)
                return mapped(arm_point(s,d,x,y),card,region='arm')
            return p(0),p(-thickness),sleeve_bind(d,t,u if self.finish else None)
        angles=[TAU*i/(2*ARC) for i in range(2*ARC)]
        for j in range(1,7):
            f=j/6
            row=[]
            for a,(outer,inner,edge) in zip(angles,rows[0]):
                u=-cos(a)
                d=.255-.324*u
                r=.222-.041*bump((u+1)/.33)
                if self.finish:
                    fit=self.finish['sleeve_fit']
                    r-=.014*fit*ease((u+1)/.65)
                    extra=.026*max(0,sin(a))
                    o,i,wt=ring(d,a,r+.64*extra,.228-.016*fit+extra)
                else:
                    o,i,wt=ring(d,a,r,.228)
                # A convex cap and a concave hollow on the underarm side.
                def step(p,q):
                    co=V(mix(p,q,f))
                    crown=.034*max(0,u)
                    if self.finish:
                        crown+=.018*max(0,u)+.047*fit*max(0,-u)**2
                        crown+=.012*sin(3*a-.24*s)*self.finish['crease']*max(0,u)
                    # Round the underside on a low shoulder. Without this
                    # extra arc the cap tangent can turn parallel to the rim.
                    roll=ease((card['physique']['shoulder_drop']-.084)/.056)
                    crown+=.046*roll*bump((u+.67)/.45)*max(0,sin(a))
                    co.z+=crown*sin(pi*f)*card['height_cm']*.01/card['heads']
                    if cut:
                        co=sleeve_form.crown(co,a,f,s,card)
                    return co
                bias=card['physique']['shoulder_drop']
                lead=.34+.90*ease((bias-.10)/.04) if sin(a)>0 else .33-.52*ease(-bias/.09)
                fac=f-min(.95,lead*max(0,cos(a)))*f*(1-f)
                weight={bone:v*fac for bone,v in wt.items()}
                for bone,v in edge.items():
                    weight[bone]=weight.get(bone,0)+v*(1-fac)
                row.append((step(outer,o),step(inner,i),weight))
            rows.append(row)
        for j in range(1,9):
            f=j/8
            row=[]
            for a in angles:
                d=(.255+.324*cos(a))*(1-f)+.755*f
                r,h=fabric(d,a)
                r-=(.032 if self.finish else .036)*(1-f)*bump((cos(a)-1)/.33)
                row.append(ring(d,a,r,h))
            rows.append(row)
        steps=65 if self.finish else 36
        for j in range(1,steps+1):
            d=sleeve_form.station(j+14) if cut else .755+(2.151-.755)*j/steps
            rows.append([ring(d,a,*fabric(d,a)) for a in angles])
        # Orient the lining along local surface normals through the cap,
        # where a radial thickness would reverse across the armpit.
        for _ in range(5):
            old=rows[:]
            for j in range(1,15):
                cap=[]
                for i,(o,inner,wt) in enumerate(old[j]):
                    adj=(old[j-1][i][0]+old[j+1][i][0]+old[j][i-1][0]+old[j][(i+1)%len(angles)][0])*.25
                    cap.append((o.lerp(adj,.65),inner,wt))
                rows[j]=cap
        for j in range(15):
            for i,(o,inner,wt) in enumerate(rows[j]):
                prev=rows[j][i-1][0]
                post=rows[j][(i+1)%len(angles)][0]
                v=rows[j+1][i][0]-rows[max(0,j-1)][i][0]
                normal=(post-prev).cross(v).normalized()*s
                q=o-normal*(.006+.003*ease(j/4))*card['height_cm']*.01/card['heads']
                rows[j][i]=(o,q,wt)
        sleeve=shell('Sleeve'+t,rows,'dress','sleeve',ready=True)
        if self.finish:
            sleeve['atelier_crease']=self.finish['crease']
        if cut:
            sleeve_form.flex(sleeve,card,s,t)
        def band(name,ds,mat):
            shell(name+t,[[ring(d,a,r,r-.013,.010) for a in angles]
                          for d,r in ds],mat,'cuff',ready=True)
        if self.finish:
            band('Cuff',[(2.045,.159),(2.051,.166),(2.068,.166),(2.099,.157),
                         (2.146,.148),(2.219,.140),(2.264,.141),(2.284,.143),
                         (2.295,.142),(2.301,.138)],'ribbon')
        else:
            band('Cuff',[(2.047,.166),(2.067,.164),(2.161,.145),(2.277,.139),(2.30,.142)],'ribbon')
        for j,(d,r) in enumerate([(2.060,.173),(2.253,.148)]):
            band('Piping'+str(j),[(d,r),(d+.013,r+.002),(d+.026,r-.004)],'gold')
        for j,d in enumerate((2.123,2.189)):
            ob=oval('Stud'+t,arm_point(s,d,.058,-.132+.008*j),(.021,.015,.021),'gold','forearm'+t)
            for v in ob.data.vertices:
                v.co=mapped(v.co,card,region='arm')
            ob['atelier_fitted']=True


    def details(self):
        # A fitted strip samples the same surface as its host, including darts.
        def band(name,start,end,lift,mat,depth=.010):
            rows=[]
            for i in range(5):
                z=start+(end-start)*i/4
                rows.append([self.layer(TAU*j/72,z,lift,depth) for j in range(72)])
            return shell(name,rows,mat,'band')

        belt=4.315 if self.courier else 4.384
        band('Belt',belt-.09,belt+.087,.032,'boots',.024)
        for z in (belt-.078,belt+.061):
            band('BeltEdge',z,z+.012,.039,'gold')
        x,y,z=self.point(0,belt,.054)
        oval('CompassCase',(x,y,z),(.123,.032,.102),'gold',torso,N=24)
        oval('CompassGlass',(x,y-.023,z),(.093,.021,.076),'ribbon',torso,N=24)
        star('Compass',(x,y-.045,z),.078,'gold',torso)
        for s,t in SIDES:
            for j,a in enumerate((.71,1.72,2.63)):
                loop=[[self.layer(s*(a+.119*(i/4-.5)),belt+h,.049,.019)
                       for i in range(5)] for h in (-.116,-.081,-.06,.007,.069,.086,.112)]
                shell('Keeper'+t,loop,'ribbon','band',False)
            # A welt slants towards the side seam.
            pocket=[]
            for j in range(15):
                u=j/14
                a=s*(.489+.595*u)
                z=4.535+.286*u-.036*sin(u*pi)
                pocket.append([self.layer(a,z+.077*v,.019+.006*sin(pi*v)) for v in (0,.21,.5,.79,1)])
            shell('Welt'+t,pocket,'ribbon','pocket',False)
            # Centre back seam, cut yoke and a narrow raised hem.
            def yoke(u):
                a=pi+s*u*1.09
                return a,5.48+.298*u*u
            rows=[]
            for j in range(21):
                u=j/20
                a,z=yoke(u)
                rows.append([self.layer(a,z+h,.021-.011*h/.167) for h in (0,.018,.064,.119,.167)])
            shell('StormYoke'+t,rows,'ribbon','yoke',False)
            pts=[self.point(pi+s*(.475+.117*u),belt+.095+1.19*u,.003)
                 for u in [i/14 for i in range(15)]]
            path('PrincessSeam'+t,pts,.008,'ribbon',torso,.81,N=8,steps=2)
            hem=[]
            for j in range(45):
                start=self.opening(s,self.hem)
                a=start+(s*pi-start)*j/44
                hem.append([self.layer(a,self.hem+h,.009,.009) for h in (.006,.018,.066,.078)])
            shell('Hem'+t,hem,'ribbon','edging',False)
        if self.courier:
            self.courier_details()
        else:
            self.meridian_details()

    def collar(self):
        levels=[(6.038,.426,.281),(6.064,.334,.250),(6.093,.259,.229),
                (6.137,.215,.211),(6.169,.211,.209)]
        rows=[]
        for z,w,d in levels:
            row=[]
            for j in range(57):
                a=.098+(TAU-.196)*j/56
                def pt(lift):
                    return ((w+lift)*sin(a),.023-(d+lift)*cos(a),z-(.052+.087*ease((6.169-z)/.13))*max(0,cos(a))**3)
                row.append((pt(0),pt(-.014),B))
            rows.append(row)
        shell('StandCollar',rows,'ribbon','collar',False)

    def courier_details(self):
        self.collar()
        facing=[]
        for j in range(32):
            z=4.403+(5.914-4.403)*j/31
            a=self.opening(-1,z)
            facing.append([self.layer(a-.141*u,z,.022+.008*sin(pi*u)) for u in (0,.14,.35,.65,.86,1)])
        shell('Placket',facing,'ribbon','placket',False)
        path('FlyBraid',[row[1][0] for row in facing],.009,'gold',torso,.83,N=8,steps=2)
        for z in (4.668,4.983,5.306,5.616):
            a=self.opening(-1,z)-.079
            oval('PressStud',self.point(a,z,.034),(.028,.014,.028),'gold',torso)
        # Embossed postal wings, seated directly on the left front panel.
        for j in range(3):
            pts=[(*self.point(-a,5.603-.048*j+.061*u*u,.016),1-.84*u) for u,a in
                 [(i/8,.411+(.521-.08*j)*i/8) for i in range(9)]]
            path('Wing',pts,.028,'gold',torso,.57,N=8,steps=2)
        x,y,z=self.point(-.375,5.552,.024)
        oval('Badge',(x,y,z),(.074,.029,.076),'ribbon',torso,N=22,tilt=-.27)
        star('BadgeCross',(x,y-.035,z),.059,'gold',torso)
        # Pleated scarf. The wrap dips under the chin, rising to a knot beside
        # the opening. Its free end is a separate curved piece with two skins.
        rows=[]
        for j in range(16):
            f=j/15
            row=[]
            for i in range(64):
                a=TAU*i/64
                u,v=sin(a),cos(a)
                z=6.053+.133*f-(.279-.163*f)*max(0,v)**2+.036*u-.028*cos(a+.29)*sin(f*pi)
                fold=.027*cos(4*pi*f+1.51*u+.47*v)*(.5+.5*sin(pi*f))
                w=.434-.196*f+.049*sin(pi*f)+fold
                d=.381-.119*f+.067*sin(pi*f)+fold-.07*max(0,-v)*(1-f)
                def pt(delta):
                    return ((w+delta)*u,.014-(d+delta)*v,z)
                row.append((pt(0),pt(-.016),B))
            rows.append(row)
        shell('Wrap',rows,'accent','scarf')
        # Gather one end into a diagonally rolled band. The knot's two
        # rounded lips and oblique channel follow the direction of tension.
        knot=[]
        for j in range(19):
            f=j/18
            row=[]
            for i in range(36):
                a=TAU*i/36
                u,v=sin(a),cos(a)
                channel=f+.093*u-.058*v
                fold=.011*ridge((channel-.253)/.111)+.009*ridge((channel-.747)/.108)
                radius=.076+.039*sin(pi*f)**.53+fold
                def wrap(lift):
                    dx=(radius+lift)*u
                    dz=.187*(f-.5)+.012*sin(a+.57)
                    return (.324+.928*dx+.373*dz,
                            -.328-(radius+lift-.006)*v-.012*sin(pi*f),
                            5.872-.373*dx+.928*dz)
                row.append((wrap(0),wrap(-.012),B))
            knot.append(row)
        shell('Knot',knot,'accent','scarf')
        tail=[]
        for j in range(24):
            f=j/23
            row=[]
            for i in range(9):
                u=i/8-.5
                z=5.87-.782*f+.107*u*f**4+.079*f**6*(1-abs(2*u))
                a=.525-.064*sin(f*pi)+.293*f+.374*u*(.39+.63*ease(f/.41))
                lift=.079+.041*sin(pi*f)-.036*cos(f*TAU+.37)+.047*u+.025*sin(u*8+f*3)
                row.append(self.layer(a,z,lift,.015))
            tail.append(row)
        shell('ScarfEnd',tail,'accent','scarf',False)
        path('TailBar',[p[0] for p in tail[-5]],.012,'gold',torso,N=8,steps=2)

    def meridian_details(self):
        self.collar()
        for s,t in SIDES:
            # The notch is cut into the outside edge of the folded lapel.
            outline=[(5.082,.027),(5.252,.190),(5.525,.312),(5.716,.421),
                     (5.782,.466),(5.819,.252),(5.848,.423),(5.976,.363),(6.06,.139)]
            rows=[]
            for j in range(37):
                z=5.082+.978*j/36
                w=interp(outline,z)[0]
                row=[]
                for i in range(9):
                    u=i/8
                    a=self.opening(s,z)+s*w*u
                    lift=.019+.027*sin(u*pi)+.020*(1-u)+.029*bump((z-5.85)/.16)
                    row.append(self.layer(a,z,lift,.014))
                rows.append(row)
            shell('Lapel'+t,rows,'ribbon','lapel',False)
            path('LapelCord'+t,[r[-2][0] for r in rows],.008,'gold',torso,N=8,steps=2)
            for z in (4.713,4.885,5.057):
                oval('Button'+t,self.point(.208*s,z,.014),(.029,.018,.029),'gold',torso)
            path('TieEnd'+t,[(0,-.382,5.819,.69),(s*.084,-.463,5.59,1),
                 (s*.123,-.493,5.425,.86),(s*.091,-.467,5.261,.16)],.059,'accent',B,.34)
            path('Bow'+t,[(s*.017,-.392,5.81,.53),(s*.126,-.417,5.838,.98),
                 (s*.212,-.372,5.859,1.28),(s*.245,-.34,5.85,.98)],.085,'accent',B,.48)
        oval('Brooch',(0,-.439,5.793),(.081,.043,.099),'gold',B,N=22)
        oval('Stone',(0,-.476,5.793),(.059,.024,.079),'eyes',B,N=18)
        star('Polar',(0,-.499,5.807),.034,'Ivory',B)


def trousers(c):
    """A double cloth pattern with one shared fork, two open ankles and a waist."""
    net=Net()
    k=c['construction']
    loose=c['outfit']=='courier'
    profile=[(.788,.133,.158,.023),(.873,.145,.171,.031),
             (.959,.185,.213,.033),(1.081,.217,.240,.04),
             (1.26,.224,.254,.036),(1.50,.216,.245,.015),
             (1.74,.204,.218,-.023),(1.86,.198,.221,-.042),
             (1.976,.202,.224,-.051),(2.076,.212,.221,-.039),
             (2.223,.218,.235,-.018),(2.46,.236,.265,.002),
             (2.66,.258,.282,.011),(2.92,.282,.307,.018),
             (3.14,.299,.325,.02),(3.20,.302,.327,.02)]
    spec=c.get('lower_form')
    rows=53
    if spec:
        import lower_form
        rows=lower_form.LEG_ROWS
        starts={}
        compression=ease((k['folds']-.94)/.32)*ease((spec['knee']-.91)/.30)
    shared={}
    waists=[]
    ankles={}
    for inside in (False,True):
        th=.010 if inside else 0
        for s,t in SIDES:
            def add(p,region='leg',key=None):
                v=mapped(p,c,region=region)
                if key is not None:
                    v.x=0
                    if (key,inside) not in shared:
                        shared[key,inside]=net.add(v,bind(p))
                    return shared[key,inside]
                if p[2]<2.62:
                    span=.706 if loose else .624
                    if spec:
                        span+=(.165+.061*compression)*ease((p[1]+.185)/.316)
                    f=ease((p[2]-1.985)/span+.5)
                    return net.add(v,{'thigh'+t:f,'shin'+t:1-f})
                return net.add(v,bind(p))
            old=None
            if spec:
                starts[t,inside]=len(net.points)
            for j in range(rows):
                z=.788+2.412*j/(rows-1)
                w,d,cy=interp(profile,z)
                cut=(.04*(k['ease']-1)-(.0 if loose else .018))*ease((z-.85)/.33)*ease((3.14-z)/.6)
                row=[]
                for i in range(48):
                    a=pi*((i/32-.5)*1.36 if i<=32 else .68+(i-32)*.04)
                    u,v=cos(a),sin(a)
                    # Kneecap stays smooth. Folds fan from the back of the
                    # knee and settle above the boot, differently on each side.
                    cloth=.019*ridge((z-1.849-.107*u+.047*v*s)/.070)*(.55+.45*v)
                    cloth+=.023*ridge((z-2.109+.147*u-.076*v+.021*s)/.070)*(.72+.28*u)
                    cloth+=.013*ridge((z-2.246-.096*u-.11*v)/.076)*(.56-.44*v)
                    cloth+=.022*ridge((z-1.075+.073*u+.064*v*s)/.056)
                    cloth+=.013*ridge((z-1.232-.084*u+.046*v)/.064)*(.51+.49*u)
                    cloth+=.008*sin(5*a+1.21*z)*bump((z-1.106)/.135)
                    # Bias folds below the hip open into a much straighter
                    # pressed line on the shin. Keep bulk off the inside seam.
                    cloth+=.022*ridge((z-3.037-.17*u-.025*s)/.079)*max(0,-v)
                    cloth+=.013*ridge((z-2.853+.23*u+.037*s)/.073)*max(0,-v)*bump((u-.52)/.57)
                    cloth+=.014*ridge((z-3.094+.19*u)/.066)*max(0,v)
                    cloth+=.009*bump(v/.14)*max(0,u)*ease((z-.925)/.27)
                    fold=(cloth*k['folds']+cut)*(1-.60*max(0,-u))
                    pressed=(.019 if loose else .013)*max(0,-v)**44*(1-.87*bump((z-1.99)/.35))
                    pressed+=.013*max(0,v)**32*ease((z-2.27)/.58)
                    if spec:
                        fold-=.55*cloth*k['folds']*bump((z-1.146)/.22)*(1-.60*max(0,-u))
                        spread,line=lower_form.press(z,u,v,s,spec)
                        # Positive ease at the popliteal hollow: narrow fits
                        # still need space behind a deeply flexed knee.
                        support=(.005+.023*ease((1.07-k['ease'])/.20))
                        fold+=spread+support*bump((z-2.132)/.226)*ease((v+.12)/.95)
                        # Damp excess relief near the centre of a deep fold.
                        # Let the crease separate into two softer side pulls.
                        tuck=compression*bump((z-2.132)/.159)*ease((v-.42)/.56)
                        fold+=(.033-fold)*.60*tuck
                        pressed+=line
                    x=.343+(w-th+fold)*u
                    x-=(.012+.081*(c['physique']['thigh']-c['physique']['pelvis']))*ease((z-2.54)/.67)*max(0,u)**2
                    row.append(add((s*x,cy+(d+fold-th+pressed)*v,z)))
                if old:
                    net.bridge(old,row)
                elif inside:
                    net.bridge(ankles[s],row)
                else:
                    ankles[s]=row
                old=row
            fork=[]
            for i in range(48):
                if i<=32:
                    a=pi*i/32
                    x=(.646-th)*sin(a)
                    y=.02-(.347-th)*cos(a)
                    z=3.475+.043*sin(a)**2
                else:
                    a=pi*(i-32)/16
                    x,y,z=0,.02+(.347-th)*cos(a),3.475-(.192-th)*sin(a)
                fork.append(add((s*x,y,z),'torso',('fork',i) if i==0 or i>=32 else None))
            mid=[]
            for i,(a,b) in enumerate(zip(old,fork)):
                x,y,z=mix(net.points[a],net.points[b],.48)
                mid.append(net.add((x,y,z),bind((4*x,4*y,3.32))))
            net.bridge(old,mid)
            net.bridge(mid,fork)
            old=fork[:33]
            for z,w,d,cy in [(3.574,.645,.355,.018),(3.704,.634,.378,.019),
                             (3.81,.621,.377,.012),(3.98,.57,.353,.011),
                             (4.09,.535,.332,.01),(4.192,.489,.309,.01),
                             (4.248,.462,.301,.01)]:
                new=[]
                for i in range(33):
                    a=pi*i/32
                    pull=.015*bump((a-.58-.47*(z-3.675))/.103)*bump((z-3.702)/.216)
                    pull+=.009*bump((a-1.564)/.069)*ease((4.058-z)/.28)
                    pull+=.014*ridge((z-3.574-.165*sin(a))/.081)*max(0,cos(a))
                    pull*=k['folds']*ease((4.008-z)/.272)*ease(a/.148)
                    p=(s*(w-th+pull)*sin(a),cy-(d-th+pull)*cos(a),z)
                    new.append(add(p,'torso',(z,i) if i in (0,32) else None))
                net.bridge(old,new,False)
                old=new
            if inside:
                net.bridge(waists[0 if s==1 else 1],old,False)
            else:
                waists.append(old)
    ob=net.finish('Trousers','ribbon','trousers',ready=True)
    ob['atelier_layers']=2
    if spec:
        lower_form.flex(ob,c,starts)


def skirt(c):
    k=c['construction']
    spec=c.get('lower_form')
    count=168
    if spec:
        import lower_form
        count=lower_form.COLS
    # Irregular gathers widen and travel around the body on their way down.
    # The back drops further than the front. A second free hem peeks through.
    from functools import lru_cache
    @lru_cache(maxsize=20000)
    def pleats(a,t):
        return lower_form.drape(a,t,spec,k['folds'],c.get('drape_form'))
    def point(a,t,lift):
        side=sin(a)
        front=cos(a)
        drift=.112*sin(a+.61)*t+.055*sin(3*a+.1)*t*t
        phase=13*(a+drift)+.693*sin(4*a+.28)+.382*sin(5*a-1.46*t)
        release=ease((t-.072)/.64)
        fold=sin(phase)-.221*sin(phase*2+.651)+.272*cos(7*a-1.39*t)
        fold*=.81+.19*sin(3*a+.205)
        gravity=.061*release+.014*t
        flare=(k['flare']-1)*.425*t
        r,h=interp([(0,.472,.309),(.116,.544,.342),(.248,.664,.412),
                    (.54,.772,.542),(.8,.90,.658),(1.10,1.063,.792)],t)
        r+=flare
        h+=flare*.83+.019*bump((t-.193)/.111)*max(0,front)
        relief=lift+gravity*k['folds']*fold
        z=4.27-1.807*t+t*(.163*front-.061*side+.035*sin(3*a-.28))
        if spec:
            # Add front-hip ease where the inner wall approaches the
            # flexing pelvis, fading it out before the jacket overlap.
            breath=.021*bump((t-.145)/.075)*ease(t/.095)*ease((front-.14)/.64)
            h+=breath
            r+=.63*breath
            fold,drop=pleats(a,t)
            relief=lift+fold
            z+=drop
        else:
            z+=release*(.028*cos(phase+.33)+.021*sin(6*a+1.7*t))
        if 'silhouette' in c:
            extra=.47 if c['outfit']=='haori' else 0.
            z-=t*t*(extra+.59*(c['silhouette']['train']-1))*(.81-.34*front+.16*side)
            r+=.123*extra*t*t
            h+=.24*extra*t*t
        p=((r+relief)*side,.018-(h+relief)*front,z)
        # Follow the hips enough to clear a step without gluing the hem to
        # one thigh. This is an FK approximation, not cloth simulation.
        w=ease((t-.069)/.617)
        if spec and c['outfit']=='haori':
            front_zone=ease((front-.18)/.72)
            w+=front_zone*(ease((t-.021)/.753)-w)
        if 'drape_form' in c and c['outfit']=='orbit':
            # A short, lifted front panel needs a wider weight transition.
            # Keep lining and trims in phase during a deep knee bend.
            w+=ease((front-.12)/.65)*(ease((t-.02)/.734)-w)
        l=ease((side+.48)/.96)
        wt={'thigh.L':w*l,'thigh.R':w*(1-l),'spine_01':1-w}
        if c['outfit']=='haori':
            # Let the rear train hang from the pelvis at the knee. Transfer
            # weights continuously across the pleats, hems and both skins.
            hang=.625*ease((p[1]+.29)/.92)*ease((3.39-z)/1.39)
            wt={'thigh.L':w*l*(1-hang),'thigh.R':w*(1-l)*(1-hang),
                'spine_01':1-w,'root':w*hang}
        if spec and c['outfit']=='orbit':
            hang=.48*ease((p[1]+.18)/.88)*ease((3.63-z)/1.33)
            wt={'thigh.L':w*l*(1-hang),'thigh.R':w*(1-l)*(1-hang),
                'spine_01':1-w,'root':w*hang}
        # Map by the pelvis, even though the skirt is driven by both
        # thighs. Leg mapping would displace the centre with ankle spacing.
        return mapped(p,c,region='torso'),wt
    def ring(name,levels,material,thick=.009):
        rows=[]
        for t,lift in levels:
            row=[]
            for i in range(count):
                a=TAU*i/count
                top,wt=point(a,t,lift)
                inner,_=point(a,t,lift-thick)
                row.append((top,inner,wt))
            rows.append(row)
        shell(name,rows,material,'skirt',ready=True)
    if spec:
        ring('Skirt',[(j,0.) for j in lower_form.SKIRT_ROWS],'ribbon',.013)
        ring('Underhem',[(j,-.068+.018*ease((j-.989)/.062)) for j in lower_form.LINING],'accent')
        for i,t in enumerate(lower_form.BANDS):
            ring('HemBinding'+str(i),[(round(t+v,4),h) for v,h in lower_form.BINDINGS],'gold',.008)
        if c['outfit']=='haori':
            ring('Kasane',lower_form.KASANE,'dress')
            ring('LongBraid',lower_form.BRAID,'accent')
            return
        for i in range(13):
            lower_form.embroidered_arc(i,point,c['height_cm']*.01/c['heads'])
        return
    else:
        ring('Skirt',[(j/24,0) for j in range(25)],'ribbon',.013)
        ring('Underhem',[(j,-.060) for j in (.71,.78,.84,.90,.98,1.024,1.053)],'accent')
        for i,t in enumerate((.891,.968)):
            ring('HemBinding'+str(i),[(t,.008),(t+.012,.011),(t+.022,.008)],'gold')
        if c['outfit']=='haori':
            ring('Kasane',[(.729,.009),(.778,.014),(.837,.010)],'dress')
            ring('LongBraid',[(.815,.016),(.832,.019),(.846,.016)],'accent')
            return
    for i in range(13):
        pts=[]
        for j in range(13):
            a=TAU*(i+j/12)/13
            p,_=point(a,.788+.083*sin(j*pi/12),.017)
            pts.append(p)
        unit=c['height_cm']*.01/c['heads']
        def hem_weight(p):
            l=ease((p.x/unit+.432)/.864)
            return {'thigh.L':l,'thigh.R':1-l}
        obj=path('Orbit',pts,.005*unit,'gold',hem_weight,N=6,steps=2)
        obj['atelier_fitted']=True

def outfit(c):
    pants=c['outfit'] not in ('orbit','haori')
    collection('06   JACKET  |  Cut and sewn')
    coat=Jacket(c)
    coat.panels()
    if c['outfit'] in ('haori','gi'):
        from gathered import wrap
        wrap(coat)
    else:
        coat.details()
    collection('08   LOWER  |  '+('Trousers' if pants else 'Circular cut'))
    if pants:
        trousers(c)
    else:
        skirt(c)
    collection('08   LOWER  |  Boots')
    if 'boot_form' in c:
        import footwear
        for s,t in SIDES:
            footwear.build(c,s,t,pants)
    else:
        for s,t in SIDES:
            legs(s,t,pants,coat.courier,joined=True)
