import os, time, json, asyncio, requests, edge_tts
from gtts import gTTS
import numpy as np
from scipy.io.wavfile import write as write_wav
from google import genai
from moviepy.editor import AudioFileClip

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]
MODE = os.environ.get("VIDEO_MODE", "short")

is_short = (MODE == "short")
word_target = "115 words (strictly 42 to 47 seconds)" if is_short else "850 words (around 5.5 minutes)"
extra_tag = " #Shorts" if is_short else ""
past_lines = [l.strip() for l in open("history.txt", encoding="utf-8").readlines() if l.strip()] if os.path.exists("history.txt") else []
past_topics = "\n".join(past_lines[-30:])

pillars = [
    "UNEXPLAINED TRUE MYSTERY OR DECLASSIFIED HISTORICAL EVENT (a real bizarre event, ghost ship, lost expedition, or unexplained space/radio signal)",
    "EXTREME 'WHAT IF' SURVIVAL OR SPACE NIGHTMARE (a mind-bending scientific survival countdown like falling into a black hole, Earth stopping for 5 seconds, or Mariana Trench pressure)",
    "50-SECOND GENIUS HEIST, IMPOSSIBLE PRISON ESCAPE OR VANISHING ACT (a real-life daring heist, Alcatraz escape, or unsolved disappearance)"
]
chosen_pillar = pillars[len(past_lines) % len(pillars)]

client = genai.Client(api_key=GEMINI_API_KEY)
prompt = f"""You are a viral thriller storyteller for The Unseen Archive. Your ONLY goal is to make viewers completely hooked so they NEVER swipe away, rewatch twice, and flood the comments.
MANDATORY GENRE: {chosen_pillar}
Invent ONE gripping, shocking true story or mind-bending scenario (never repeat anything from: {past_topics}).

STRICT ANTI-SWIPE RETENTION RULES FOR "script":
1. FIRST SENTENCE (0-2.5 SECONDS): Drop the viewer straight into the most terrifying or shocking moment with an exact year, number, or forbidden detail. NEVER start with "Did you know", "Have you ever", or "In today's video".
2. SECOND 10 OPEN LOOP: Tease the darkest twist ("...but what investigators discovered inside the locked vault three days later made no sense.") so viewers stay glued.
3. FINAL TWIST + SEAMLESS LOOP: Reveal a jaw-dropping twist in the last 6 seconds, ending with a 5-word phrase that flows grammatically right back into the first word of the script when the Short loops!
4. Length: {word_target}. Ultra-punchy 5-to-8 word sentences. NO headings, NO brackets, NO emojis.

Return ONLY valid JSON with these exact keys:
- "title": high-CTR curiosity gap title under 52 characters (do NOT include #Shorts)
- "top_badge": 2 to 3 ALL-CAPS words for top red alert bar (e.g. "DECLASSIFIED FILE", "WHAT-IF NIGHTMARE", "UNSOLVED MYSTERY")
- "thumb_text": punchy 3 to 4 word thumbnail hook in ALL CAPS (e.g. "THE LOCKED VAULT")
- "description": gripping YouTube description with mystery/history/what-if hashtags
- "tags": list of 10 viral mystery, what-if, history & true-story SEO tags
- "video_keywords": list of 14 dark, moody, high-drama 2-word Pixabay video queries (e.g. "dark forest", "deep space", "ocean storm", "clock ticking", "shadow silhouette", "foggy night", "prison bars", "vault safe", "submarine underwater", "planet earth", "radar screen", "fire sparks", "abandoned hospital", "lightning storm")
- "script": spoken US English thriller script following all rules above."""

pkg = None
for m in client.models.list():
    if "gemini" in m.name and "flash" in m.name and "image" not in m.name and "audio" not in m.name:
        try:
            raw = client.models.generate_content(model=m.name, contents=prompt).text
            pkg = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
            break
        except Exception:
            continue

if not pkg:
    raise RuntimeError("Gemini busy; will retry next scheduled run.")

final_title = (pkg.get("title", "The Unseen Archive") + extra_tag)[:95]
meta_out = dict(
    title=final_title,
    top_badge=pkg.get("top_badge", "DECLASSIFIED FILE"),
    description=pkg.get("description", ""),
    tags=pkg.get("tags", []),
    mode=MODE,
    script=pkg.get("script", ""),
    thumb_text=pkg.get("thumb_text", "THE UNSEEN TRUTH")
)
json.dump(meta_out, open("video_meta.json", "w", encoding="utf-8"))

