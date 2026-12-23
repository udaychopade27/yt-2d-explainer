"""Original, offline flat vector primitives. No stock art or network dependencies."""
from xml.sax.saxutils import escape

PALETTE={"navy":"#102334","slate":"#263f52","cyan":"#44c8d6","amber":"#f4b74c","red":"#ee634f","cream":"#f5dfbc","teal":"#237c84"}

def wrap(body,w=100,h=100):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'

def environment(name,aspect,shot="wide",theme="classic"):
    # Recompose in native coordinate space rather than crop a landscape bitmap.
    if aspect not in ("9:16","16:9"): raise ValueError("Unknown aspect")
    if shot not in ("wide","detail"): raise ValueError("Unknown framing")
    w,h=(90,160) if aspect=="9:16" else (160,90)
    mid=w/2; floor=h*.77
    if name=="room":
        doorw=w*(.45 if shot=="wide" else .68); x=mid-doorw/2; top=h*.17
        body=f'<rect width="{w}" height="{h}" fill="#263f52"/><path d="M0 {floor} L{w} {floor} L{w} {h} H0Z" fill="#172c3e"/><path d="M0 {h*.1} L{w} {h*.05} V{h*.12} L0 {h*.18}Z" fill="#35556a"/><rect x="{x}" y="{top}" width="{doorw}" height="{floor-top}" rx="2" fill="#102334" stroke="#8ca2ae" stroke-width="2"/><rect x="{x+3}" y="{top+4}" width="{doorw-6}" height="{floor-top-7}" rx="1" fill="#426077"/><path d="M{x+7} {top+12} H{x+doorw-7} V{floor-13} H{x+7}Z" fill="none" stroke="#6c91a5" stroke-width="2"/><circle cx="{x+doorw-9}" cy="{h*.57}" r="2.4" fill="#f4b74c"/><path d="M0 {floor} H{w}" stroke="#708899" stroke-width="1.4"/>'
    elif name=="coast":
        body=f'<rect width="{w}" height="{h}" fill="#9cd8e3"/><circle cx="{w*.78}" cy="{h*.17}" r="{h*.055}" fill="#f4b74c"/><path d="M0 {h*.55} Q{w*.2} {h*.28} {w*.5} {h*.51} T{w} {h*.52} V{h} H0Z" fill="#365b69"/><path d="M0 {h*.63} Q{w*.4} {h*.58} {w} {h*.64} V{h} H0Z" fill="#237c84"/><path d="M0 {h*.83} Q{w*.5} {h*.67} {w} {h*.91} V{h} H0Z" fill="#e2bd84"/><path d="M0 {h*.7} Q{w*.32} {h*.67} {w*.7} {h*.72}" stroke="#b6e9e7" stroke-width="2" fill="none"/>'
    elif name=="workshop":
        body=f'<rect width="{w}" height="{h}" fill="#d4e4e6"/><path d="M0 {h*.75} H{w} V{h} H0Z" fill="#8ca2ae"/><path d="M{w*.12} {h*.16} H{w*.44} V{h*.45} H{w*.12}Z" fill="#78b7c5" stroke="#35556a" stroke-width="2"/><path d="M{w*.1} {h*.65} H{w*.9} V{h*.71} H{w*.1}Z" fill="#a86b49"/><rect x="{w*.16}" y="{h*.71}" width="4" height="{h*.19}" fill="#35556a"/><rect x="{w*.8}" y="{h*.71}" width="4" height="{h*.19}" fill="#35556a"/>'
    else: raise ValueError("Unknown environment")
    if theme not in ("classic","editorial"): raise ValueError("Unknown environment theme")
    if theme=="editorial":
        body=body.replace("#d4e4e6","#29465a").replace("#8ca2ae","#203747").replace("#78b7c5","#466f82")
        body='<defs><linearGradient id="light" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b8e8e8" stop-opacity=".18"/><stop offset="1" stop-color="#0a1e30" stop-opacity=".20"/></linearGradient></defs>'+body+f'<path d="M0 0 H{w} V{h} H0Z" fill="url(#light)"/>'
    return wrap(body,w,h)

