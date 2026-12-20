"""Anatomical brush profiles in the foundation's local parameter charts.

Widths and signed heights are fractions of one head. The body stays covered
by its smooth base suit. Fine features are real sculpted surface relief.
"""
import numpy as np


def bell(x):
    return np.exp(-x*x)


def ease(x):
    t=np.clip(x,0.,1.)
    return t*t*(3-2*t)


def torso(x,v,z,settings):
    x=np.abs(x)
    front=ease((-v-.03)/.63)
    back=ease((v-.03)/.63)
    # Neck tendons fan towards the mastoid. Lower the small triangular
    # hollow between the clavicle, trapezius and deltoid.
    clav=5.776+.285*x-.115*x*x+.013*np.sin(14*x)
    collar=bell((x-.246)/.227)*ease((x-.012)/.064)
    neck=.009*bell((x-.045-.305*(z-5.95))/.032)*bell((z-6.076)/.202)
    neck-=.007*bell(x/.048)*bell((z-5.821)/.032)
    neck+=collar*(.018*bell((z-clav)/.033)-.010*bell((z-clav-.064)/.053))
    neck-=.013*bell((x-.355)/.102)*bell((z-5.739-.1*x)/.059)
    # The pectoral plane blends laterally into the axillary fold.
    pec=.017*bell((x-.247)/.186)*bell((z-5.557-.16*x)/.149)
    pec-=.009*bell((z-5.334-.286*x)/.051)*bell((x-.265)/.205)
    pec-=.009*bell(x/.031)*bell((z-5.55)/.24)
    pec+=.009*bell((x-.43)/.072)*bell((z-5.47)/.20)
    # Broad abdominal planes. Use a short medial furrow and two soft
    # oblique transitions at the rib margin, without a stamped grid.
    arch=5.11-.61*x-.68*x*x
    abdomen=.010*bell((z-arch)/.08)*bell((x-.236)/.195)
    abdomen+=.012*bell((x-.099)/.11)*bell((z-4.77)/.46)
    abdomen-=.007*bell(x/.027)*bell((z-4.838)/.337)
    abdomen-=.009*bell((x-.198-.067*(z-4.4))/.039)*bell((z-4.602)/.364)
    abdomen+=.009*bell((x-.281)/.084)*bell((z-4.554+.341*x)/.238)
    crest=4.07-.47*(.37-x)+.025*np.sin(8*x)
    abdomen+=.014*bell((z-crest)/.068)*bell((x-.354)/.103)
    abdomen-=.009*bell((z-crest+.098)/.051)*bell((x-.298)/.154)
    # A scapula has a ridge, medial edge, lower point and a shallow fossa.
    # The spine remains a broad channel where it meets the pelvis.
    trap=.014*bell((x-.104-.61*(5.874-z))/.098)*bell((z-5.83)/.252)
    trap+=.012*bell((z-5.902+.232*x)/.055)*bell((x-.292)/.207)
    blade=.016*bell((x-.32)/.114)*bell((z-5.54)/.194)
    blade+=.015*bell((z-5.517-.471*x)/.044)*bell((x-.338)/.131)
    blade-=.012*bell((x-.221-.138*(z-5.37))/.042)*bell((z-5.521)/.199)
    blade-=.012*bell((z-5.104-.56*x)/.069)*bell((x-.335)/.133)
    spine=.009*bell((x-.103)/.074)*bell((z-4.89)/.717)
    spine-=.010*bell(x/.042)*bell((z-5.345)/.633)
    spine+=.013*bell((x-.299-.241*(z-5.063))/.135)*bell((z-5.03)/.293)
    spine-=.011*bell((x-.164)/.053)*bell((z-4.029)/.072)
    spine+=.014*bell((z-4.086-.226*x)/.082)*bell((x-.301)/.128)
    side=.009*bell((z-4.956-.176*v)/.245)-.006*bell((z-4.426-.183*v)/.195)
    soft=ease((z-3.64)/.20)*ease((6.29-z)/.121)
    return settings['torso']*soft*(front*(neck+pec+abdomen)+back*(trap+blade+spine)
                                   +(1-front-back)*side)