async def try_edge_tts(script_text, voice_name):
    communicate = edge_tts.Communicate(script_text, voice_name, rate="+5%")
    with open("voice.mp3", "wb") as f:
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                f.write(chunk.get("data"))

script_text = pkg.get("script", "")
audio_ok = False
for v_name in ["en-US-ChristopherNeural", "en-US-AndrewNeural", "en-US-GuyNeural"]:
    for attempt in range(2):
        try:
            asyncio.run(try_edge_tts(script_text, v_name))
            if os.path.exists("voice.mp3") and os.path.getsize("voice.mp3") > 10000:
                print(f"1. Generated thriller voiceover with {v_name}", flush=True)
                audio_ok = True
                break
        except Exception:
            time.sleep(3)
    if audio_ok:
        break

if not audio_ok:
    gTTS(text=script_text, lang="en", tld="us").save("voice.mp3")

va = AudioFileClip("voice.mp3")
target_duration = min(va.duration, 50.0) if is_short else va.duration
va.close()

# Eerie Dark Choir Pad + Heartbeat Sub-Bass + Rising Tension Riser (22% Audible Mix)
def generate_thriller_bgm(duration_sec, filename="bgm_ready.wav"):
    sr = 22050
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    # Dark minor eerie pad (A1 + E2 + F2 + C3)
    pad = (
        0.45 * np.sin(2 * np.pi * 55.0 * t) +
        0.35 * np.sin(2 * np.pi * 82.41 * t) +
        0.25 * np.sin(2 * np.pi * 87.31 * t) +
        0.20 * np.sin(2 * np.pi * 130.81 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * t))
    )
    # Heartbeat pulse accelerating slightly toward climax
    beat_len = 0.72
    hb = np.zeros_like(t)
    for start in np.arange(0, duration_sec, beat_len):
        mask = (t >= start) & (t < start + beat_len)
        lt = t[mask] - start
        lub = np.exp(-lt * 15.0) * np.sin(2 * np.pi * 46.0 * lt)
        dub_m = lt >= 0.21
        dub = np.zeros_like(lt)
        dub[dub_m] = 0.8 * np.exp(-(lt[dub_m] - 0.21) * 17.0) * np.sin(2 * np.pi * 42.0 * (lt[dub_m] - 0.21))
        hb[mask] = lub + dub
    # Subtle rising tension sweep in the final 6 seconds before twist
    riser = np.zeros_like(t)
    r_mask = t >= max(0.0, duration_sec - 6.0)
    rt = t[r_mask] - max(0.0, duration_sec - 6.0)
    riser[r_mask] = 0.35 * (rt / 6.0) * np.sin(2 * np.pi * (110.0 + 180.0 * (rt / 6.0)) * rt)

    wave = pad + hb + riser
    peak = np.max(np.abs(wave)) or 1.0
    write_wav(filename, sr, np.int16((wave / peak) * 0.22 * 32767))

generate_thriller_bgm(target_duration)

# Download 22+ Ultra-Fast 2.0-Second Visual Cuts (Zero Viewer Boredom)
total_vid_time, clip_count = 0.0, 0
vid_api = "/".join(["https:/", "pixabay.com", "api", "videos"]) + "/"
keywords = pkg.get("video_keywords", []) + ["dark forest", "deep space", "ocean storm", "clock ticking", "shadow silhouette", "foggy night", "lightning storm"]
cut_limit = 2.0 if is_short else 5.5

for kw in keywords:
    if total_vid_time >= target_duration + 6.0:
        break
    try:
        res = requests.get(vid_api, params=dict(key=PIXABAY_API_KEY, q=kw, per_page=4), timeout=15).json()
        for v in res.get("hits", []):
            if total_vid_time >= target_duration + 6.0:
                break
            vids = v.get("videos", {})
            v_url = vids.get("medium", {}).get("url") or vids.get("small", {}).get("url")
            if not v_url:
                continue
            v_file = f"clip_{clip_count}.mp4"
            with open(v_file, "wb") as f:
                f.write(requests.get(v_url, timeout=20).content)
            total_vid_time += min(float(v.get("duration", 3.0)), cut_limit)
            clip_count += 1
    except Exception:
        continue
print(f"2. Downloaded {clip_count} rapid 2.0s thriller clips!", flush=True)
