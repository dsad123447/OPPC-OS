"""Replay a synthetic turn using the installed Freedoom 1 files. No persistent changes."""
import argparse
import os
from pathlib import Path
import re
import runpy
import statistics
import subprocess
import sys
import tempfile
from unittest.mock import patch

def run(root, ticks, rounds):
    sys.path.insert(0,str(root/"usr/lib/lad"))
    launcher=runpy.run_path(str(root/"usr/bin/oppc-game"))
    video=launcher["h3_video"]
    game=Path("/usr/games/dsda-doom")
    wad=Path("/usr/share/games/doom/freedoom1.wad")
    if not game.is_file() or not wad.is_file():
        raise SystemExit("Install freedoom and dsda-doom first.")
    results={name:[] for name in ("original","800x600","2x")}
    for iteration in range(rounds):
        order=list(results)
        if iteration%2:
            order.reverse()
        for mode in order:
            with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HOME=tmp,
                    XDG_CONFIG_HOME=tmp, XDG_DATA_HOME=tmp, SDL_AUDIODRIVER="dummy"):
                for key in ("SDL_RENDER_DRIVER","SDL_FRAMEBUFFER_ACCELERATION"):
                    os.environ.pop(key,None)
                # Vanilla 1.9 E1M1, one player, repeated right turn, end marker.
                demo=Path(tmp)/"turn.lmp"
                demo.write_bytes(bytes([109,2,1,1,0,0,0,0,0,1,0,0,0])+bytes([0,0,2,0])*ticks+b"\x80")
                with patch.dict(video.__globals__,select=lambda *args:mode):
                    options=video()
                completed=subprocess.run([game,"-iwad",wad,*options,"-nosound","-timedemo","turn.lmp","-verbose"],
                    cwd=tmp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=420)
                log=completed.stdout.decode(errors="replace")
                fps=re.search(r"Timed (\d+) gametics in \d+ realtics = ([\d.]+) frames per second",log)
                res="400x300" if mode=="2x" else "800x600"
                if completed.returncode or not fps or int(fps[1])!=ticks or "Using resolution "+res not in log:
                    raise RuntimeError(log[-800:])
                results[mode].append(float(fps[2]))
                print(mode,res,fps[0],flush=True)
    for mode,samples in results.items():
        print(mode,"median FPS",statistics.median(samples),"n",len(samples))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("/"),help="Installed or extracted OPPC root")
    parser.add_argument("--ticks",type=int,default=350,choices=range(35,3501),metavar="35..3500")
    parser.add_argument("--rounds",type=int,default=3,choices=range(1,11))
    args=parser.parse_args()
    run(args.root.resolve(),args.ticks,args.rounds)
