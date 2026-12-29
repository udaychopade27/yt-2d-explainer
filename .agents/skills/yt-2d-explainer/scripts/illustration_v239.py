"""Original modular vector assets; named functional parts support animation."""
from illustration_v234 import item
ART={
 "umbrella":{
  "canopy":'<path d="M5 42Q9 12 50 9Q91 12 95 42Q80 31 65 42Q50 31 35 42Q20 31 5 42Z" fill="#eeb44f" stroke="#694f3b" stroke-width="2"/><path d="M50 9Q28 20 35 42M50 9Q72 20 65 42" fill="none" stroke="#b77b37" stroke-width="2"/>',
  "shaft":'<path d="M50 40V84" fill="none" stroke="#567388" stroke-width="4"/>',
  "handle":'<path d="M50 80V88Q50 98 60 98Q69 98 69 90" fill="none" stroke="#263b4c" stroke-width="5" stroke-linecap="round"/>'
 },
 "battery_cell":{
  "case":'<path d="M19 16H81V90H19Z" fill="#253e52" stroke="#8da9b3" stroke-width="3"/><path d="M24 21H76V85H24Z" fill="#d0e2df"/>',
  "anode":'<path d="M28 24H41V82H28Z" fill="#526f85"/><path d="M30 28V78M35 28V78" stroke="#a0b5bb" stroke-width="2"/>',
  "separator":'<path d="M47 24H53V82H47Z" fill="#e5ba70"/>',
  "cathode":'<path d="M59 24H72V82H59Z" fill="#b96954"/><path d="M62 28V78M67 28V78" stroke="#e8a789" stroke-width="2"/>',
  "terminals":'<path d="M28 16V8H41V16M59 16V8H72V16" fill="#9eb5be" stroke="#39556b" stroke-width="2"/>'
 },
 "suspension_strut":{
  "mounts":'<ellipse cx="50" cy="10" rx="20" ry="5" fill="#85a4b1"/><ellipse cx="50" cy="90" rx="14" ry="5" fill="#85a4b1"/>',
  "damper":'<path d="M44 20H56V52H44Z" fill="#a9c6c8"/><path d="M40 49H60V87H40Z" fill="#38576e" stroke="#182e40" stroke-width="2"/>',
  "spring":'<path d="M50 17L28 24L72 32L28 40L72 48L28 56L72 64L28 72L50 79" fill="none" stroke="#e8b75d" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>'
 }
}
def artwork(name):return item(ART[name])
from illustration_v238 import PROFILES as PREVIOUS
PROFILES={**PREVIOUS,**{k:set(v) for k,v in ART.items()}}
