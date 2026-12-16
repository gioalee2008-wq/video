"""Editorial picture. Pull approved frames only from a matching scene."""
import sys,os
from pathlib import Path
P=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(P/'midnight'/k) for k in ('v5','v4','v3')]
from direct import *
I=P/'Integrated'
root=Path(os.getenv('MIDNIGHT_CACHE','/dev/shm/integrated'))
if __name__=='__main__':
 editorial.root=root;editorial.V=I;editorial.configure=preview
 for a,z,n,_ in shots:
  if n in sys.argv and n not in ('memory','shadow','black'):editorial.render_shot(n,a,z)
