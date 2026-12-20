"""Proportions and local joint frames for the cupped, connected hand."""
from weave import ease,bump,blend

# The palm plane faces +Y. Positions are measured from the wrist, in head units.
# p0 is the centre of the metacarpal head, proximal to the web.
LENGTHS=(.317,.352,.333,.264)
BASES=(.277,.288,.278,.253)
FAN=(-.057,-.011,.022,.061)
WIDTH=(.0342,.035,.0327,.0287,.042)


def anchors(index,spec):
    if index==4:
        # Set the thumb in front of the thenar pad. Ease it in from the
        # radial side, then oppose the terminal phalanx toward the fingers.
        k=spec['opposition']
        return [(-.071,.018,.108),(-.191,.048*k,.18),
                (-.237+.019*(k-1),.093*k,.278),
                (-.24+.048*(k-1),.13*k,.36+.060*(spec['length']-1))]
    x=(-.106,-.035,.036,.105)[index]
    depth=(-.002,-.011,-.004,.015)[index]*spec['cup']
    length=LENGTHS[index]*spec['length']
    return [(x+FAN[index]*spec['fan']*f*(1.20-.20*f),
             depth+(.045,.053,.065,.072)[index]*(.18*f+.82*f*f),
             BASES[index]+length*f) for f in (0,.48,.77,1)]


def metacarpus(u,v,d,w,h,spec):
    """Ulnar and radial pads rise from the wrist at different stations."""
    fade=ease((d-.047)/.21)
    x=u*w*(1-(.193-.136*fade)*v*v)
    x+=.008*max(-u,0)**3*bump((d-.149)/.066)
    dish=(.025*u*u+.010*u-.011)*spec['cup']*fade
    inside=max(0,v)
    outside=max(0,-v)
    base=v*h*(1-(.39-.138*fade)*u*u)
    thenar=.019*bump((u+.61+.22*(d-.147)/.082)/.41)*bump((d-.144)/.084)
    heel=.017*bump((u-.69)/.32)*bump((d-.157)/.089)
    well=.015*bump((u-.012)/.44)*bump((d-.164)/.081)
    crest=.010*bump((d-.245+.018*u)/.043)
    y=base+dish+.011*max(-u,0)**3*bump((d-.151)/.071)
    y+=inside*((thenar+heel-well)*spec['cup']+crest)
    for z in (-.75,-.25,.25,.75):
        y-=outside*(.008*bump((u-z)/.163)*bump((d-.26+.019*z)/.041)
                    +.004*bump((u-z*(.51+.5*fade))/.14)*bump((d-.188)/.081))
    dz=-(.026*abs(u+.19)+.01*u*u)*fade
    # The web extends further on the palm side than on the back.
    dz+=.010*v*fade+.007*inside*bump((d-.27)/.04)
    return x,y,dz


def palm_depth(u,v,d,form):
    # Proximal pads cradle a shallow arch. Leave the thumb opening, web
    # boundary and all wrist vertices alone so existing weights still fit.
    fade=ease(v)*ease((d-.063)/.049)*ease((.291-d)/.067)
    vault=.0057*bump((u+.55+.19*(d-.145)/.08)/.35)*bump((d-.14)/.079)
    vault+=.0053*bump((u-.62)/.31)*bump((d-.164)/.08)
    vault-=.0062*bump((u-.07)/.42)*bump((d-.158)/.062)
    fan=sum(.0048*bump((u-x)/.208)*bump((d-.244+.016*x)/.042)
            for x in (-.75,-.25,.25,.75))
    return fade*(vault*form['arch']+fan*form['pads'])


def section(f,u,v,i,spec):
    """Cross-sections transition from oval to a flat nail and a soft pulp."""
    thumb=i==4
    joint=bump((f-(.41 if thumb else .48))/.095)+.72*bump((f-(.75 if thumb else .77))/.061)
    cover=bump((f-.927)/.126)
    across,dorsal=(.9063*v-.4226*u,-.9063*u-.4226*v) if thumb else (u,-v)
    side=across*(1+.027*joint-.032*cover)
    dorsal_shape=dorsal*(1.01+.062*joint)
    dorsal_shape-=.14*max(0,dorsal)**3*cover
    dorsal_shape+=.035*max(0,dorsal)*bump((f-.578)/.129)
    dorsal_shape-=max(0,-dorsal)*(.118*cover+.085*bump((f-.62)/.095)+.10*bump((f-.303)/.128))
    if thumb:
        px,py=-.4226*side-.9063*dorsal_shape,.9063*side-.4226*dorsal_shape
    else:
        px,py=side,-dorsal_shape
    # Taper and offset the proximal end of each nail independently of
    # the articular creases. Positive across points toward the little finger.
    phase=ease((f-.782)/.064)
    local=f+phase*((1/spec['nail_bed']-1)*(f-.989)
                   +(.003,-.005,.001,.013,-.003)[i]+(.007,.002,-.005,-.008,.009)[i]*across)
    across=across*(1+phase*(.033,-.014,.025,.079,-.041)[i])
    return px,py,across,dorsal,local


def weights(bones,thumb,f,dorsal):
    # Spread the transition over a wider arc on the tension side. Keep
    # the distal bed nearly rigid and let the compressed pad fold earlier.
    if thumb and f<.482:
        return blend(bones[0],bones[1],.73)
    if not thumb and f<.268:
        return blend(bones[0],bones[1],ease((f+.021)/.285))
    if f<(.575 if thumb else .624):
        middle=.439 if thumb else .48
        radius=(.211 if thumb else .185)+.045*dorsal
        return blend(bones[1],bones[2],ease(.5+.5*(f-middle)/radius))
    radius=.144+.031*dorsal
    return blend(bones[2],bones[3],ease(.5+.5*(f-(.755 if thumb else .767))/radius))


def grip_axis(i,j,sign):
    # Mirror axial vectors, including the lateral convergence and opposition.
    if i==4:
        return ((.54,.10*sign,-.92*sign),(.64,-.60*sign,-.24*sign),
                (.77,-.61*sign,-.11*sign))[j-1]
    return (.959,sign*(-.104,-.031,.042,.12)[i],sign*.276)


def grip_angles(i):
    return ((26,38,18),(29,43,20),(32,45,23),(36,49,25),(24,18,12))[i]
