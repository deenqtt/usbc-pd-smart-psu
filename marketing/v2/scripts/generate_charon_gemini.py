#!/usr/bin/env python3
"""Optional helper: generate real Gemini TTS 'Charon' voiceover clips when GEMINI_API_KEY is set.

Usage:
  export GEMINI_API_KEY="your-key-here"
  python3 marketing/v2/scripts/generate_charon_gemini.py --audition   # short sample only
  python3 marketing/v2/scripts/generate_charon_gemini.py              # all 5 shot WAVs
"""
import argparse
import base64
import json
import os
import sys
import urllib.request
import wave
from pathlib import Path

MODEL = "gemini-2.5-flash-preview-tts"
VOICE = "Charon"
OUT_AUDITION = Path(__file__).resolve().parents[1] / "auditions" / "voice_charon_gemini.wav"
OUT_AUDIO_DIR = Path(__file__).resolve().parents[1] / "audio"

SHOT_LINES = [
    ("vo_shot1.wav", "Plug into any USB-C PD port. Instant lab power, right on your desk."),
    ("vo_shot2.wav", "Dial in five to twenty volts. Press once, and bring your prototype to life."),
    ("vo_shot3.wav", "Hit a fault? The hardware e-fuse cuts power in point-four milliseconds."),
    ("vo_shot4.wav", "Every millimeter engineered for the bench. Built to protect, designed to print."),
    ("vo_shot5.wav", "USB-C PD Smart PSU. Pocket power, done right."),
]

STYLE_PROMPT = (
    "Speak in a calm, informative, studio-grade hardware product launch narration "
    "(Apple / Teenage Engineering documentary feel, measured pace, warm baritone, zero hype): "
)


def synthesize(api_key: str, text: str, out_wav: Path) -> None:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": STYLE_PROMPT + text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}
            },
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
    pcm = base64.b64decode(part["data"])
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm)
    print(f"Saved {out_wav} ({len(pcm) / (24000 * 2):.2f}s)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audition", action="store_true")
    args = parser.parse_args()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        sys.exit("Error: set GEMINI_API_KEY first.")
    if args.audition:
        line = "Plug into any USB-C PD port. Instant lab power, right on your desk. Hit a fault? The hardware e-fuse cuts power in point-four milliseconds."
        synthesize(api_key, line, OUT_AUDITION)
    else:
        for fname, line in SHOT_LINES:
            synthesize(api_key, line, OUT_AUDIO_DIR / fname)


if __name__ == "__main__":
    main()
