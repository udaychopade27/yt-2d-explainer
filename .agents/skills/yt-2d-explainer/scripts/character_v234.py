"""Deterministic character identity and articulated editorial actor."""
import re
from svg_factory import wrap
from illustration_v234 import group
EXPRESSIONS={"neutral","happy","concerned","surprised","angry","sad"}
HAIR={"short","long","curly","bald"}

def validate_identity(d):
    if not isinstance(d,dict) or set(d)!={"id","skin","hair","shirt","trousers","hair_style","proportion"}:
        raise ValueError("Character identity requires stable design fields")
    if not isinstance(d["id"],str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",d["id"]): raise ValueError("Invalid character ID")
    if any(not isinstance(d[k],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",d[k]) for k in ("skin","hair","shirt","trousers")):
        raise ValueError("Character colors must be hex")
    if d["hair_style"] not in HAIR or d["proportion"] not in {"adult","child"}:
        raise ValueError("Unknown character design")

def actor(identity, expression="neutral", revised=False):
    validate_identity(identity)
    if expression not in EXPRESSIONS: raise ValueError("Unknown expression")
    skin,hair,shirt,pants=(identity[k] for k in ("skin","hair","shirt","trousers"))
    child=identity["proportion"]=="child"
    head_y=20 if child else 17
    head_r=13 if child else 11
    neck=head_y+head_r-2
    torso_top=neck+3
    hip=60 if child else 57
    knee=77 if child else 78
    def joint(name,point,body,part=None):
        x,y=point
        return f'<g data-visual-part="{part or name}" data-rig-joint="{name}" data-joint-x="{x}" data-joint-y="{y}">{body}</g>'
    # Two-link limbs and separate hands; stable silhouette and clothing.
    def arm(side):
        sign=-1 if side=="left" else 1; x=50+11*sign; el=50+17*sign; hand=50+19*sign; y=torso_top+6; ey=y+16; hy=ey+16
        fore=joint(side+"_elbow",(el,ey),f'<path d="M{el} {ey}L{hand} {hy}" stroke="{skin}" stroke-width="6" stroke-linecap="round"/><ellipse data-visual-part="{side}_hand" cx="{hand}" cy="{hy+1}" rx="3.5" ry="4.5" fill="{skin}"/>',side+"_forearm")
        return joint(side+"_shoulder",(x,y),f'<path d="M{x} {y}L{el} {ey}" stroke="{shirt}" stroke-width="9" stroke-linecap="round"/>'+fore,side+"_arm")
    def leg(side):
        sign=-1 if side=="left" else 1; x=50+6*sign
        return joint(side+"_hip",(x,hip),f'<path d="M{x} {hip}L{x} {knee}" stroke="{pants}" stroke-width="10" stroke-linecap="round"/>'+joint(side+"_knee",(x,knee),f'<path d="M{x} {knee}L{x} 94" stroke="{pants}" stroke-width="9" stroke-linecap="round"/><path d="M{x-3} 94H{x+6}" stroke="#192e3c" stroke-width="7" stroke-linecap="round"/>',side+"_shin"),side+"_leg")
    if identity["hair_style"]=="bald":hair_art=""
    elif identity["hair_style"]=="long":hair_art=f'<path d="M{50-head_r} {head_y}Q{50-head_r} {head_y-head_r-5} 50 {head_y-head_r-3}Q{50+head_r+3} {head_y-head_r-1} {50+head_r+3} {head_y+head_r+8}H{50-head_r-3}Z" fill="{hair}"/>'
    elif identity["hair_style"]=="curly":hair_art="".join(f'<circle cx="{x}" cy="{head_y-head_r+3+(x%3)}" r="5" fill="{hair}"/>' for x in range(40,62,5))
    else:hair_art=f'<path d="M{50-head_r} {head_y}Q{50-head_r-3} {head_y-head_r-5} 51 {head_y-head_r-3}Q{50+head_r+3} {head_y-head_r-3} {50+head_r} {head_y+1}L56 {head_y-5}L42 {head_y-3}Z" fill="{hair}"/>'
    if revised and identity["hair_style"]=="curly":
        hair_art=f'<path d="M{50-head_r} {head_y-3}Q{50-head_r-1} {head_y-head_r-5} 50 {head_y-head_r-4}Q{50+head_r+1} {head_y-head_r-5} {50+head_r} {head_y-3}Z" fill="{hair}"/>'+ "".join(f'<circle cx="{x}" cy="{head_y-head_r+(x%3)}" r="4" fill="{hair}"/>' for x in range(42,59,4))
    y=head_y
    mouths={"neutral":f'M46 {y+6}H54',"happy":f'M45 {y+5}Q50 {y+11} 55 {y+5}',"concerned":f'M45 {y+8}Q50 {y+3} 55 {y+8}',"surprised":f'M48 {y+5}Q50 {y+2} 52 {y+5}Q54 {y+10} 48 {y+10}Z',"angry":f'M45 {y+8}H55',"sad":f'M45 {y+9}Q50 {y+4} 55 {y+9}'}
    brow=f'M43 {y-6}L47 {y-4}M53 {y-4}L57 {y-6}' if expression=="angry" else f'M43 {y-5}Q45 {y-7} 47 {y-5}M53 {y-5}Q55 {y-7} 57 {y-5}'
    face=f'<ellipse cx="50" cy="{y}" rx="{head_r}" ry="{head_r+2}" fill="{skin}"/>{hair_art}<ellipse cx="45" cy="{y-1}" rx="3" ry="2" fill="#fff"/><ellipse cx="55" cy="{y-1}" rx="3" ry="2" fill="#fff"/><g data-actor-eyes="true"><circle cx="45" cy="{y-1}" r="1.6" fill="#1e303b"/><circle cx="55" cy="{y-1}" r="1.6" fill="#1e303b"/></g><path d="{brow}" stroke="{hair}" stroke-width="1.3" fill="none"/><path d="M50 {y}l-1 4h2" stroke="#855b4d" stroke-width=".8" fill="none"/><path d="{mouths[expression]}" stroke="#834a43" stroke-width="1.4" fill="none" stroke-linecap="round"/>'
    # The full identity remains the same as expression/pose changes.
    return wrap(leg("left")+leg("right")+arm("left")+arm("right")+group("torso",f'<path d="M39 {torso_top}Q50 {torso_top-3} 61 {torso_top}L63 {hip}Q50 {hip+4} 37 {hip}Z" fill="{shirt}"/><rect x="46" y="{neck}" width="8" height="6" rx="2" fill="{skin}"/>')+joint("head",(50,neck),face))
