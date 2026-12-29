"""Original, palette-aware environments for the V2.3.8 art direction.
Decorative geometry is intentionally quiet; semantic props remain separate.
"""
from illustration_v236 import environment as old_environment, ENVIRONMENTS
from svg_factory import wrap
import re

def blend(a,b,amount):
    return "#"+"".join(f"{round(int(a[i:i+2],16)*(1-amount)+int(b[i:i+2],16)*amount):02x}" for i in (1,3,5))

def environment(name,aspect,palette=None):
    if name not in ENVIRONMENTS or aspect not in ("9:16","16:9"):raise ValueError("Unknown environment/aspect")
    p=palette or ["#223a4d","#668b95","#c1d7ce","#d6ac6c","#344e56"]
    if not isinstance(p,list) or len(p)!=5 or any(not isinstance(c,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in p):raise ValueError("Five hex colors required")
    w,h=(90,160) if aspect=="9:16" else (160,90)
    base,mid,light,accent,floor=p
    muted=blend(mid,base,.55); muted_light=blend(light,muted,.78)
    detail=blend(accent,muted,.82); ground=blend(floor,base,.3)
    if name=="outdoor_path":
        return old_environment(name,aspect,[base,muted,muted_light,detail,ground])
    bg=f'<rect width="{w}" height="{h}" fill="{base}"/>'
    if name=="residential_street":
        for x,y,ww in ((-.06,.34,.31),(.30,.25,.35),(.72,.39,.32)):
            bg+=f'<path d="M{w*x} {h*.75}V{h*y}L{w*(x+ww/2)} {h*(y-.08)}L{w*(x+ww)} {h*y}V{h*.75}Z" fill="{muted}"/>'
            for off in (.07,.18):
                bg+=f'<rect x="{w*(x+off)}" y="{h*(y+.1)}" width="{w*.055}" height="{h*.09}" rx="1" fill="{muted_light}"/>'
            bg+=f'<path d="M{w*(x+.11)} {h*.75}V{h*.59}H{w*(x+.19)}V{h*.75}Z" fill="{detail}"/>'
        bg+=f'<path d="M0 {h*.75}H{w}V{h}H0Z" fill="{ground}"/><path d="M0 {h*.79}H{w}" stroke="{muted}" stroke-width="1"/>'
    elif name=="interior_hall":
        bg+=f'<path d="M0 0L{w*.24} {h*.16}H{w*.76}L{w} 0V{h}H0Z" fill="{muted}"/><path d="M0 {h}L{w*.24} {h*.72}H{w*.76}L{w} {h}Z" fill="{ground}"/><path d="M{w*.38} {h*.32}H{w*.62}V{h*.72}H{w*.38}Z" fill="{base}" stroke="{muted_light}" stroke-width=".7"/><circle cx="{w*.58}" cy="{h*.52}" r=".8" fill="{detail}"/>'
    return wrap(bg,w,h)

# Common reusable objects are modular. Each part has meaning, not just a shape
# count. Authors can declare custom geometry for subjects not represented here.
from illustration_v234 import item
from illustration_v236 import PROFILES as OLD_PROFILES
ART={
 "valve":{
   "housing":'<path d="M4 41H26Q50 19 74 41H96V66H74Q50 88 26 66H4Z" fill="#7498a6" stroke="#24485b" stroke-width="3"/><path d="M8 46H21V60H8M79 46H92V60H79" fill="#abc8ca"/>',
   "gate":'<path d="M43 34H57V69L50 76L43 69Z" fill="#e1b66b" stroke="#624f3b" stroke-width="2"/>',
   "stem":'<path d="M50 11V35" stroke="#35556a" stroke-width="5"/><ellipse cx="50" cy="12" rx="23" ry="7" fill="#bf6c53" stroke="#773f3d" stroke-width="2"/>'
 },
 "parcel":{
   "body":'<path d="M10 34L50 13L91 34V78L50 96L10 77Z" fill="#c59c6c" stroke="#795943" stroke-width="2"/><path d="M10 34L50 54V96L10 77Z" fill="#ad8158"/><path d="M50 54L91 34V78L50 96Z" fill="#d6af79"/>',
   "tape":'<path d="M29 24L71 44V59L82 53V39L40 19Z" fill="#e9d2a8"/>',
   "label":'<path d="M58 65L82 54V73L58 83Z" fill="#f2ece0"/><path d="M62 66L78 58M62 72L76 65" stroke="#56717e" stroke-width="2"/>'
 },
 "panel_meter":{
   "case":'<path d="M15 15Q15 8 22 8H78Q85 8 85 15V88H15Z" fill="#466879" stroke="#1b3547" stroke-width="3"/><rect x="22" y="18" width="56" height="40" rx="5" fill="#d9e5db"/>',
   "dial":'<path d="M28 50A22 22 0 0 1 72 50" stroke="#517d89" fill="none" stroke-width="4"/><path d="M32 43L36 45M50 28V34M68 43L64 45" stroke="#35556a" stroke-width="2"/>',
   "needle":'<path d="M50 50L62 31" stroke="#bd6254" stroke-width="3"/><circle cx="50" cy="50" r="4" fill="#35556a"/>',
   "controls":'<circle cx="35" cy="73" r="6" fill="#e0bd73"/><circle cx="65" cy="73" r="6" fill="#abc8ca"/>'
 }
}
PROFILES={**OLD_PROFILES,**{k:set(v) for k,v in ART.items()}}
def artwork(name):return item(ART[name])
