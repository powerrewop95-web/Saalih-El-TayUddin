#!/usr/bin/env python3
"""Text-to-speech with Google AI Studio (Gemini TTS), with a chosen dialect.

Usage:
    python3 tts.py --dialect sudanese "السلام عليكم، كيف حالكم؟"
    python3 tts.py --dialect egyptian --rewrite "أهلاً بكم في البرنامج"
    python3 tts.py --dialect american "Hello and welcome!" -o hello.wav
    python3 tts.py --list

The API key is read from GEMINI_API_KEY. When the key is stored as a network
secret on the environment instead, the proxy adds it to each request.
Standard library only.
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import wave

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TTS_MODEL = "gemini-2.5-flash-preview-tts"
TEXT_MODEL = "gemini-2.5-flash"

# dialect -> (speaking instruction, dialect name for rewriting, default voice)
DIALECTS = {
    "sudanese": ("Read the following in a natural Sudanese Arabic accent and dialect, "
                 "like a native speaker from Khartoum, warm and calm:",
                 "Sudanese Arabic (Khartoum)", "Charon"),
    "egyptian": ("Read the following in a natural Egyptian Arabic accent and dialect, "
                 "like a native speaker from Cairo, lively and friendly:",
                 "Egyptian Arabic (Cairo)", "Puck"),
    "saudi":    ("Read the following in a natural Saudi (Najdi) Arabic accent:",
                 "Saudi Arabic (Najdi)", "Orus"),
    "gulf":     ("Read the following in a natural Gulf Arabic (Emirati) accent:",
                 "Gulf Arabic (Emirati)", "Orus"),
    "levantine":("Read the following in a natural Levantine Arabic (Syrian/Lebanese) accent:",
                 "Levantine Arabic", "Aoede"),
    "moroccan": ("Read the following in a natural Moroccan Darija accent:",
                 "Moroccan Darija", "Fenrir"),
    "msa":      ("Read the following in clear Modern Standard Arabic (Fusha), "
                 "like a news anchor:",
                 "Modern Standard Arabic", "Kore"),
    "american": ("Read the following in a natural General American English accent:",
                 "American English", "Kore"),
    "british":  ("Read the following in a natural British English (RP) accent:",
                 "British English", "Algieba"),
}

# Arabic aliases so the dialect can be given in Arabic too
ALIASES = {
    "سوداني": "sudanese", "سودانية": "sudanese",
    "مصري": "egyptian", "مصرية": "egyptian",
    "سعودي": "saudi", "سعودية": "saudi",
    "خليجي": "gulf", "خليجية": "gulf",
    "شامي": "levantine", "شامية": "levantine",
    "مغربي": "moroccan", "مغربية": "moroccan",
    "فصحى": "msa",
    "امريكي": "american", "أمريكي": "american", "امريكية": "american", "أمريكية": "american",
    "بريطاني": "british", "بريطانية": "british",
}


def call(model, body):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "placeholder"
    req = urllib.request.Request(
        API.format(model=model),
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error {e.code}: {e.read().decode(errors='replace')[:800]}")


def rewrite(text, dialect_name):
    """Rewrite the text into the target dialect before speaking it."""
    prompt = (f"Rewrite the following text in {dialect_name}, as a native speaker would "
              f"naturally say it. Keep the meaning. Output only the rewritten text.\n\n{text}")
    resp = call(TEXT_MODEL, {"contents": [{"parts": [{"text": prompt}]}]})
    return resp["candidates"][0]["content"]["parts"][0]["text"].strip()


def synthesize(text, instruction, voice, model):
    body = {
        "contents": [{"parts": [{"text": f"{instruction}\n\n{text}"}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    resp = call(model, body)
    try:
        part = resp["candidates"][0]["content"]["parts"][0]["inlineData"]
    except (KeyError, IndexError):
        sys.exit("No audio in the response: " + json.dumps(resp, ensure_ascii=False)[:800])
    return base64.b64decode(part["data"])  # 16-bit PCM, mono, 24 kHz


def main():
    p = argparse.ArgumentParser(description="Gemini TTS with dialect control")
    p.add_argument("text", nargs="?", help="text to speak (or use --file)")
    p.add_argument("-d", "--dialect", default="msa", help="e.g. sudanese, egyptian, american, سوداني")
    p.add_argument("-f", "--file", help="read the text from a file")
    p.add_argument("-o", "--out", default="output.wav", help="output WAV file")
    p.add_argument("-v", "--voice", help="override the voice (Kore, Puck, Charon, Aoede, ...)")
    p.add_argument("--style", help="extra style note, e.g. 'slowly and happily'")
    p.add_argument("--rewrite", action="store_true",
                   help="first rewrite the text into the dialect, then speak it")
    p.add_argument("--model", default=TTS_MODEL)
    p.add_argument("--list", action="store_true", help="list dialects")
    a = p.parse_args()

    if a.list:
        for k, (_, name, voice) in DIALECTS.items():
            print(f"{k:10} {name:30} voice={voice}")
        return

    text = open(a.file, encoding="utf-8").read() if a.file else a.text
    if not text:
        p.error("give the text or --file")

    key = ALIASES.get(a.dialect.strip(), a.dialect.strip().lower())
    if key in DIALECTS:
        instruction, name, voice = DIALECTS[key]
    else:  # free-form dialect description
        instruction = f"Read the following in a natural {a.dialect} accent and dialect:"
        name, voice = a.dialect, "Kore"
    if a.style:
        instruction = instruction.rstrip(":") + f", {a.style}:"

    if a.rewrite:
        text = rewrite(text, name)
        print("Rewritten text:", text)

    pcm = synthesize(text, instruction, a.voice or voice, a.model)
    with wave.open(a.out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(pcm)
    print(f"Saved {a.out} ({len(pcm) / 48000:.1f} s)")


if __name__ == "__main__":
    main()
