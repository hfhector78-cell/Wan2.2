#!/usr/bin/env python3
"""Synthetische Soundeffekte für Shot 2 / Shot 3 (Plink, Whoosh, Boing, Pop, Tap)."""
import sys, wave, numpy as np
SR = 44100
def tone(f0, f1, dur, vib=0, vibf=0, decay=6, harm=0.3):
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    f = np.linspace(f0, f1, t.size) * (1 + vib*np.sin(2*np.pi*vibf*t))
    ph = 2*np.pi*np.cumsum(f)/SR
    y = np.sin(ph) + harm*np.sin(2*ph) + harm*0.4*np.sin(3*ph)
    return y*np.exp(-decay*t/dur)*np.minimum(1, t*400)
def whoosh(dur=0.3):
    n = np.random.default_rng(1).standard_normal(int(SR*dur)); t = np.linspace(0, 1, n.size)
    k = np.convolve(n, np.ones(40)/40, mode="same")*(1-0.5*t)
    return k*np.sin(np.pi*t)**1.5*1.4
def thump(dur=0.15): return tone(110, 55, dur, decay=7, harm=0.1)
def tap(): return tone(900, 700, 0.06, decay=9, harm=0.6)
def add(buf, snd, at, gain=0.5):
    i = int(at*SR); j = min(buf.size, i+snd.size)
    if i < buf.size: buf[i:j] += snd[:j-i]*gain
def save(buf, path):
    buf = np.tanh(buf*1.1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf*32000).astype(np.int16).tobytes())
shot = sys.argv[1]; out = sys.argv[2]
if shot == "shot2":
    buf = np.zeros(int(4.5*SR)); launch = [0.95+0.12*i for i in range(3)]; land = [l+0.85 for l in launch]
    add(buf, tone(300, 180, 0.3, decay=5), 0.35, 0.25)               # Ausholen
    add(buf, whoosh(0.35), 0.93, 0.5)
    for l, f in zip(land, (988, 1175, 1397)): add(buf, tone(f, f*1.01, 0.35, decay=7), l, 0.55)
    for k, n in enumerate((784, 988, 1175, 1568)): add(buf, tone(n, n, 0.4, decay=6), land[-1]+0.2+0.07*k, 0.4)  # Jubel-Arpeggio
    for k in range(3): add(buf, thump(), land[-1]+0.12+0.42*(k+1)-0.0, 0.5)
else:
    buf = np.zeros(int(5.0*SR))
    add(buf, tone(250, 520, 0.45, vib=0.08, vibf=22, decay=4), 0.4, 0.6)    # Boing 1
    add(buf, tone(320, 640, 0.45, vib=0.08, vibf=24, decay=4), 0.9, 0.6)    # Boing 2
    add(buf, tone(500, 520, 0.2, decay=3), 1.4, 0.25); add(buf, tone(420, 400, 0.25, decay=3), 1.62, 0.25)   # "Hmm?"
    for k in range(3): add(buf, tap(), 1.9+0.13*k, 0.6)
    add(buf, whoosh(0.18), 2.35, 0.5)
    add(buf, tone(120, 700, 0.8, vib=0.12, vibf=17, decay=3.5, harm=0.5), 2.4, 0.75)  # großes Boing
    for k in range(3): add(buf, thump(), 3.2+0.4*(k+1)-0.05, 0.4)
    for k, n in enumerate((659, 784, 659, 784, 880)): add(buf, tone(n, n*0.97, 0.18, decay=5), 3.35+0.16*k, 0.35)   # "ha ha ha"
save(buf, out)
