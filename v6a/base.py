import os
from pathlib import Path
P=Path(__file__).resolve().parents[2]
W=Path(os.getenv('V6A','/dev/shm/midnight6a'))
M=P/'Integrated'
A=W/'audio'
for p in ('scenes','frames','audio','qa','review'): (W/p).mkdir(parents=True,exist_ok=True)
