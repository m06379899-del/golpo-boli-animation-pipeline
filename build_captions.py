#!/usr/bin/env python3
"""Batch-3 auto caption builder (VM).
For each voice/scene-XX.mp3: ffprobe duration + ffmpeg silencedetect
(-35dB, d=0.22) -> speech segments -> distribute the scene's words across
segments weighted by char length, split long captions (MAXCH 34).
Writes build/captions.json (ABSOLUTE times) and build/durations.json."""
import json, math, os, re, subprocess, sys

BASE = os.path.dirname(os.path.abspath(__file__))
MAXCH = 34

def probe_dur(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout.strip())

def speech_segments(path, dur):
    r = subprocess.run(['ffmpeg', '-i', path, '-af', 'silencedetect=noise=-35dB:d=0.22',
                        '-f', 'null', '-'], capture_output=True, text=True)
    sils = []
    cur = None
    for line in r.stderr.splitlines():
        m = re.search(r'silence_start: ([\d.]+)', line)
        if m:
            cur = float(m.group(1))
        m = re.search(r'silence_end: ([\d.]+)', line)
        if m and cur is not None:
            sils.append((cur, float(m.group(1))))
            cur = None
    if cur is not None:
        sils.append((cur, dur))
    segs = []
    prev = 0.0
    for a, b in sils:
        if a - prev >= 0.12:
            segs.append((prev, a))
        prev = max(prev, b)
    if dur - prev >= 0.12:
        segs.append((prev, dur))
    if not segs:
        segs = [(0.0, dur)]
    # snap near-zero start to 0 (TTS files start speaking almost immediately)
    a, b = segs[0]
    if a <= 0.30:
        segs[0] = (0.0, b)
    a, b = segs[-1]
    if dur - b <= 0.30:
        segs[-1] = (a, dur)
    return segs

def emit(caps, a, b, seg_words):
    t = ' '.join(seg_words)
    if len(t) > MAXCH and len(seg_words) > 2:
        n = math.ceil(len(t) / MAXCH)
        per = math.ceil(len(seg_words) / n)
        parts = [seg_words[i:i + per] for i in range(0, len(seg_words), per)]
        total_ch = sum(len(' '.join(p)) for p in parts)
        tcur = a
        for p in parts:
            dur = (b - a) * (len(' '.join(p)) / max(1, total_ch))
            caps.append({'start': round(tcur, 3), 'end': round(tcur + dur, 3), 'text': ' '.join(p)})
            tcur += dur
    else:
        caps.append({'start': round(a, 3), 'end': round(b, 3), 'text': t})

def distribute(words, segs):
    total_t = sum(b - a for a, b in segs)
    weights = [max(1, len(w)) for w in words]
    total_w = sum(weights)
    out = []
    wi = 0
    acc_target = 0.0
    consumed = 0.0
    for si, (a, b) in enumerate(segs):
        share = (b - a) / total_t
        acc_target += share * total_w
        seg_words = []
        while wi < len(words) and (consumed + weights[wi] <= acc_target or si == len(segs) - 1):
            seg_words.append(words[wi])
            consumed += weights[wi]
            wi += 1
        out.append((a, b, seg_words))
    if wi < len(words):
        a, b, w = out[-1]
        out[-1] = (a, b, w + words[wi:])
    return out

def main():
    vt = os.path.join(BASE, 'voice-text')
    scenes = sorted(f for f in os.listdir(vt) if f.startswith('scene-') and f.endswith('.txt'))
    caps = []
    durs = []
    offset = 0.0
    for i, fn in enumerate(scenes, 1):
        mp3 = os.path.join(BASE, 'voice', f'scene-{i:02d}.mp3')
        if not os.path.exists(mp3):
            print('MISSING', mp3); sys.exit(1)
        dur = probe_dur(mp3)
        segs = speech_segments(mp3, dur)
        text = open(os.path.join(vt, fn), encoding='utf-8').read().strip()
        words = text.split()
        for a, b, seg_words in distribute(words, segs):
            if not seg_words:
                continue
            emit(caps, offset + a, offset + b, seg_words)
        durs.append(round(dur, 2))
        offset += dur
        print(f'scene {i}: dur {dur:.2f}s, {len(segs)} speech segs')
    os.makedirs(os.path.join(BASE, 'build'), exist_ok=True)
    json.dump(caps, open(os.path.join(BASE, 'build', 'captions.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump({'dur': durs, 'total': round(offset, 2)},
              open(os.path.join(BASE, 'build', 'durations.json'), 'w'), indent=1)
    print(f'{len(caps)} captions, total {offset:.2f}s, DUR={durs}')

if __name__ == '__main__':
    main()
