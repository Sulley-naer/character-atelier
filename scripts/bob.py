"""Layered bob guides. Positions and widths are in chin-to-crown units."""
from math import sin, cos


def guides(card):
    """Build a connected nape, overlapping outer panels and swept temples."""
    spec=card['bob_layers']
    base=card['construction']
    part=base['part']
    sweep=spec['sweep']
    grade=spec['graduation']
    split=spec['separation']
    temple=spec['temple']
    flow=base['flow']
    volume=1+.38*(base['volume']-1)
    curl=card['portrait']['bob_turn']
    collar=.106 if card['outfit']=='courier' else 0.

    def radial(angle,r,z,w):
        return (volume*r*sin(angle),.041+volume*r*1.125*cos(angle),z,w)

    # Stagger the main locks around the back of the skull. Root and tip
    # stations are separate so the arc can carry across the centre line.
    for s,t in ((1,'.L'),(-1,'.R')):
        for i,(a,w,cut,lean) in enumerate((
                (.103,.112,.042,-.074),(.339,.098,-.028,-.143),
                (.616,.141,.014,-.113),(.855,.095,.088,.125),
                (1.092,.126,-.014,.117),(1.353,.118,-.039,-.104),
                (1.564,.106,-.062,-.174))):
            offset=.013*sin(1.85*i+.76*s)
            tip=collar+max(-.093,-.022+grade*(cut+.015*s*sweep)+offset)
            bend=(lean*s+.129*sweep)*flow
            root=s*a+.20*sweep
            p=s*a+.042*sweep
            end=p+bend
            points=[(.44*part+.084*sin(root),.059+.081*cos(root),1.011,.24),
                    radial(root,.244,.967,.68),
                    radial(root*.65+p*.35,.362,.845+offset,.92),
                    radial(p+.106*sweep,.427,.661+offset,1.04),
                    radial(p+.036*sweep,.449,.452+offset,.99),
                    radial(p-.033*sweep,.452,.306+.29*tip+offset,.96),
                    radial(p+.08*bend,.442-.011*curl,.176+.56*tip,.92),
                    radial(p+.40*bend,.414-.032*curl,.079+.82*tip,.76),
                    radial(end,.386-.053*curl,tip,.081)]
            yield 'BackLock'+t,points,w,.462,s*.22+.14*sweep,'hair','core'
            if i not in (0,2,4,6):
                continue
            # Secondary panels begin *inside* the crown and follow a longer
            # tangent before separating. Vary both height and lean.
            chisel=.5+.5*cos(i*1.71+s*.94)
            z=min(.339,tip+(.083+.095*chisel)*grade)
            cross=s*(.157+.145*chisel)*flow-.091*sweep
            q=p+(.067+.078*chisel)*s
            lift=.036*split
            path=[(.33*part+.102*sin(root),.043+.11*cos(root),1.018,.17),
                  radial(root,.284,.95,.55),
                  radial(q+.18*sweep,.385,.839+offset,.92),
                  radial(q+.117*sweep,.433+lift,.675,1.04),
                  radial(q+.034*sweep,.463+lift,.527+offset,.95),
                  radial(q-.22*cross,.463+lift,.371+.29*z,.85),
                  radial(q-.68*cross,.444+lift,.171+.59*z,.70),
                  radial(q-cross,.387+lift-.02*curl,z,.02)]
            yield 'Veil'+t,path,.084+.016*chisel,.4,-.27*s+.29*sweep,'hair','mantle'
            if i not in (2,6):
                continue
            strand=[radial(root,.242,.934,.22),*path[2:4]]
            strand.extend([radial(q+.071*s,.464+lift,.525+.13*z,.96),
                           radial(q+.024*s,.467+lift,.328+.31*z,.83),
                           radial(q-.45*cross,.451+lift,.131+.59*z,.61),
                           radial(q-1.18*cross,.398+lift,z-.039,.02)])
            yield 'Feather'+t,strand,.026,.39,s*.29,'hair','accent'

        # Bridge from the fringe over the side plane and behind the ear.
        # Keep a real window for the earring. Do not paint a dark patch.
        widening=.065*(temple-1)+.14*(volume-1)
        def side(coords):
            return [(s*(x+widening*max(0,min(1.,(.98-z)*3))),y,z,r)
                    for x,y,z,r in coords]
        yield 'TempleBase'+t,side([(.121,-.08,1.015,.16),(.286,-.12,.911,.79),
              (.378,-.13,.781,.97),(.413,-.099,.627,1.),
              (.422,-.024,.502,.84),(.425,.082,.388,.68),
              (.403,.169,.27,.02)]),.114*temple,.45,s*.24,'hair','bridge'
        yield 'TempleFlare'+t,side([(.111,-.031,1.021,.18),(.255,-.132,.935,.6),
              (.371,-.151,.806,.86),(.433,-.115,.681,1.),
              (.458,-.059,.547,.91),(.465,.029,.425,.75),
              (.462,.118,.299,.50),(.436,.214,.241+.045*s*sweep,.02)]),.078*temple,.46,s*.47,'hair','bridge'
        finish=-.092+collar+.053*s*sweep
        yield 'Temple'+t,side([(.182,-.127,.946,.26),(.313,-.186,.843,.85),
              (.372,-.204,.683,.99),(.381,-.205,.47,.95),
              (.369,-.243,.284,.86),(.346,-.293,.143+.16*finish,.71),
              (.318,-.306,.071+.53*finish,.49),(.304+.028*s*sweep,-.279,finish,.02)]),.064*temple,.49,-s*.49,'hair','frame'
        yield 'SideWisp'+t,side([(.29,-.146,.829,.24),(.372,-.176,.693,.74),
              (.416,-.181,.562,1.),(.435,-.182,.389,.97),
              (.433,-.217,.245,.77),(.409,-.259,.143,.47),
              (.387,-.301,.091+.037*s,.02)]),.029,.47,s*.49,'hair','accent'


def build(card,lock):
    for name,pts,width,depth,roll,material,role in guides(card):
        ob=lock(name,pts,width,depth,roll,material,res=6,n=16)
        ob['atelier_bob']=role
