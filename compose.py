import argparse
import pathlib
import subprocess

from music21 import key as m21key, meter, stream, tempo

import harmony
import melody

OUTPUT_DIR = pathlib.Path(__file__).parent / "output"
MUSESCORE_EXE = r"C:\Program Files\MuseScore 3\bin\MuseScore3.exe"


def generate(tonic="C", mode="major", bars=8, tempo_bpm=120, shape="arch",
             octave=4, accomp="block", chords=None, melody_inst="Piano",
             accomp_inst="Piano", seed=None, out="score"):
    k = m21key.Key(tonic if mode != "minor" else tonic.lower())
    k.mode = mode
    score = stream.Score()
    score.insert(0, melody.melody_part(
        k, bars=bars, shape=shape, octave=octave, seed=seed, inst=melody_inst))
    if accomp != "none":
        score.insert(0, harmony.accompaniment_part(
            k, bars=bars, style=accomp,
            chords=chords.split() if chords else None,
            seed=seed, inst=accomp_inst))
    score.insert(0, meter.TimeSignature("4/4"))
    score.insert(0, tempo.MetronomeMark(number=tempo_bpm))
    OUTPUT_DIR.mkdir(exist_ok=True)
    base = OUTPUT_DIR / out
    xml_path = str(base) + ".musicxml"
    mid_path = str(base) + ".mid"
    score.write("musicxml", fp=xml_path)
    score.write("midi", fp=mid_path)
    return score, xml_path, mid_path


def export_mp3(xml_path):
    mp3_path = str(pathlib.Path(xml_path).with_suffix(".mp3"))
    subprocess.run([MUSESCORE_EXE, "-o", mp3_path, xml_path],
                   timeout=180, check=False, capture_output=True)
    if pathlib.Path(mp3_path).exists():
        return mp3_path
    raise RuntimeError("MuseScore MP3 export failed")


def main():
    parser = argparse.ArgumentParser(description="Generate a score from scale shapes + chord bases")
    parser.add_argument("--tonic", default="C")
    parser.add_argument("--mode", default="major", choices=("major", "minor"))
    parser.add_argument("--bars", type=int, default=8)
    parser.add_argument("--tempo", type=int, default=120)
    parser.add_argument("--shape", default="arch", choices=melody.SHAPES)
    parser.add_argument("--octave", type=int, default=4)
    parser.add_argument("--accomp", default="block", choices=harmony.STYLES + ("none",))
    parser.add_argument("--chords", default=None)
    parser.add_argument("--melody-inst", default="Piano")
    parser.add_argument("--accomp-inst", default="Piano")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--out", default="score")
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()

    _, xml_path, mid_path = generate(
        tonic=args.tonic, mode=args.mode, bars=args.bars, tempo_bpm=args.tempo,
        shape=args.shape, octave=args.octave, accomp=args.accomp,
        chords=args.chords, melody_inst=args.melody_inst,
        accomp_inst=args.accomp_inst, seed=args.seed, out=args.out)
    print(f"written: {xml_path}")
    print(f"written: {mid_path}")
    if args.show:
        subprocess.Popen([MUSESCORE_EXE, xml_path])


if __name__ == "__main__":
    main()
