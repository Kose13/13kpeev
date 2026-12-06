"""Plovdiv Day — a soundtrack structured by the hours of the day.

Six movements, one per part of the day, in A minor:
  05:30 Dawn over Nebet Tepe      (ambient pad, 70 BPM)
  08:00 Morning in Kapana         (plucked arps, light hats, 100 BPM)
  12:00 Midday on Glavna Street   (full groove, 120 BPM)
  16:00 Afternoon by the Maritsa  (flowing 16ths, 110 BPM)
  19:30 Sunset on the hills       (warm, slow, 85 BPM)
  22:00 Night lights              (deep drone, 60 BPM)
"""

import numpy as np
import wave

SR = 44100
SECTION_SECONDS = 20.0
CROSSFADE = 1.5

def midi(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)

def n2s(start, t):
    """Note time -> absolute sample index range."""
    i0 = int(start * SR)
    i1 = int((start + t) * SR)
    return i0, i1

def add(buf, sig, start, gain=1.0):
    i0, _ = n2s(start, 0)
    i1 = min(i0 + len(sig), len(buf))
    if i0 < len(buf):
        buf[i0:i1] += sig[: i1 - i0] * gain

def adsr(n, a, d, s_level, r, s_dur):
    t = np.arange(n) / SR
    a_n = max(int(a * SR), 1)
    d_n = max(int(d * SR), 1)
    r_n = max(int(r * SR), 1)
    env = np.zeros(n)
    a_end = min(a_n, n)
    env[:a_end] = np.linspace(0, 1, a_end)
    d_end = min(a_n + d_n, n)
    env[a_end:d_end] = np.linspace(1, s_level, d_end - a_end)
    s_end = max(d_end, n - r_n)
    env[d_end:s_end] = s_level
    r_start = min(s_end, n)
    env[r_start:] = np.linspace(env[r_start - 1] if r_start > 0 else s_level, 0, n - r_start)
    return env

def pad_chord(freqs, dur, bright=0.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.15, 0.15):
            fd = f * 2 ** (det / 100.0)
            out += np.sin(2 * np.pi * fd * t)
            out += bright * 0.35 * np.sin(2 * np.pi * 2 * fd * t)
            out += bright * 0.15 * np.sin(2 * np.pi * 3 * fd * t)
    lfo = 1.0 + 0.08 * np.sin(2 * np.pi * 0.15 * t)
    env = adsr(n, 1.2, 0.5, 0.85, 1.2, dur)
    out *= lfo * env
    return out / max(len(freqs) * 2.5, 1)

