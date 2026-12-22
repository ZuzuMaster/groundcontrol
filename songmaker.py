import math
import os
import random
import struct
import wave

SAMPLE_RATE = 44100

NOTE_OFFSETS = {
    "C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6,
    "E": -5, "F": -4, "F#": -3, "Gb": -3, "G": -2, "G#": -1,
    "Ab": -1, "A": 0, "A#": 1, "Bb": 1, "B": 2,
}


def note_freq(name: str) -> float:
    octave = int(name[-1])
    pitch = name[:-1]
    midi_num = 69 + NOTE_OFFSETS[pitch] + (octave - 4) * 12
    return 440.0 * (2.0 ** ((midi_num - 69) / 12.0))


def env_ad(t: float, dur: float, attack: float = 0.01, decay: float = 4.0, release: float = 0.03) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    a = min(t / max(attack, 1e-5), 1.0)
    d = math.exp(-t * decay)
    r = min((dur - t) / max(release, 1e-5), 1.0)
    return a * d * r


def warm_pad_note(t: float, freq: float, dur: float) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    att = min(t / 0.18, 1.0)
    rel = min((dur - t) / 0.12, 1.0)
    w1 = math.sin(2.0 * math.pi * freq * 0.997 * t)
    w2 = math.sin(2.0 * math.pi * freq * 1.003 * t)
    w3 = 0.25 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
    return (0.42 * w1 + 0.42 * w2 + w3) * att * rel


def celesta_note(t: float, freq: float, dur: float) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    e = env_ad(t, dur, attack=0.004, decay=3.2, release=0.04)
    f1 = math.sin(2.0 * math.pi * freq * t)
    f2 = 0.35 * math.sin(2.0 * math.pi * (freq * 3.0) * t) * math.exp(-t * 10.0)
    return (f1 + f2) * e


def soft_bass_note(t: float, freq: float, dur: float) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    e = env_ad(t, dur, attack=0.015, decay=2.4, release=0.04)
    w = 0.75 * math.sin(2.0 * math.pi * freq * t) + 0.25 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
    return w * e


def pulse_bass_note(t: float, freq: float, dur: float) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    e = env_ad(t, dur, attack=0.005, decay=6.5, release=0.02)
    phase = (t * freq) % 1.0
    saw = 2.0 * phase - 1.0
    sub = math.sin(2.0 * math.pi * freq * t)
    return (0.65 * saw + 0.35 * sub) * e


def rush_lead_note(t: float, freq: float, dur: float) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    e = env_ad(t, dur, attack=0.004, decay=5.0, release=0.02)
    vibrato = 1.0 + 0.0025 * math.sin(2.0 * math.pi * 6.5 * t)
    f = freq * vibrato
    square = 1.0 if ((t * f) % 1.0) < 0.5 else -1.0
    sine = math.sin(2.0 * math.pi * f * t)
    return (0.55 * square + 0.45 * sine) * e


def rush_stab_note(t: float, freq: float, dur: float) -> float:
    if t < 0.0 or t >= dur:
        return 0.0
    e = env_ad(t, dur, attack=0.003, decay=13.0, release=0.02)
    return math.sin(2.0 * math.pi * freq * t) * e


def drum_kick(step_t: float) -> float:
    if step_t < 0.0 or step_t >= 0.18:
        return 0.0
    freq = 55.0 + 95.0 * math.exp(-step_t * 38.0)
    return math.sin(2.0 * math.pi * freq * step_t) * math.exp(-step_t * 18.0)


def drum_snare(step_t: float, rng: random.Random) -> float:
    if step_t < 0.0 or step_t >= 0.14:
        return 0.0
    body = math.sin(2.0 * math.pi * 190.0 * step_t) * math.exp(-step_t * 28.0)
    noise = (rng.random() * 2.0 - 1.0) * math.exp(-step_t * 24.0)
    return 0.45 * body + 0.55 * noise


def drum_hat(step_t: float, rng: random.Random) -> float:
    if step_t < 0.0 or step_t >= 0.05:
        return 0.0
    noise = (rng.random() * 2.0 - 1.0) * math.exp(-step_t * 75.0)
    return noise