def character(expression="neutral", outfit="cyan",pose="stand",theme="classic"):
    if expression not in ("neutral","concerned","surprised") or outfit not in ("cyan","amber","teal") or pose not in ("stand","reach","walk"): raise ValueError("Unknown character option")
    mouth={"neutral":"M45 29 Q50 31 55 29","concerned":"M45 32 Q50 27 55 32","surprised":"M47 29 Q50 25 53 29 Q50 36 47 29Z"}[expression]
    arm="M36 47 Q25 51 21 66" if pose!="reach" else "M36 47 Q24 44 15 36"
    if theme not in ("classic","editorial"): raise ValueError("Unknown character theme")
    # Original rig anchors defined in viewBox coordinates; only generated groups are animated.
    art=wrap(f'<g stroke="#102334" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><g data-part="leg-left"><path d="M44 65 L40 93 L31 95" fill="none" stroke="#203b50" stroke-width="9"/></g><g data-part="leg-right"><path d="M56 65 L60 93 L70 95" fill="none" stroke="#203b50" stroke-width="9"/></g><path d="M39 39 Q50 34 61 39 L64 67 Q50 73 36 67Z" fill="{PALETTE[outfit]}"/><g data-part="arm-left"><path d="{arm}" stroke="#f5dfbc" stroke-width="8" fill="none"/></g><g data-part="arm-right"><path d="M64 47 Q75 52 79 66" stroke="#f5dfbc" stroke-width="8" fill="none"/></g><g data-part="head"><ellipse cx="50" cy="22" rx="17" ry="18" fill="#f5dfbc"/><path d="M34 19 Q27 1 47 2 Q68 0 67 20 Q54 8 34 19Z" fill="#203b50"/><circle cx="44" cy="22" r="1.6" fill="#102334" stroke="none"/><circle cx="56" cy="22" r="1.6" fill="#102334" stroke="none"/><path d="{mouth}" fill="none" stroke-width="1.8"/></g></g>')
    if theme=="editorial": art=art.replace('stroke-width="4"','stroke-width="2.5"',1).replace('fill="#f5dfbc"','fill="#eac49e"').replace('stroke="#f5dfbc"','stroke="#eac49e"')
    return art

def prop(name,teeth=None):
    if name=="bicycle":
        if teeth is not None: raise ValueError("Bicycle does not accept tooth count")
        return wrap("""
        <g stroke="#1a3346" stroke-width="4" fill="#c5dce1">
          <g data-visual-part="rear_wheel"><circle cx="43" cy="79" r="32"/><path d="M43 49V109M13 79H73M22 58L64 100M22 100L64 58" stroke="#729ba6" stroke-width="2"/></g>
          <g data-visual-part="front_wheel"><circle cx="155" cy="79" r="32"/><path d="M155 49V109M125 79H185M134 58L176 100M134 100L176 58" stroke="#729ba6" stroke-width="2"/></g>
        </g>
        <path data-visual-part="frame" d="M43 79L69 29L93 79L43 79L129 33L155 79M69 29L129 33L93 79" fill="none" stroke="#2daebd" stroke-width="5" stroke-linejoin="round"/>
        <path data-visual-part="handlebar" d="M129 33L119 10H141L149 14" fill="none" stroke="#1a3346" stroke-width="5" stroke-linecap="round"/>
        <path data-visual-part="seat" d="M53 23H82" stroke="#1a3346" stroke-width="7" stroke-linecap="round"/>
        <path data-visual-part="chain" d="M43 72L93 67A12 12 0 0 1 93 91L43 86A7 7 0 0 1 43 72Z" fill="none" stroke="#b88a4a" stroke-width="2"/>
        <g data-visual-part="crank"><circle cx="93" cy="79" r="12" fill="#e5ae54" stroke="#1a3346" stroke-width="2"/><path d="M93 79L105 91H114" fill="none" stroke="#1a3346" stroke-width="3"/></g>
        """,198,120)
    if name=="sprocket":
        import math
        if teeth is None: teeth=24
        if type(teeth) is not int or not 8<=teeth<=80: raise ValueError("Sprocket teeth must be 8..80")
        points=[]
        for i in range(teeth):
            for fraction,r in ((0,37),(.20,44),(.65,44),(.85,37)):
                a=2*math.pi*(i+fraction)/teeth
                points.append(f"{50+r*math.cos(a):.4f},{50+r*math.sin(a):.4f}")
        return wrap(f'<polygon points="{" ".join(points)}" fill="#e4b45f" stroke="#142b3a" stroke-width=".8"/><ellipse cx="50" cy="50" rx="29" ry="29" fill="#3a596b"/><path d="M50 22V78M22 50H78" stroke="#93b5ba" stroke-width="3"/><ellipse cx="50" cy="50" rx="8" ry="8" fill="#142b3a"/>')
    if teeth is not None: raise ValueError("Teeth option only applies to sprockets")

    bodies={
    "brass_weight":'<path d="M37 23 V15 Q50 3 63 15 V23" stroke="#aa742a" stroke-width="5" fill="none"/><path d="M25 24 H75 L91 91 H9Z" fill="#e9b456" stroke="#8e6028" stroke-width="3"/><path d="M30 29 H48 L38 85 H17Z" fill="#ffe1a0"/>',
    "lit_sphere":'<ellipse cx="50" cy="50" rx="46" ry="46" fill="#26394f" stroke="#8ba3b6" stroke-width="1"/><path d="M50 4 A46 46 0 0 0 50 96Z" fill="#ece3ca"/><ellipse cx="26" cy="42" rx="8" ry="7" fill="#c8c1af"/>',
    "beam":'<path d="M2 44 H98 V56 H2Z" fill="#c99559" stroke="#102334" stroke-width="2"/><path d="M7 48 H93 M10 53 H90" stroke="#f5dfbc" stroke-width="1"/>',
    "fulcrum":'<path d="M8 93 L50 8 L92 93Z" fill="#e6ad4c" stroke="#102334" stroke-width="3"/><path d="M50 8 L50 93 H92Z" fill="#b9823a"/>',
    "load":'<path d="M12 30 L30 12 H73 L91 35 V92 H9Z" fill="#63798b" stroke="#102334" stroke-width="3"/><path d="M30 12 L45 38 L30 92 H9 L12 30Z" fill="#435a70"/>',
    "gear":'<path d="M40 5 H60 V17 L73 23 L84 15 L96 32 L85 41 V59 L96 68 L84 85 L73 77 L60 83 V95 H40 V83 L27 77 L16 85 L4 68 L15 59 V41 L4 32 L16 15 L27 23 L40 17Z" fill="#e4b45f" stroke="#102334" stroke-width="3"/><path d="M50 27 A23 23 0 1 0 50 73 A23 23 0 1 0 50 27Z" fill="#34576b"/><circle cx="50" cy="50" r="8" fill="#102334"/>',
    "door":'<rect x="17" y="5" width="66" height="90" rx="3" fill="#102334"/><path d="M23 11 H77 V90 H23Z" fill="#426077" stroke="#8ca2ae" stroke-width="2"/><path d="M30 20 H70 V80 H30Z" fill="none" stroke="#6c91a5" stroke-width="2"/><circle cx="68" cy="52" r="5" fill="#f4b74c"/>',
    "window":'<path d="M9 9 H91 V91 H9Z" fill="#9cd8e3" stroke="#263f52" stroke-width="5"/><path d="M14 14 L86 86 M50 12 V88 M12 50 H88" stroke="#f5dfbc" stroke-width="4" fill="none"/>',
    "lever":'<path d="M8 65 H92 V79 H8Z" fill="#f4b74c" stroke="#102334" stroke-width="3"/><polygon points="36,96 50,72 64,96" fill="#237c84"/><circle cx="50" cy="71" r="5" fill="#102334"/>',
    "wheel":'<circle cx="50" cy="50" r="39" fill="#d4e4e6" stroke="#263f52" stroke-width="6"/><path d="M50 13 V87 M13 50 H87 M24 24 L76 76 M76 24 L24 76" stroke="#237c84" stroke-width="5"/><ellipse cx="50" cy="50" rx="9" ry="9" fill="#f4b74c"/>',
    "boat":'<path d="M7 60 H93 L78 83 H22Z" fill="#ee634f" stroke="#102334" stroke-width="3"/><path d="M49 13 V57 H18Z" fill="#f5dfbc" stroke="#102334" stroke-width="2"/><path d="M53 19 L83 57 H53Z" fill="#44c8d6"/>',
    "tree":'<path d="M46 55 H54 V95 H46Z" fill="#a86b49"/><path d="M50 5 L86 62 H14Z M50 26 L94 77 H6Z" fill="#237c84" stroke="#102334" stroke-width="2"/>'}
    if name not in bodies: raise ValueError("Unknown prop")
    return wrap(bodies[name])

