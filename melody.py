import random

from music21 import instrument, key as m21key, note, pitch, scale as m21scale, stream

SHAPES = ("up", "down", "arch", "valley", "walk", "wave", "step_up", "step_down")

CYCLE_PATTERNS = {
    "wave": (1, 1, -1, -1),
    "step_up": (1, 0, 1, 0),
    "step_down": (-1, 0, -1, 0),
}

RHYTHMS = (
    (1.0, 1.0, 1.0, 1.0),
    (2.0, 1.0, 1.0),
    (1.0, 1.0, 2.0),
    (2.0, 2.0),
    (1.5, 0.5, 2.0),
    (0.5, 0.5, 1.0, 1.0, 1.0),
    (0.5, 0.5, 0.5, 0.5, 1.0, 1.0),
    (4.0,),
)

LADDER_SIZE = 15
CENTER = LADDER_SIZE // 2
MAX_STEP = CENTER - 2


def scale_for(k):
    if k.mode == "minor":
        return m21scale.MinorScale(k.tonic)
    return m21scale.MajorScale(k.tonic)


def _ladder(k, base_octave):
    sc = scale_for(k)
    start = pitch.Pitch(k.tonic.name)
    start.octave = base_octave
    end = start.transpose("P8").transpose("P8")
    pitches = list(sc.getPitches(start, end))
    if len(pitches) < LADDER_SIZE:
        pitches.append(end)
    return pitches[:LADDER_SIZE]


def _directions(shape, count, rng):
    if shape == "up":
        return [1] * count
    if shape == "down":
        return [-1] * count
    if shape == "arch":
        mid = count / 2
        return [1 if i < mid else -1 for i in range(count)]
    if shape == "valley":
        mid = count / 2
        return [-1 if i < mid else 1 for i in range(count)]
    if shape == "walk":
        return [rng.choice((1, 1, -1, -1, 0)) for _ in range(count)]
    if shape in CYCLE_PATTERNS:
        pat = CYCLE_PATTERNS[shape]
        return [pat[i % len(pat)] for i in range(count)]
    raise ValueError(f"unknown shape: {shape}")


def melody_part(k, bars, shape="arch", octave=5, seed=None, inst="Flute"):
    rng = random.Random(seed)
    ladder = _ladder(k, octave)
    part = stream.Part()
    part.insert(0, instrument.fromString(inst))
    part.insert(0, k)
    degree = 0
    durations = rng.choice(RHYTHMS)
    for bar in range(bars):
        dirs = _directions(shape, len(durations), rng)
        for qlen, direction in zip(durations, dirs):
            target = degree + direction
            if target > MAX_STEP or target < -MAX_STEP:
                target = degree - direction
            degree = target
            n = note.Note(ladder[CENTER + degree])
            n.quarterLength = qlen
            part.append(n)
    if bars > 0:
        last = part.notes[-1]
        rest_degree = max(-MAX_STEP, min(MAX_STEP, round(degree / 7) * 7))
        last.pitch = ladder[CENTER + rest_degree]
    return part
