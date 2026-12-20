import random

from music21 import chord as m21chord, instrument, key as m21key, note, pitch as m21pitch, roman, stream

MAJOR_DEFAULT = ("I", "V", "vi", "IV")
MINOR_DEFAULT = ("i", "VI", "III", "VII")
MIDI_CEILING = 59

STYLES = ("block", "half", "pulse", "quarters", "oompah",
          "arp_up", "arp_down", "arp_updown", "alberti")


def _lower(pitches):
    out = []
    for p in pitches:
        q = m21pitch.Pitch(p.nameWithOctave)
        while q.midi > MIDI_CEILING:
            q.octave -= 1
        out.append(q)
    return out


def _bar_chord(symbol, k):
    rn = roman.RomanNumeral(symbol, k)
    return _lower(rn.pitches)


def _arp_notes(pitches, bar_len, style):
    order = list(pitches[:4]) if len(pitches) > 3 else list(pitches)
    step = 0.5
    count = int(bar_len / step)
    n = len(order)
    seq = []
    if style == "arp_updown":
        for i in range(count):
            j = i % n
            if i % (2 * n) >= n:
                j = n - 1 - j
            seq.append(order[j])
    elif style == "arp_up":
        for i in range(count):
            seq.append(order[i % n])
    elif style == "arp_down":
        rev = order[::-1]
        for i in range(count):
            seq.append(rev[i % n])
    elif style == "alberti":
        low, mid, high = order[0], order[1], order[2]
        pat = (low, high, mid, high)
        for i in range(count):
            seq.append(pat[i % 4])
    else:
        raise ValueError(f"unknown arp style: {style}")
    return seq, step


def accompaniment_part(k, bars, style="block", chords=None, octave=2, seed=None, inst="Piano"):
    rng = random.Random(seed)
    if chords is None:
        chords = MINOR_DEFAULT if k.mode == "minor" else MAJOR_DEFAULT
    part = stream.Part()
    part.insert(0, instrument.fromString(inst))
    part.insert(0, k)
    bar_len = 4.0
    for bar in range(bars):
        pitches = _bar_chord(chords[bar % len(chords)], k)
        if style == "block":
            c = m21chord.Chord(pitches)
            c.quarterLength = bar_len
            part.append(c)
        elif style == "half":
            for half in (pitches, pitches):
                c = m21chord.Chord(half)
                c.quarterLength = bar_len / 2
                part.append(c)
        elif style == "pulse":
            for _ in range(8):
                c = m21chord.Chord(pitches)
                c.quarterLength = 0.5
                part.append(c)
        elif style == "quarters":
            for _ in range(4):
                c = m21chord.Chord(pitches)
                c.quarterLength = 1.0
                part.append(c)
        elif style == "oompah":
            for beat in range(4):
                if beat % 2 == 0:
                    n = note.Note(pitches[0])
                    n.quarterLength = 1.0
                    part.append(n)
                else:
                    c = m21chord.Chord(pitches[1:])
                    c.quarterLength = 1.0
                    part.append(c)
        elif style in ("arp_up", "arp_down", "arp_updown", "alberti"):
            seq, step = _arp_notes(pitches, bar_len, style)
            for p in seq:
                n = note.Note(p)
                n.quarterLength = step
                part.append(n)
        else:
            raise ValueError(f"unknown style: {style}")
    return part