def effect(name):
    bodies={
    "smoke":'<g opacity=".75" fill="#8ca2ae"><path d="M8 75 Q0 48 28 43 Q17 13 48 18 Q66 0 83 25 Q108 30 90 55 Q110 82 74 85 Q42 100 8 75Z"/><ellipse cx="52" cy="49" rx="34" ry="22" fill="#d4e4e6" opacity=".4"/></g>',
    "flame":'<path d="M50 3 Q75 27 70 40 Q91 51 84 74 Q77 99 50 98 Q16 98 12 68 Q9 48 37 32 Q32 56 49 48 Q61 32 50 3Z" fill="#ee634f"/><path d="M53 39 Q71 58 63 73 Q79 95 50 96 Q23 97 30 75 Q35 61 53 39Z" fill="#f4b74c"/>',
    "shoreline":'<path d="M0 50 Q25 35 50 50 T100 50" fill="none" stroke="#9cd8e3" stroke-width="3"/><path d="M0 68 Q25 53 50 68 T100 68" fill="none" stroke="#44c8d6" stroke-width="2"/>',
    "water":'<path d="M0 45 Q25 10 50 45 T100 45 V100 H0Z" fill="#237c84"/><path d="M0 50 Q25 15 50 50 T100 50" fill="none" stroke="#9cd8e3" stroke-width="5"/><path d="M0 80 Q25 52 50 80 T100 80" fill="none" stroke="#44c8d6" stroke-width="3"/>',
    "wind":'<path d="M5 32 H72 Q95 32 88 18 Q83 7 74 14 M4 53 H88 M12 73 H63 Q79 73 75 88" fill="none" stroke="#44c8d6" stroke-linecap="round" stroke-width="6"/><path d="M80 43 L96 53 L80 63Z" fill="#44c8d6"/>'}
    if name not in bodies: raise ValueError("Unknown effect")
    return wrap(bodies[name])