def leg(u,v,z,settings):
    # Lateral sweep of the quadriceps, medial teardrop and hamstring split.
    front=ease(-v/.70)
    back=ease(v/.65)
    quad=.016*bell((u-.50+.29*(z-2.4))/.43)*bell((z-2.685)/.40)
    quad+=.015*bell((u+.525-.332*(z-2.23))/.294)*bell((z-2.244+.059*u)/.152)
    quad-=.008*bell((u+.249-.085*(z-2.32))/.179)*bell((z-2.384)/.187)
    quad+=.010*bell((u+.051)/.38)*bell((z-2.749)/.316)
    quad-=.010*bell((u-.406+.489*(z-2.57))/.145)*bell((z-2.61)/.281)
    ham=.011*bell((u-.021)/.674)*bell((z-2.75)/.409)
    ham-=.011*bell((u+.044-.19*(z-2.25))/.198)*bell((z-2.36)/.221)
    ham+=.010*bell((np.abs(u)-.60)/.186)*bell((z-2.189)/.19)
    # The patella is wider towards its upper border. Slip a soft pad below
    # it and let the patellar tendon merge into the tibial crest.
    patella=(u/(.472+.066*np.tanh((z-1.98)/.106)))**2+((z-1.995+.016*u)/.122)**2
    knee=.009*bell(np.sqrt(.80*patella))-.0038*bell((patella-1.59)/.98)*ease((2.081-z)/.154)
    knee+=.006*bell((u+.06)/.235)*bell((z-1.832)/.105)
    knee+=.0075*bell((np.abs(u)-.805)/.274)*bell((z-1.993+.022*u)/.084)
    knee-=.004*bell((u-.605)/.221)*bell((z-1.858)/.058)
    ham-=.011*bell((z-1.963+.06*u)/.056)*bell(u/.724)
    # Inner and outer gastrocnemius peak at different levels.
    calf=.015*bell((u+.445)/.389)*bell((z-1.379-.107*u)/.219)
    calf+=.011*bell((u-.499)/.373)*bell((z-1.521-.056*u)/.191)
    calf-=.007*bell((u-.04+.285*(z-1.38))/.157)*bell((z-1.444)/.224)
    shin=.010*bell((u+.111-.183*(z-1.31))/.193)*bell((z-1.371)/.415)
    shin-=.006*bell((u+.398)/.201)*bell((z-1.287)/.384)
    outside=.012*bell((z-2.616)/.338)*ease(u)
    outside+=.009*bell((z-1.997+.033*u)/.072)*u*u-.006*bell((z-1.889)/.056)*u*u
    outside+=.009*bell((z-1.434+.138*u)/.237)*u*u
    edge=ease((z-.645)/.389)*ease((3.203-z)/.318)
    return settings['legs']*edge*(front*(quad+knee+shin)+back*(ham+calf)+outside*(1-.67*np.abs(v)))


def arm(u,v,d,settings):
    front=ease(-v/.65)
    back=ease(v/.65)
    cap=.015*bell((d-.301-.147*u)/.249)*ease((u+.654)/1.19)
    cap-=.009*bell((d-.507-.14*u)/.088)*bell((u-.332)/.724)
    flex=.013*bell((d-.73+.039*u)/.24)*bell((u+.13)/.736)
    flex-=.010*bell((d-1.139+.041*u)/.049)
    flex+=.006*bell((u+.036)/.21)*bell((d-1.058)/.115)
    ext=.013*bell((d-.729-.106*u)/.249)*bell((u-.212)/.693)
    ext+=.012*bell((d-1.197)/.082)*bell(u/.557)
    ext-=.006*bell((d-1.085+.051*u)/.058)
    spiral=.012*bell((u-.574+.877*(d-1.387))/.347)*bell((d-1.519)/.236)
    spiral-=.006*bell((u-.131+.784*(d-1.428))/.162)*bell((d-1.531)/.222)
    ulna=.008*bell((u+.57-.511*(d-1.541))/.256)*bell((d-1.683)/.332)
    bone=.008*bell((d-1.19+.025*u)/.071)*u*u
    wrist=.007*bell((d-2.191+.019*u)/.067)*u*u
    wrist+=.004*bell((np.abs(u)-.374)/.171)*bell((d-2.068)/.202)*front
    return settings['arms']*ease((d-.046)/.194)*ease((2.342-d)/.146)*(
        cap+front*(flex+spiral)+back*(ext+ulna)+bone+wrist)


