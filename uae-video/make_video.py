"""Render '10 Things You Didn't Know About the UAE' as a vertical MP4.
Usage: python3 make_video.py  -> writes uae_10_facts.mp4 next to this script."""
import math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
INTRO, FACT, OUTRO = 4.0, 7.0, 4.5

FACTS = [
    ("Falcons get passports",
     "The UAE issues passports for falcons so they can travel with their owners. Abu Dhabi even runs a dedicated falcon hospital."),
    ("Robots ride the camels",
     "Camel races use remote-controlled robot jockeys, after child jockeys were banned in the early 2000s."),
    ("The police drive supercars",
     "Dubai Police have patrolled in a Lamborghini and a Bugatti Veyron, mostly around tourist hotspots."),
    ("They reached Mars",
     "In 2021 the UAE's Hope probe entered orbit around Mars: the first interplanetary mission by an Arab country."),
    ("It started with six emirates",
     "The UAE was founded on 2 December 1971 with six emirates. Ras Al Khaimah joined in February 1972, making seven."),
    ("Emiratis are a small minority",
     "Roughly 9 in 10 residents are foreign nationals. Emirati citizens make up only about 11% of the population."),
    ("Pearls came before oil",
     "Before oil, pearl diving drove the economy. Cheap Japanese cultured pearls in the 1930s helped collapse the trade."),
    ("They try to make it rain",
     "The UAE runs a cloud-seeding programme, flying planes into clouds to coax out extra rainfall."),
    ("The weekend moved",
     "In 2022 the UAE switched its weekend from Friday–Saturday to Saturday–Sunday."),
    ("A record-breaking zipline",
     "Jebel Jais in Ras Al Khaimah set a Guinness World Record in 2018 for the world's longest zipline: about 2.8 km."),
]
TOTAL = INTRO + FACT * len(FACTS) + OUTRO

FD = "/usr/share/fonts/opentype/inter/"
def font(name, size): return ImageFont.truetype(FD + name, size)
F_NUM = font("InterDisplay-Bold.otf", 380)
F_HEAD = font("InterDisplay-Bold.otf", 92)
F_BODY = font("Inter-Regular.otf", 52)
F_SMALL = font("Inter-SemiBold.otf", 34)
F_BIG = font("InterDisplay-Bold.otf", 340)
F_UAE = font("InterDisplay-Bold.otf", 210)
F_MID = font("InterDisplay-Bold.otf", 96)

RED, GREEN, WHITE, BLACK = (206, 17, 38), (0, 115, 47), (255, 255, 255), (0, 0, 0)
SAND, LIGHT = (232, 190, 120), (205, 205, 210)

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if f.getlength(trial) <= maxw: cur = trial
        else: lines.append(cur); cur = w
    return lines + [cur]

# --- static background: gradient sky ---
yy = np.linspace(0, 1, H)[:, None]
top, bot = np.array([12, 14, 24]), np.array([48, 30, 22])
grad = np.broadcast_to((top + (bot - top) * yy ** 1.4).reshape(H, 1, 3), (H, W, 3))
BG = Image.fromarray(grad.astype(np.uint8))

def dunes(d, t):
    layers = [(1500, 60, 0.9, 6, (92, 62, 38)), (1620, 50, 1.3, 11, (124, 84, 48)), (1740, 40, 1.8, 18, (160, 112, 64))]
    for base, amp, freq, speed, col in layers:
        pts = [(x, base + amp * math.sin(freq * x / 180 + t * speed / 60) + 0.5 * amp * math.sin(freq * x / 77 + 1.3))
               for x in range(0, W + 20, 20)]
        d.polygon(pts + [(W, H), (0, H)], fill=col)

def chrome(d, idx):
    d.rectangle([0, 0, 28, H], fill=RED)                     # flag hoist
    for i, c in enumerate((GREEN, WHITE, BLACK)):           # flag bars, top
        d.rectangle([28, i * 12, W, i * 12 + 12], fill=c)
    d.text((80, 90), "10 THINGS YOU DIDN'T KNOW ABOUT THE UAE", font=F_SMALL, fill=SAND)
    n = len(FACTS)
    for i in range(n):                                       # progress dots
        x = 80 + i * 92
        filled = idx is not None and i <= idx
        d.rounded_rectangle([x, 150, x + 76, 160], 5, fill=SAND if filled else (70, 64, 60))

def centered(d, y, text, f, fill, alpha_img=None):
    w = f.getlength(text); d.text(((W - w) / 2, y), text, font=f, fill=fill)