def write_wav(path: str, samples: list[float]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    frames = bytearray()
    for s in samples:
        limited = math.tanh(s * 1.15) * 0.9
        val = max(-32767, min(32767, int(limited * 32767)))
        frames.extend(struct.pack("<h", val))

    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(frames)


def make_cozy_game_over(filename: str = "ground_control_game_over.wav") -> None:
    bpm = 74
    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0
    num_bars = 8
    total_sec = num_bars * bar_sec
    total_samples = int(total_sec * SAMPLE_RATE)

    chords = [
        ["C3", "Eb3", "G3", "Bb3"],
        ["Ab2", "C3", "Eb3", "G3"],
        ["F2", "Ab2", "C3", "Eb3"],
        ["G2", "Bb2", "D3", "F3"],
        ["Eb3", "G3", "Bb3", "D4"],
        ["Ab2", "C3", "Eb3", "G3"],
        ["F2", "Ab2", "C3", "Eb3"],
        ["G2", "B2", "D3", "F3"],
    ]
    bass_notes = ["C2", "Ab1", "F1", "G1", "Eb2", "Ab1", "F1", "G1"]
    melody = [
        (0, 0.5, "G5", 1.5), (0, 2.0, "Eb5", 1.5),
        (1, 0.0, "C5", 2.0), (1, 2.5, "Bb4", 1.5),
        (2, 0.5, "Ab4", 1.5), (2, 2.0, "C5", 1.5),
        (3, 0.0, "D5", 3.0),
        (4, 0.5, "G5", 1.5), (4, 2.0, "F5", 1.5),
        (5, 0.0, "Eb5", 2.0), (5, 2.5, "C5", 1.5),
        (6, 0.5, "Bb4", 1.5), (6, 2.0, "Ab4", 1.5),
        (7, 0.0, "G4", 3.5),
    ]

    chord_freqs = [[note_freq(n) for n in c] for c in chords]
    bass_freqs = [note_freq(n) for n in bass_notes]
    mel_events = [
        (m_bar * 4.0 + m_beat, note_freq(n), dur * beat_sec)
        for m_bar, m_beat, n, dur in melody
    ]

    out = [0.0] * total_samples
    for i in range(total_samples):
        t = i / SAMPLE_RATE
        bar_idx = min(int(t // bar_sec), num_bars - 1)
        bar_t = t - bar_idx * bar_sec
        cur_beat = t / beat_sec

        s = 0.0
        for cf in chord_freqs[bar_idx]:
            s += warm_pad_note(bar_t, cf, bar_sec * 0.98) * 0.14
        s += soft_bass_note(bar_t, bass_freqs[bar_idx], beat_sec * 3.6) * 0.24

        for start_b, mf, m_dur in mel_events:
            dt = (cur_beat - start_b) * beat_sec
            if 0.0 <= dt < m_dur:
                s += celesta_note(dt, mf, m_dur) * 0.22

        out[i] = s

    path = os.path.join("wav_out", filename)
    write_wav(path, out)
    print(f"Wrote {path} ({total_sec:.2f}s)")


def make_final_minute_rush(filename: str = "ground_control_rush.wav") -> None:
    bpm = 146
    beat_sec = 60.0 / bpm
    step_sec = beat_sec / 4.0
    bar_sec = beat_sec * 4.0
    num_bars = 16
    total_sec = num_bars * bar_sec
    total_samples = int(total_sec * SAMPLE_RATE)

    prog = [
        ("D2", ["D3", "F3", "A3"]),
        ("D2", ["D3", "F3", "A3"]),
        ("Bb1", ["Bb2", "D3", "F3"]),
        ("C2", ["C3", "E3", "G3"]),
        ("D2", ["D3", "F3", "A3"]),
        ("G2", ["G3", "Bb3", "D4"]),
        ("A2", ["A3", "C#4", "E4"]),
        ("A2", ["A3", "C#4", "E4"]),
    ] * 2

    lead_events = [
        (0, 0.0, "D5", 0.5), (0, 0.5, "F5", 0.5), (0, 1.0, "A5", 0.5), (0, 1.5, "F5", 0.5),
        (0, 2.0, "D5", 0.5), (0, 2.5, "F5", 0.5), (0, 3.0, "G5", 0.5), (0, 3.5, "F5", 0.5),
        (1, 0.0, "A5", 1.0), (1, 1.5, "G5", 0.5), (1, 2.0, "F5", 1.0), (1, 3.0, "E5", 1.0),
        (2, 0.0, "D5", 0.5), (2, 0.5, "F5", 0.5), (2, 1.0, "Bb5", 1.0), (2, 2.0, "A5", 1.0), (2, 3.0, "F5", 1.0),
        (3, 0.0, "E5", 0.5), (3, 0.5, "G5", 0.5), (3, 1.0, "C6", 1.0), (3, 2.0, "B5", 1.0), (3, 3.0, "G5", 1.0),
        (4, 0.0, "A5", 0.5), (4, 0.5, "D6", 0.5), (4, 1.0, "A5", 0.5), (4, 1.5, "F5", 0.5),
        (4, 2.0, "D5", 1.0), (4, 3.0, "F5", 1.0),
        (5, 0.0, "G5", 0.5), (5, 0.5, "Bb5", 0.5), (5, 1.0, "D6", 1.0), (5, 2.0, "C6", 0.5), (5, 2.5, "Bb5", 0.5), (5, 3.0, "A5", 1.0),
        (6, 0.0, "A5", 0.5), (6, 0.5, "C#6", 0.5), (6, 1.0, "E6", 1.0), (6, 2.0, "C#6", 1.0), (6, 3.0, "A5", 1.0),
        (7, 0.0, "G5", 0.5), (7, 0.5, "A5", 0.5), (7, 1.0, "Bb5", 0.5), (7, 1.5, "A5", 0.5),
        (7, 2.0, "G5", 0.5), (7, 2.5, "F5", 0.5), (7, 3.0, "E5", 0.5), (7, 3.5, "C#5", 0.5),
        (8, 0.0, "F5", 0.5), (8, 0.5, "A5", 0.5), (8, 1.0, "D6", 1.0), (8, 2.0, "A5", 0.5), (8, 2.5, "F5", 0.5), (8, 3.0, "D5", 1.0),
        (9, 0.0, "A5", 1.0), (9, 1.0, "C6", 0.5), (9, 1.5, "A5", 0.5), (9, 2.0, "G5", 1.0), (9, 3.0, "F5", 1.0),
        (10, 0.0, "Bb5", 0.5), (10, 0.5, "D6", 0.5), (10, 1.0, "F6", 1.0), (10, 2.0, "D6", 1.0), (10, 3.0, "Bb5", 1.0),
        (11, 0.0, "C6", 0.5), (11, 0.5, "E6", 0.5), (11, 1.0, "G6", 1.0), (11, 2.0, "E6", 1.0), (11, 3.0, "C6", 1.0),
        (12, 0.0, "F6", 1.0), (12, 1.0, "D6", 0.5), (12, 1.5, "A5", 0.5), (12, 2.0, "F5", 1.0), (12, 3.0, "A5", 1.0),
        (13, 0.0, "Bb5", 1.0), (13, 1.0, "D6", 0.5), (13, 1.5, "Bb5", 0.5), (13, 2.0, "G5", 1.0), (13, 3.0, "D6", 1.0),
        (14, 0.0, "C#6", 0.5), (14, 0.5, "E6", 0.5), (14, 1.0, "A6", 1.0), (14, 2.0, "E6", 1.0), (14, 3.0, "C#6", 1.0),
        (15, 0.0, "D6", 0.5), (15, 0.5, "C#6", 0.5), (15, 1.0, "A5", 0.5), (15, 1.5, "G5", 0.5),
        (15, 2.0, "F5", 0.5), (15, 2.5, "E5", 0.5), (15, 3.0, "D5", 0.5), (15, 3.5, "C#5", 0.5),
    ]

    prog_freqs = [(note_freq(r), [note_freq(n) for n in c]) for r, c in prog]
    mel_compiled = [
        (m_bar * 4.0 + m_beat, note_freq(n), dur * beat_sec)
        for m_bar, m_beat, n, dur in lead_events
    ]

    rng = random.Random(42)
    out = [0.0] * total_samples

    for i in range(total_samples):
        t = i / SAMPLE_RATE
        bar_idx = min(int(t // bar_sec), num_bars - 1)
        bar_t = t - bar_idx * bar_sec
        beat_in_bar = bar_t / beat_sec
        cur_beat = t / beat_sec
        step_in_bar = int(beat_in_bar * 4.0)
        step_t = (beat_in_bar * 4.0 - step_in_bar) * step_sec

        root_f, chord_f = prog_freqs[bar_idx]
        s = 0.0

        # 8th-note pulsing bass
        eighth_idx = int(beat_in_bar * 2.0)
        eighth_t = (beat_in_bar * 2.0 - eighth_idx) * (beat_sec * 0.5)
        bass_amp = 0.28 if eighth_idx % 2 == 0 else 0.22
        s += pulse_bass_note(eighth_t, root_f, beat_sec * 0.45) * bass_amp

        # Pizzicato-style stabs on beats 0.0, 1.5, 3.0
        for sb in (0.0, 1.5, 3.0):
            dt_stab = (beat_in_bar - sb) * beat_sec
            if 0.0 <= dt_stab < beat_sec * 0.35:
                for cf in chord_f:
                    s += rush_stab_note(dt_stab, cf, beat_sec * 0.35) * 0.09

        # 16th-note clockwork drums
        s += drum_hat(step_t, rng) * (0.14 if step_in_bar % 2 == 1 else 0.08)
        if step_in_bar in (0, 4, 8, 12):
            s += drum_kick(step_t) * 0.36
        if step_in_bar in (4, 12):
            s += drum_snare(step_t, rng) * 0.22

        # Lead melody
        for start_b, lf, l_dur in mel_compiled:
            dt = (cur_beat - start_b) * beat_sec
            if 0.0 <= dt < l_dur:
                s += rush_lead_note(dt, lf, l_dur) * 0.17

        out[i] = s

    path = os.path.join("wav_out", filename)
    write_wav(path, out)
    print(f"Wrote {path} ({total_sec:.2f}s)")


if __name__ == "__main__":
    make_cozy_game_over()
    make_final_minute_rush()
