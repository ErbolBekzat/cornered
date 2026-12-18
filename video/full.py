"""Full 2K render of the CORNERED video (seed 29, film style).
python3 full.py            -> Cornered_2K.mp4  (2560x1440, 30 fps, ~13 min, with sound)
Re-running only renders the parts that are missing in parts8/, so delete a part's .mp4 to redo it."""
import sys,os,subprocess,pickle; sys.argv=['x']
import renderfx as F; R=F.R
from multiprocessing import Pool
seed=29; CH=1800; R.world(); R.macro(); s=R.Sim(seed); J=[]; os.makedirs('parts8',exist_ok=True)
while not(s.endV and s.V-s.endV>=R.END):              # 30 s checkpoints of the simulation
    if s.f%CH==0: ck=f'parts8/{seed}_{s.f}.pkl'; s.ev=[]; pickle.dump(s,open(ck,'wb')); J.append([seed,s.f,s.f+CH,f'parts8/{seed}_{s.f:06d}.mp4',ck])
    s.frame()
J[-1][2]=s.f; todo=[j for j in J if not os.path.exists(j[3])]; print(len(J),'parts,',len(todo),'to render',flush=True)
with Pool(2) as P: P.starmap(R.part,todo,chunksize=1)
open('l8.txt','w').write(''.join(f"file {j[3]}\n" for j in J)); subprocess.check_call('ffmpeg -y -loglevel error -f concat -i l8.txt -c copy silent8.mp4',shell=True)
subprocess.check_call([sys.executable,'audio.py',str(seed),'silent8.mp4','Cornered_2K.mp4']); print('done -> Cornered_2K.mp4',flush=True)
