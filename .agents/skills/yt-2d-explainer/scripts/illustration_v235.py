"""Original local, component-tagged symbols for additional domains.
Conceptual teaching models only. No paid provider, no copied asset.
"""
import re
from svg_factory import wrap
from illustration_v234 import item, environment as old_environment, PROFILES as OLD_PROFILES

ART={
 "turbine":{
 "shaft":'<path d="M12 46H88V54H12Z" fill="#90aab5" stroke="#263c50" stroke-width="2"/>',
 "rotor":'<circle cx="50" cy="50" r="31" fill="#305c70" stroke="#a8d4dc" stroke-width="3"/>'+''.join(f'<path d="M50 50Q43 24 54 20L65 29Q54 35 50 50" transform="rotate({a} 50 50)" fill="#6dcad6"/>' for a in range(0,360,60))+'<circle cx="50" cy="50" r="8" fill="#e9b861"/>',
 "housing":'<path d="M9 11H91V89H9Z M17 19V81H83V19Z" fill="#507a89" fill-rule="evenodd"/>'},
 "transformer":{
 "core":'<path d="M15 14H85V86H15Z M29 28V72H71V28Z" fill="#476777" fill-rule="evenodd" stroke="#1f3546" stroke-width="2"/>',
 "primary":''.join(f'<rect x="20" y="{y}" width="24" height="7" rx="3" fill="#e5aa55" stroke="#7c5d34"/>' for y in range(27,68,9)),
 "secondary":''.join(f'<rect x="57" y="{y}" width="23" height="5" rx="2" fill="#6bc2d3" stroke="#356e80"/>' for y in range(24,73,7))},
 "pylon":{
 "tower":'<path d="M22 95L44 8H56L78 95M30 72H70M35 51H65M40 30H60M30 72L65 51L44 30L56 8M70 72L35 51L60 30L44 8" fill="none" stroke="#91aab9" stroke-width="4"/>',
 "crossarms":'<path d="M17 30H83M11 50H89" stroke="#91aab9" stroke-width="5"/>',
 "insulators":'<path d="M22 31v12M78 31v12M16 51v12M84 51v12" stroke="#e7b85c" stroke-width="5"/>'},
 "valve_cutaway":{
 "wall":'<path d="M15 8H85V92H15Z M25 8V92H75V8Z" fill="#aa666c" fill-rule="evenodd" stroke="#794050" stroke-width="2"/>',
 "leaflet_left":'<path d="M25 49Q40 43 49 57L25 60Z" fill="#e8b6a2" stroke="#894659" stroke-width="2"/>',
 "leaflet_right":'<path d="M75 49Q60 43 51 57L75 60Z" fill="#e8b6a2" stroke="#894659" stroke-width="2"/>',
 "lumen":'<path d="M28 12H72V43H28Z M28 64H72V88H28Z" fill="#c26b6c" opacity=".35"/>'},
 "switch":{
 "contacts":'<circle cx="22" cy="57" r="8" fill="#e5b65d"/><circle cx="78" cy="57" r="8" fill="#e5b65d"/>',
 "blade":'<path d="M22 57L74 21" stroke="#81c7d1" stroke-width="8" stroke-linecap="round"/>',
 "base":'<path d="M8 73H92V91H8Z" fill="#3d6375"/>'},
 "book":{
 "cover":'<path d="M7 12Q28 6 50 21Q72 6 93 12V84Q72 78 50 91Q28 78 7 84Z" fill="#b98b50" stroke="#6b5239" stroke-width="3"/>',
 "pages":'<path d="M12 15Q31 10 50 25Q69 10 88 15V78Q68 74 50 86Q32 74 12 78Z" fill="#eee1bf"/><path d="M50 25V86" stroke="#b59c77" stroke-width="2"/>',
 "lines":'<path d="M19 30L42 35M19 43L42 48M19 56L42 61M58 35L81 30M58 48L81 43M58 61L81 56" stroke="#8e8174" stroke-width="2"/>'},
 "globe":{
 "sphere":'<circle cx="50" cy="50" r="43" fill="#327aa5" stroke="#a9d8df" stroke-width="3"/>',
 "land":'<path d="M25 20L46 15L57 28L49 42L63 49L57 64L40 71L33 58L19 51L19 33Z M77 45L86 58L73 75L66 62Z" fill="#6bb28c"/>',
 "grid":'<ellipse cx="50" cy="50" rx="21" ry="43" fill="none" stroke="#aad7d9" opacity=".5"/><path d="M8 50H92M15 30H85M15 70H85" stroke="#aad7d9" opacity=".5"/>'}
}
PROFILES={**OLD_PROFILES,**{k:set(v) for k,v in ART.items()}}
ENVIRONMENTS=("studio","office","laboratory","city","nature","industrial","diagram","classroom")
def artwork(name):return item(ART[name])
def environment(name,aspect,palette=None):
    if name in ("city","nature"):return old_environment(name,aspect,palette)
    if aspect not in ("9:16","16:9"):raise ValueError("Unsupported aspect")
    w,h=(90,160) if aspect=="9:16" else (160,90)
    p=palette or ["#172e40","#477486","#c0d9d8","#d9aa64","#263d50"]
    if not isinstance(p,list) or len(p)!=5 or any(not isinstance(c,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in p):raise ValueError("Five hex colors required")
    a,b,c,d,e=p
    base=f'<rect width="{w}" height="{h}" fill="{a}"/><path d="M0 {h*.76}H{w}V{h}H0Z" fill="{e}"/>'
    if name=="studio":
        base+=f'<path d="M{w*.12} {h*.13}H{w*.88}V{h*.59}H{w*.12}Z" fill="{b}" stroke="{c}" stroke-width="1.5"/><path d="M{w*.12} {h*.59}H{w*.88}" stroke="{d}" stroke-width="3"/>'
    elif name=="office":
        base+=f'<rect x="{w*.08}" y="{h*.16}" width="{w*.36}" height="{h*.35}" fill="{c}" stroke="{b}" stroke-width="2"/><path d="M{w*.26} {h*.16}V{h*.51}" stroke="{b}" stroke-width="2"/><path d="M{w*.51} {h*.6}H{w*.94}V{h*.65}H{w*.51}Z" fill="{d}"/><path d="M{w*.55} {h*.65}V{h*.76}M{w*.90} {h*.65}V{h*.76}" stroke="{b}" stroke-width="3"/>'
    elif name=="laboratory":
        base+=f'<path d="M{w*.05} {h*.56}H{w*.95}V{h*.74}H{w*.05}Z" fill="{b}"/><path d="M{w*.05} {h*.56}H{w*.95}" stroke="{c}" stroke-width="4"/>'
        for i in range(3):
            x=w*(.15+.25*i);base+=f'<path d="M{x} {h*.25}v{h*.13}l-5 9v8h10v-8l-5 -9" fill="{c}" opacity=".55"/>'
    elif name=="industrial":
        for i in range(3):
            x=w*(.12+i*.32);base+=f'<path d="M{x} 0V{h*.76}M{x} {h*.2}l{w*.14} {-h*.2}" stroke="{b}" stroke-width="3"/>'
        base+=f'<path d="M0 {h*.16}H{w}M0 {h*.71}H{w}" stroke="{d}" stroke-width="4"/>'
    elif name=="classroom":
        base+=f'<rect x="{w*.08}" y="{h*.14}" width="{w*.84}" height="{h*.4}" rx="2" fill="{e}" stroke="{b}" stroke-width="3"/><path d="M{w*.1} {h*.56}H{w*.9}" stroke="{d}" stroke-width="3"/>'
    elif name=="diagram":
        base+=f'<path d="M0 {h*.76}H{w}" stroke="{a}" stroke-width="2"/>'
    else:raise ValueError("Unknown V2.3.5 environment")
    return wrap(base,w,h)