def pluck(freq, dur=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.sin(2 * np.pi * freq * t)
    out += 0.5 * np.sin(2 * np.pi * 2 * freq * t)
    out += 0.2 * np.sin(2 * np.pi * 3 * freq * t)
    out *= np.exp(-t * 7.0)
    return out / 1.7

def bass_note(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.sin(2 * np.pi * freq * t)
    out += 0.3 * np.tanh(3 * np.sin(2 * np.pi * freq * t))
    out *= adsr(n, 0.01, 0.1, 0.8, min(0.15, dur * 0.3), dur)
    return out / 1.3

def kick():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    f = 100 * np.exp(-t * 18) + 40
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)

def hat(dur=0.06, open_=False):
    n = int((0.25 if open_ else dur) * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(7).standard_normal(n)
    noise = np.diff(noise, prepend=0.0)
    return noise * np.exp(-t * (18 if open_ else 60)) * 0.5

def delay(sig, time_s, fb=0.3, mix=0.25):
    d = int(time_s * SR)
    out = sig.copy()
    echo = np.zeros_like(sig)
    echo[d:] = sig[:-d] * mix
    for _ in range(3):
        echo[d:] += echo[:-d] * fb * 0.5
    return out + echo

CHORDS = {
    "Am": [57, 60, 64, 69],
    "F":  [53, 57, 60, 65],
    "C":  [48, 55, 60, 64],
    "G":  [55, 59, 62, 67],
    "Dm": [50, 53, 57, 62],
    "Em": [52, 55, 59, 64],
}
PROG = ["Am", "F", "C", "G"]

def pent_top(chord_root_midi):
    """A-minor-pentatonic melody notes above the chord."""
    scale = [0, 3, 5, 7, 10]
    base = 69
    return [base + 12 + s for s in scale]

SECTIONS = [
    dict(name="0530_zora", bpm=70,  prog=["Am", "F", "Am", "G"],    pad=0.9, arp=None,  bass=None,  kick=None, hat=None),
    dict(name="0800_kapana", bpm=100, prog=PROG,                    pad=0.7, arp=8,     bass=None,  kick=None, hat="8"),
    dict(name="1200_glavna", bpm=120, prog=PROG,                    pad=0.6, arp=8,     bass="q",   kick="4",  hat="off"),
    dict(name="1600_marica", bpm=110, prog=["Am", "G", "F", "G"],   pad=0.6, arp=16,    bass="q",   kick="4",  hat="8"),
    dict(name="1930_zalez", bpm=85,  prog=["F", "G", "Am", "Am"],   pad=0.9, arp=8,     bass="h",   kick=None, hat=None),
    dict(name="2200_nosht", bpm=60,  prog=["Am", "Dm", "F", "Em"],  pad=1.0, arp=None,  bass="w",   kick=None, hat=None),
]

def render_section(sec, dur):
    n = int(dur * SR)
    buf = np.zeros(n)
    beat = 60.0 / sec["bpm"]
    bar = 4 * beat
    rng = np.random.default_rng(hash(sec["name"]) % (2**32))

    pad_gain = sec["pad"] * 0.55
    arp_div = sec["arp"]
    t = 0.0
    bar_i = 0
    while t < dur - 0.5:
        chord = sec["prog"][bar_i % len(sec["prog"])]
        freqs = [midi(m) for m in CHORDS[chord]]
        add(buf, pad_chord(freqs, min(bar * 1.05, dur - t)), t, pad_gain)

        if sec["bass"] == "q":
            for b in range(4):
                add(buf, bass_note(freqs[0] / 2, beat * 0.9), t + b * beat, 0.5)
        elif sec["bass"] == "h":
            for b in (0, 2):
                add(buf, bass_note(freqs[0] / 2, beat * 1.8), t + b * beat, 0.45)
        elif sec["bass"] == "w":
            add(buf, bass_note(freqs[0] / 2, min(bar, dur - t)), t, 0.4)

        if arp_div:
            step = beat / (arp_div / 4)
            k = 0
            ts = t
            while ts < min(t + bar, dur - 0.2):
                notes = pent_top(0)
                deg = notes[(k * 3 + bar_i) % len(notes)] - (12 if k % 5 == 4 else 0)
                g = 0.30 if k % 2 == 0 else 0.20
                add(buf, pluck(midi(deg), 0.45), ts, g * (1.0 if k % 4 else 0.8))
                ts += step
                k += 1

        if sec["kick"] == "4":
            for b in range(4):
                add(buf, kick(), t + b * beat, 0.55)
        if sec["hat"]:
            step = beat / (2 if sec["hat"] == "8" else 2)
            off = step / 2 if sec["hat"] == "off" else 0.0
            ts = t + off
            while ts < min(t + bar, dur - 0.1):
                add(buf, hat(open_=(rng.random() < 0.12)), ts, 0.30)
                ts += step

        t += bar
        bar_i += 1
    return buf

def main():
    total = int((len(SECTIONS) * SECTION_SECONDS + 2) * SR)
    mix = np.zeros(total)
    for i, sec in enumerate(SECTIONS):
        s = render_section(sec, SECTION_SECONDS + CROSSFADE)
        start = int(i * SECTION_SECONDS * SR)
        end = min(start + len(s), total)
        seg = s[: end - start]
        fade_n = int(CROSSFADE * SR)
        if i > 0:
            seg[:fade_n] *= np.linspace(0, 1, fade_n) ** 0.5
        if i < len(SECTIONS) - 1:
            seg[-fade_n:] *= np.linspace(1, 0, fade_n) ** 0.5
        mix[start:end] += seg

    for j, sec in enumerate(SECTIONS):
        print(f"  {j+1}. {sec['name']}  ({sec['bpm']} BPM)")

    mix = delay(mix, 0.28, fb=0.35, mix=0.18)
    tail = int(2.0 * SR)
    mix[-tail:] *= np.linspace(1, 0, tail)
    head = int(1.0 * SR)
    mix[:head] *= np.linspace(0, 1, head)

    peak = np.max(np.abs(mix)) or 1.0
    mix = np.tanh(mix / peak * 1.2) * 0.85

    left = mix
    d = int(0.012 * SR)
    right = np.concatenate([np.zeros(d), mix[:-d]]) * 0.97
    stereo = np.stack([left, right], axis=1)
    pcm = (stereo * 32767).astype(np.int16)

    out = "plovdiv_day.wav"
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    mins = len(pcm) / SR / 60
    print(f"OK: {out} — {mins:.1f} min, 44.1 kHz stereo")

if __name__ == "__main__":
    main()
