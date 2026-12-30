"""Original deterministic modular SVG illustration helpers.

They are construction tools, not an object-recognition oracle. Authors select,
combine and extend parts for each topic, and reviewers assess actual frames.
"""
import argparse, math, re
from pathlib import Path
from svg_factory import wrap

def color(value):
    if not isinstance(value,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",value):
        raise ValueError("Require hex color")
    return value
def group(name, shapes):
    if not re.fullmatch(r"[A-Za-z0-9_-]+",name):raise ValueError("Invalid visual part")
    return f'<g data-visual-part="{name}">{shapes}</g>'
def gear(teeth=16, rim="#E9B75A", hub="#263C52"):
    if type(teeth) is not int or not 8<=teeth<=60:raise ValueError("Gear requires 8..60 teeth")
    rim,hub=color(rim),color(hub)
    points=[]
    for i in range(teeth):
        for frac,r in ((0,39),(.18,46),(.60,46),(.78,39)):
            theta=(i+frac)*math.tau/teeth
            points.append(f"{50+r*math.cos(theta):.3f},{50+r*math.sin(theta):.3f}")
    teeth_art=group("teeth",f'<polygon points="{" ".join(points)}" fill="{rim}" stroke="#122132" stroke-width="1.2"/>')
    bearing=group("bearing",f'<circle cx="50" cy="50" r="21" fill="{hub}"/><circle cx="50" cy="50" r="8" fill="#B8CDD4" stroke="#122132" stroke-width="2"/>')
    spokes=group("spokes",''.join(f'<path d="M50 29V15" stroke="{hub}" stroke-width="6" transform="rotate({i} 50 50)"/>' for i in range(0,360,90)))
    return wrap(group("subject",teeth_art+spokes+bearing))
def dial(face="#F4EEDF", ink="#25394C"):
    face,ink=color(face),color(ink)
    ticks=group("ticks",''.join(f'<path d="M50 10V{17 if i%5==0 else 13}" transform="rotate({i*6} 50 50)" stroke="{ink}" stroke-width="{2 if i%5==0 else 1}"/>' for i in range(60)))
    return wrap(group("subject",group("case",f'<circle cx="50" cy="50" r="47" fill="{ink}"/><circle cx="50" cy="50" r="43" fill="{face}"/>')+ticks+
        group("hour_hand",f'<path d="M50 54V28" stroke="{ink}" stroke-width="5" stroke-linecap="round"/>')+
        group("minute_hand",'<path d="M50 55V15" stroke="#B54F36" stroke-width="3" stroke-linecap="round"/>')+
        '<circle cx="50" cy="50" r="3" fill="#172A39"/>'))
def vessel():
    return wrap(group("subject",group("hull",'<path d="M5 53H95L79 85H25Z" fill="#29536D" stroke="#142C3D" stroke-width="2"/><path d="M20 68H84" stroke="#83C2CD" stroke-width="2"/>')+
         group("port_bay",'<rect x="17" y="31" width="31" height="21" rx="2" fill="#E9B75A"/><path d="M23 36H42M23 42H42" stroke="#945F2E" stroke-width="2"/>')+
         group("starboard_bay",'<rect x="52" y="31" width="31" height="21" rx="2" fill="#73B9C8"/><path d="M58 36H77M58 42H77" stroke="#326A7C" stroke-width="2"/>')+
         group("centerline",'<path d="M50 19V83" stroke="#FFF4DF" stroke-dasharray="3 3" stroke-width="1.5"/>')))
def rain(seed=17,count=48):
    """Marked, visible streaks; animate the layer with a vertical/diagonal
    repeated travel or rotation track. A rain effect alone never earns action credit."""
    import random
    if type(seed) is not int or type(count) is not int or not 8<=count<=80:raise ValueError("Invalid rain configuration")
    rng=random.Random(seed)
    art=''.join(f'<path d="M{x:.2f} {y:.2f}l-2 7" stroke="#A2D7EB" stroke-width=".6" opacity=".7" stroke-linecap="round"/>' for x,y in ((rng.uniform(2,98),rng.uniform(0,90)) for _ in range(count)))
    return wrap(group("rain",art))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("kind",choices=["gear","dial","vessel","rain"]);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:f.write(globals()[a.kind]())
if __name__=="__main__":main()
