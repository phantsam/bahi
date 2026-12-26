"""Puts scenes (picture + spoken line) together as an MP4. Offline: Windows voice, Edge for the pictures, ffmpeg.

from video import build; build([("text to speak", "picture.png"), ...], "media/gawah.mp4")
"""
import pathlib
import subprocess
import tempfile
import wave

import imageio_ffmpeg

SAY = """
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Zira Desktop'); $s.Rate = 1
Get-ChildItem '{0}' -Filter *.txt | ForEach-Object {{
  $s.SetOutputToWaveFile($_.FullName + '.wav'); $s.Speak([IO.File]::ReadAllText($_.FullName)) }}
$s.SetOutputToNull()
"""


def seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def build(scenes, out, pause=0.45):
    """scenes: (spoken text, [pictures]). Several pictures share the time of their line."""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for i, (text, _) in enumerate(scenes):
            (tmp / f"{i:03d}.txt").write_text(text, encoding="utf-8")
        subprocess.run(["powershell", "-NoProfile", "-Command", SAY.format(tmp)], check=True)
        shown, spoken, total = [], [], 0.0
        for i, (_, pics) in enumerate(scenes):
            wav, dur = tmp / f"{i:03d}.txt.wav", 0
            dur = seconds(wav) + pause
            total += dur
            for p in pics:
                shown.append(f"file '{pathlib.Path(p).resolve().as_posix()}'\nduration {dur / len(pics):.3f}")
            with wave.open(str(wav)) as w:
                par, data = w.getparams(), w.readframes(w.getnframes())
            spoken.append(data + b"\0" * (int(pause * par.framerate) * par.sampwidth * par.nchannels))
        shown.append(shown[-1].split("\n")[0])
        (tmp / "list.txt").write_text("\n".join(shown), encoding="utf-8")
        with wave.open(str(tmp / "voice.wav"), "wb") as w:
            w.setparams(par)
            w.writeframes(b"".join(spoken))
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-i", str(tmp / "voice.wav"),
                        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:white,fps=25,format=yuv420p",
                        "-c:v", "libx264", "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    return total
