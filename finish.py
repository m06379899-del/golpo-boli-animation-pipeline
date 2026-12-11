#!/usr/bin/env python3
"""Batch-3 finish (VM): concat voice, encode frames + voice -> ../<slug>.mp4.
Usage: EP_SLUG=<slug> python3 finish.py  (WORK_DIR = this build dir)"""
import glob, os, subprocess, sys, time

WORK = os.environ.get('WORK_DIR') or os.path.dirname(os.path.abspath(__file__))
SLUG = os.environ['EP_SLUG']

def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:]); print(r.stderr[-3000:]); sys.exit(1)

mp3s = sorted(glob.glob(os.path.join(WORK, '..', 'voice', 'scene-*.mp3')))
lst = os.path.join(WORK, 'voice_list.txt')
with open(lst, 'w') as f:
    for p in mp3s:
        f.write(f"file '{os.path.abspath(p)}'\n")

t0 = time.time()
run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
     '-c:a', 'aac', '-b:a', '128k', os.path.join(WORK, 'voice.aac')])
print(f'VOICE_SECONDS {time.time() - t0:.1f}', flush=True)

out = os.path.join(WORK, '..', f'{SLUG}.mp4')
t0 = time.time()
run(['ffmpeg', '-y', '-framerate', '24', '-i', os.path.join(WORK, 'frames', '%05d.jpg'),
     '-i', os.path.join(WORK, 'voice.aac'),
     '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
     '-c:a', 'copy', '-shortest', out])
print(f'ENCODE_SECONDS {time.time() - t0:.1f}', flush=True)
print('DONE', os.path.abspath(out))
