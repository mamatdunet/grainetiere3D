"""The chapter house's tiles, benches and furniture, and the room now called Saint-Benoit, from walls/rooms_then.py, with a door more : to the day room.
Usage : python3 rooms.py <ground.bin>"""
import sys
from pathlib import Path

from tools import *

file = Path(__file__).resolve().parent.parent / 'walls' / 'rooms_then.py'
source = file.read_text()
wall = 'Wall(NE,EB,z,zc,mat=11).build();'
assert wall in source
source = source.replace(wall, "eb=Wall(NE,EB,z,zc,mat=11);x_=-4.36+5.2;eb.hole(x_-.48,x_+.48,z,z+2.12,arch=.35,kind='open',frame=.18,depth=.02);eb.build();")
source = source.replace('bench(11.5,-5.35,z,1.5,.25);', '')      # it stood before that door
exec(compile(source, str(file), 'exec'), {'__file__': str(file), '__name__': 'rooms'})