def frame(t):
    img = BG.copy(); d = ImageDraw.Draw(img, "RGBA")
    dunes(d, t)
    if t < INTRO:
        lt = t; out = ease((lt - (INTRO - 0.5)) / 0.5)
        a = int(255 * ease(lt / 0.6) * (1 - out))
        chrome(d, None)
        y0 = 380 + 80 * (1 - ease(lt / 0.8)) - 200 * out
        centered(d, y0, "10", F_BIG, SAND + (a,))
        a2 = int(255 * ease((lt - 0.5) / 0.6) * (1 - out))
        for i, line in enumerate(["things most people", "don't know about"]):
            centered(d, y0 + 400 + i * 115, line, F_MID, WHITE + (a2,))
        a3 = int(255 * ease((lt - 1.0) / 0.6) * (1 - out))
        uw = F_UAE.getlength("the UAE"); ux = (W - uw) / 2; uy = y0 + 650
        d.text((ux, uy), "the UAE", font=F_UAE, fill=WHITE + (a3,))
        bw = uw * ease((lt - 1.4) / 0.7)
        for i, c in enumerate((GREEN, WHITE, BLACK)):
            d.rectangle([ux, uy + 270 + i * 16, ux + bw, uy + 282 + i * 16], fill=c + (a3,))
        d.rectangle([ux - 30, uy + 270, ux - 14, uy + 314], fill=RED + (a3,)) if bw > 0 else None
        return img
    if t >= INTRO + FACT * len(FACTS):
        lt = t - INTRO - FACT * len(FACTS)
        chrome(d, len(FACTS) - 1)
        a = int(255 * ease(lt / 0.7)); a2 = int(255 * ease((lt - 0.8) / 0.7))
        y = 700 + 60 * (1 - ease(lt / 0.8))
        centered(d, y, "Which one", F_MID, WHITE + (a,))
        centered(d, y + 115, "surprised you?", F_MID, WHITE + (a,))
        centered(d, y + 290, "Tell me in the comments", F_BODY, SAND + (a2,))
        centered(d, y + 370, "and follow for more", F_BODY, LIGHT + (a2,))
        fade = ease((lt - (OUTRO - 0.8)) / 0.8)
        if fade > 0: d.rectangle([0, 0, W, H], fill=(0, 0, 0, int(255 * fade)))
        return img
    idx = int((t - INTRO) // FACT); lt = t - INTRO - idx * FACT
    head, body = FACTS[idx]
    chrome(d, idx)
    out = ease((lt - (FACT - 0.45)) / 0.45)
    dy = -120 * out
    # number
    an = int(255 * ease(lt / 0.5) * (1 - out))
    nx = 80 - 60 * (1 - ease(lt / 0.6))
    d.text((nx, 260 + dy), f"{idx + 1:02d}", font=F_NUM, fill=SAND + (an,))
    for i, c in enumerate((GREEN, WHITE, BLACK)):
        bw = 300 * ease((lt - 0.2) / 0.6)
        d.rectangle([90, 700 + dy + i * 14, 90 + bw, 710 + dy + i * 14], fill=c + (an,))
    # headline
    ah = int(255 * ease((lt - 0.35) / 0.5) * (1 - out))
    y = 780 + 40 * (1 - ease((lt - 0.35) / 0.6)) + dy
    for line in wrap(head, F_HEAD, W - 170):
        d.text((88, y), line, font=F_HEAD, fill=WHITE + (ah,)); y += 108
    # body
    ab = int(255 * ease((lt - 0.9) / 0.6) * (1 - out))
    y += 40 + 30 * (1 - ease((lt - 0.9) / 0.6))
    for line in wrap(body, F_BODY, W - 170):
        d.text((90, y), line, font=F_BODY, fill=LIGHT + (ab,)); y += 74
    return img

# --- music: soft synth pad + pluck arpeggio + whooshes at transitions ---
def music(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr
    out = np.zeros(n)
    bpm = 96; beat = 60 / bpm; bar = beat * 4
    def hz(m): return 440 * 2 ** ((m - 69) / 12)
    chords = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]]  # Am F G E
    nb = int(TOTAL / bar) + 1
    for b in range(nb):
        s = int(b * bar * sr); e = min(n, int((b + 1) * bar * sr) + int(0.3 * sr))
        if s >= n: break
        seg = tt[s:e] - tt[s]
        env = np.minimum(1, seg / 0.4) * np.exp(-seg / 3.5)
        for m in chords[b % 4]:
            f = hz(m)
            out[s:e] += 0.05 * env * (np.sin(2 * np.pi * f * seg) + 0.3 * np.sin(2 * np.pi * 2.005 * f * seg))
        out[s:e] += 0.07 * env * np.sin(2 * np.pi * hz(chords[b % 4][0] - 12) * seg)
        arp = chords[b % 4] + [chords[b % 4][1] + 12]
        for k in range(8):
            ps = s + int(k * beat / 2 * sr); pe = min(n, ps + int(0.5 * sr))
            if ps >= n: break
            pseg = tt[ps:pe] - tt[ps]
            out[ps:pe] += 0.04 * np.exp(-pseg / 0.12) * np.sin(2 * np.pi * hz(arp[k % 4] + 12) * pseg)
        for k in range(4):  # soft kick
            ks = s + int(k * beat * sr); ke = min(n, ks + int(0.25 * sr))
            if ks >= n or b < 1: continue
            kseg = tt[ks:ke] - tt[ks]
            out[ks:ke] += 0.12 * np.exp(-kseg / 0.08) * np.sin(2 * np.pi * (50 + 90 * np.exp(-kseg / 0.03)) * kseg)
    rng = np.random.default_rng(1)
    marks = [INTRO + i * FACT for i in range(len(FACTS) + 1)]
    for m in marks:
        s = int((m - 0.45) * sr); e = min(n, s + int(0.8 * sr)); L = e - s
        noise = np.convolve(rng.standard_normal(L), np.ones(30) / 30, "same")
        env = np.sin(np.pi * np.linspace(0, 1, L)) ** 2
        out[s:e] += 0.18 * noise * env
    out *= np.minimum(1, tt / 1.0) * np.minimum(1, (TOTAL - tt) / 1.5)
    out = np.tanh(out * 1.6) / np.tanh(1.6) * 0.8
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:  # preview stills: python3 make_video.py 2.0 9.0 ...
        for s in sys.argv[1:]: frame(float(s)).save(os.path.join(HERE, f"preview_{s}.png"))
        sys.exit()
    wav = os.path.join(HERE, "music.wav"); music(wav)
    mp4 = os.path.join(HERE, "uae_10_facts.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4],
                         stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)):
        p.stdin.write(frame(i / FPS).convert("RGB").tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("wrote", mp4, f"{TOTAL:.1f}s")
