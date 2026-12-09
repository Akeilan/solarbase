#!/usr/bin/env python3
"""Generate original 8-bit style UI sounds (pulse/triangle/noise, SID-ish)."""
import os
import wave

import numpy as np

SR = 44100
OUT = os.path.expanduser("~/.local/share/retro-theme/sounds")


def freq(note):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
             "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    n, octv = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (octv - 4) - 9) / 12)


def env(n, a=0.005, d=0.08, s=0.6, r=0.08):
    t = np.arange(n) / SR
    dur = n / SR
    e = np.where(t < a, t / a, np.where(t < a + d, 1 - (1 - s) * (t - a) / d, s))
    rel = np.clip((dur - t) / r, 0, 1)
    return e * rel


def pulse(f, dur, width=0.25, vib=0.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    ph = np.cumsum(f * (1 + vib * np.sin(2 * np.pi * 6 * t)) / SR)
    w = width + 0.15 * np.sin(2 * np.pi * 1.5 * t)  # pulse-width sweep
    return np.where((ph % 1) < w, 1.0, -1.0) * env(n)


def tri(f, dur):
    n = int(SR * dur)
    ph = np.arange(n) * f / SR
    return (2 * np.abs(2 * (ph % 1) - 1) - 1) * env(n, d=0.05, s=0.8)


def seq(notes, voice, step):
    parts = [voice(freq(n), step) if n else np.zeros(int(SR * step)) for n in notes]
    return np.concatenate(parts)


def mix(*tracks):
    n = max(len(t) for t, _ in tracks)
    out = np.zeros(n)
    for tr, g in tracks:
        out[:len(tr)] += g * tr
    return out


def lowpass(x, k=6):
    return np.convolve(x, np.ones(k) / k, mode="same")


def save(name, x, vol=0.5):
    x = lowpass(x)
    x = x / (np.max(np.abs(x)) + 1e-9) * vol
    pcm = (x * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def arp(chord, dur, rate=0.04):
    """Fast chip arpeggio over a chord for `dur` seconds."""
    out, t = [], 0.0
    i = 0
    while t < dur:
        out.append(pulse(freq(chord[i % len(chord)]), rate, 0.5))
        t += rate
        i += 1
    return np.concatenate(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    s = 0.14
    # Login jingle: rising melody over arpeggiated chords and a triangle bass
    lead = seq(["C5", "E5", "G5", "C6", None, "B5", "G5", "A5", "B5", "C6", None, None, "C6"],
               lambda f, d: pulse(f, d, 0.3, vib=0.004), s)
    harm = np.concatenate([arp(["C4", "E4", "G4"], 4 * s), arp(["A3", "C4", "E4"], 2 * s),
                           arp(["F3", "A3", "C4"], 2 * s), arp(["G3", "B3", "D4"], 2 * s),
                           arp(["C4", "E4", "G4"], 3 * s)])
    bass = seq(["C3", None, "C3", None, "A2", None, "F2", None, "G2", None, "C3", None, None],
               tri, s)
    save("login.wav", mix((lead, 0.5), (harm, 0.22), (bass, 0.5)))
    # Logout: falling phrase
    lead = seq(["C6", "G5", "E5", "C5", None, "G4", "C4"], lambda f, d: pulse(f, d, 0.3), 0.12)
    bass = seq(["C3", None, None, "G2", None, None, "C2"], tri, 0.12)
    save("logout.wav", mix((lead, 0.5), (bass, 0.5)))
    # Notification: two-note blip
    save("notification.wav", seq(["E6", "B6"], lambda f, d: pulse(f, d, 0.25), 0.07), 0.4)
    # Workspace switch: quick upward sweep
    n = int(SR * 0.12)
    t = np.arange(n) / SR
    f = np.linspace(300, 1400, n)
    save("switch.wav", np.where((np.cumsum(f / SR) % 1) < 0.5, 1.0, -1.0) * env(n, r=0.04), 0.3)
    # Tile: short click
    save("tile.wav", pulse(freq("A5"), 0.05, 0.12), 0.3)
    # Plug / unplug
    save("plug.wav", seq(["C5", "G5"], lambda f, d: pulse(f, d), 0.06), 0.35)
    save("unplug.wav", seq(["G5", "C5"], lambda f, d: pulse(f, d), 0.06), 0.35)


if __name__ == "__main__":
    main()