def palm(u,v,d,settings):
    # A soft mid-palm hollow between asymmetric pads and two curved creases.
    palm=ease(v/.83)
    pads=.008*bell((u+.56)/.349)*bell((d-.137)/.071)
    pads+=.006*bell((u-.68)/.367)*bell((d-.175)/.077)
    pads-=.0062*bell((u-.025)/.411)*bell((d-.161)/.075)
    pads-=.0021*bell((d-.211+.036*u+.017*u*u)/.009)*bell((u-.135)/.674)
    pads-=.0018*bell((u+.296+.37*((d-.13)/.088)**2)/.074)*bell((d-.138)/.067)
    pads+=.0034*bell((d-.241+.018*u)/.032)
    back=np.zeros_like(u)
    for i in range(4):
        centre=(i-1.5)*.5
        line=centre*(.657+.304*ease((d-.064)/.195))
        back+=.00255*bell((u-line)/.099)*bell((d-.171)/.095)
        back+=.0041*bell((u-centre)/.149)*bell((d-.246)/.033)
    fade=ease((d-.064)/.058)*ease((.291-d)/.031)
    if 'hand_form' in settings:
        # Oblique thenar fold, interrupted distal crease and a short ulnar
        # return. Keep a soft transition between the wrist and the thumb.
        radial=u+.24+.42*((d-.143)/.094)**2
        transverse=d-.213+.024*u-.017*u*u
        pads+=.0049*bell((radial+.19)/.264)*bell((d-.161)/.094)
        pads-=.0025*bell(radial/.083)*bell((d-.149)/.079)
        pads-=.0025*bell((transverse-.017)/.008)*bell((u-.32)/.51)
        pads+=.0037*bell((transverse-.038)/.021)*bell((u-.33)/.53)
        pads+=.003*bell((d-.108+.015*u)/.014)*bell((u+.04)/.71)
        back*=1.12
    if 'palm_form' in settings:
        opt=settings['palm_form']
        # Stagger the soft tissue over the four metacarpal heads.
        for x,y,width in ((-.72,.249,.207),(-.228,.254,.221),(.248,.246,.199),(.72,.235,.18)):
            pads+=.00325*opt['pads']*bell((u-x)/width)*bell((d-y)/.027)
        pad_line=d-.236+.021*u+.012*(u-.32)**2
        wrist=d-.093-.013*(u+.1)**2
        crease=.0016*bell(pad_line/.0069)*bell((u-.34)/.49)
        crease+=.00125*bell(wrist/.007)*bell(u/.64)
        pads-=opt['lines']*crease
        pads-=.0022*opt['arch']*bell((u-.08)/.41)*bell((d-.173)/.054)
    return settings['hands']*fade*(pads*palm+back*ease(-v/.83))


def digit(u,v,f,settings,thumb=False):
    # A shallow arch with a recessed, rounded cuticle line and free edge.
    # The nail is part of the skin geometry, with no intersecting overlay.
    dorsal=ease((v-.24)/.46)
    ventral=ease((-v-.25)/.53)
    w=.68 if thumb else .656
    q=(f-(.906 if thumb else .912))/(.096 if thumb else .09)
    edge=(np.abs(u/(w*(1+.044*q)))**3+np.abs(q)**3)**(1/3)
    nail=(.00133+.00112*bell(u/.57))*ease((1.071-edge)/.29)
    nail-=.00096*bell((edge-1.046)/.139)
    nail+=.00044*bell((q-.76)/.153)*bell(u/.527)
    nail*=dorsal*ease((1.034-f)/.026)
    if 'hand_form' in settings:
        # Restrained height and a curved, shorter cuticle. Only the lateral
        # margins have a groove. Keep the free edge rounded and translucent
        # shading optional by building the contour in the surface itself.
        q=(f-(.905 if thumb else .916))/(.089 if thumb else .086)
        half=(.693 if thumb else .654)*(1+.086*q-.052*q*q)
        edge=(np.abs(u/np.maximum(.24,half))**2.75+np.abs(q)**3.45)**(1/3)
        nail=(.00047+.00076*bell(u/.54))*ease((1.056-edge)/.229)
        nail-=.00059*bell((edge-1.03)/.112)*ease((.999-q)/.49)
        nail+=.00037*bell((q-.818)/.167)*bell(u/.551)
        nail*=dorsal*ease((1.035-f)/.026)
    pad=.0032*bell((f-.938)/.087)*ventral
    joint=np.zeros_like(f)
    for spot,strength in ((.48,1.),(.767,.77)):
        if thumb and spot<.6:
            continue
        a=f-spot+.018*u*u
        joint+=strength*(.0015*bell(a/.045)-.00113*bell((a-.015)/.011)
                         -.00078*bell((a+.023)/.011))*dorsal*bell((u/.764)**2)
        joint-=strength*.00245*bell((a+.013)/.014)*ventral
    if 'hand_form' in settings:
        pad+=.00145*bell((f-.906)/.073)*ventral*bell((u+.12)/.803)
        joint*=.63
        joint-=.00089*bell((f-.47+.008*u-.015*u*u)/.012)*ventral*(not thumb)
    fade=ease((f-(.453 if thumb else .238))/.118)*ease((1.053-f)/.039)
    return settings['hands']*(joint+pad)*fade+settings['nails']*nail


BRUSHES={'trunk':torso,'arm':arm,'leg':leg,'palm':palm,'finger':digit,
         'thumb':lambda u,v,f,s: digit(u,v,f,s,True)}
