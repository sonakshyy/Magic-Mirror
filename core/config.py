"""
core/config.py — Centralised configuration loaded from .env
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Base paths ──────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
MUSIC_DIR  = ASSETS_DIR / "music"
IMAGES_DIR = BASE_DIR / "assets" / "images"

# ── TTS: edge-tts — Microsoft Neural voices, no API key needed ───────────────
# edge-tts works anonymously over HTTPS; no credentials required.

# ── Groq LLM ─────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "llama3-70b-8192")

# ── Weather ──────────────────────────────────────────────────────────────────
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
WEATHER_CITY        = os.getenv("WEATHER_CITY", "Delhi")
WEATHER_UNITS       = os.getenv("WEATHER_UNITS", "metric")

# ── News ─────────────────────────────────────────────────────────────────────
NEWS_API_KEY    = os.getenv("NEWS_API_KEY", "")
NEWS_COUNTRY    = os.getenv("NEWS_COUNTRY", "in")
NEWS_MAX_ITEMS  = int(os.getenv("NEWS_MAX_ITEMS", "5"))

# ── Voice / STT engine ───────────────────────────────────────────────────────
STT_LANGUAGE_HINTS = ["hi-IN", "en-IN"]
LISTEN_TIMEOUT     = int(os.getenv("LISTEN_TIMEOUT", "8"))
PHRASE_LIMIT       = int(os.getenv("PHRASE_LIMIT", "15"))

# ── STT noise-robustness tuning (all overridable via .env) ───────────────────
STT_ENERGY_THRESHOLD     = int(os.getenv("STT_ENERGY_THRESHOLD", "400"))
STT_CALIBRATION_DURATION = float(os.getenv("STT_CALIBRATION_DURATION", "2.0"))
STT_DYNAMIC_DAMPING      = float(os.getenv("STT_DYNAMIC_DAMPING", "0.3"))
STT_DYNAMIC_RATIO        = float(os.getenv("STT_DYNAMIC_RATIO", "1.8"))
STT_PAUSE_THRESHOLD      = float(os.getenv("STT_PAUSE_THRESHOLD", "1.0"))
STT_MIN_TOKENS           = int(os.getenv("STT_MIN_TOKENS", "2"))

# ── Edge-TTS voice map ────────────────────────────────────────────────────────
# Maps persona key -> lang code -> Microsoft Neural voice name.
VOICES = {
    "smarty": {
        "en": "en-CA-LiamNeural",
        "hi": "hi-IN-MadhurNeural",
    },
    "sweety": {
        "en": "en-CA-ClaraNeural",
        "hi": "hi-IN-SwaraNeural",
    },
}

# ── Edge-TTS prosody — rate and pitch per voice ───────────────────────────────
# rate:  "+N%" speeds up delivery, "-N%" slows it down.
#        Faster speech reduces MP3 duration, cutting synthesis + playback time.
# pitch: "+NHz" raises the voice, "-NHz" lowers it.
#
# Smarty: brisk, confident, slightly lower pitch — cool and logical.
# Sweety: lively, expressive, slightly raised pitch — warm and girly.
#
# All four values are overridable from .env (RATE_SMARTY_EN etc.).
VOICE_PROSODY: dict[str, tuple[str, str]] = {
    "en-CA-LiamNeural":   (os.getenv("RATE_SMARTY_EN", "+18%"), os.getenv("PITCH_SMARTY_EN", "-3Hz")),
    "hi-IN-MadhurNeural": (os.getenv("RATE_SMARTY_HI", "+18%"), os.getenv("PITCH_SMARTY_HI", "-3Hz")),
    "en-CA-ClaraNeural":  (os.getenv("RATE_SWEETY_EN", "+20%"), os.getenv("PITCH_SWEETY_EN", "+6Hz")),
    "hi-IN-SwaraNeural":  (os.getenv("RATE_SWEETY_HI", "+20%"), os.getenv("PITCH_SWEETY_HI", "+5Hz")),
}

# ── Wake-word triggers ────────────────────────────────────────────────────────
#
# Latin variants  — matched after en-IN STT (primary path).
# Devanagari variants — matched after transliteration safety net on hi-IN path.
#
# NEW "I am Smarty / I am Sweety" personality wake phrases
# cover the casual self-intro style: "Heyy I am Smarty" and its Hindi/Hinglish
# equivalents ("Heyy main Smarty hoon"). These are all handled by the
# exact-match pass in fuzzy_wake_match() — no changes to intent_classifier.py
# are required.
WAKE_TRIGGERS = {
    "smarty": [
        # ── Standard Latin greetings ──────────────────────────────────────────
        "hello smarty", "hey smarty", "hi smarty",
        "helo smarty",  "aye smarty",  "smarty",

        # ── NEW: "I am Smarty" style — cool, self-intro tone ─────────────────
        "heyy i am smarty", "hey i am smarty",  "heyyy i am smarty",
        "heyy im smarty",   "hey im smarty",    "i am smarty",

        # Hinglish "main smarty hoon" variants
        "heyy main smarty hoon", "hey main smarty hoon",
        "main smarty hoon",      "main smarty",
        "aye main smarty hoon",

        # ── Devanagari (hi-IN fallback) ───────────────────────────────────────
        "हेलो स्मार्टी", "हेय स्मार्टी", "हाय स्मार्टी", "स्मार्टी",
        "हेय मैं स्मार्टी हूँ", "मैं स्मार्टी हूँ", "मैं स्मार्टी",
    ],

    "sweety": [
        # ── Standard Latin greetings ──────────────────────────────────────────
        "hello sweety", "hey sweety", "hi sweety",
        "helo sweety",  "aye sweety",  "sweety", "hello sweeety",

        # ── NEW: "I am Sweety" style — cute, girly self-intro tone ───────────
        "heyy i am sweety", "hey i am sweety",  "heyyy i am sweety",
        "heyy im sweety",   "hey im sweety",    "i am sweety",

        # Hinglish "main sweety hoon" variants
        "heyy main sweety hoon", "hey main sweety hoon",
        "main sweety hoon",      "main sweety",
        "aye main sweety hoon",

        # ── Devanagari (hi-IN fallback) ───────────────────────────────────────
        "हेलो स्वीटी", "हेय स्वीटी", "हाय स्वीटी", "स्वीटी", "स्वीटि",
        "हेय मैं स्वीटी हूँ", "मैं स्वीटी हूँ", "मैं स्वीटी",
    ],
}

# ── Modes ─────────────────────────────────────────────────────────────────────
class Mode:
    IDLE      = "IDLE"
    NORMAL    = "NORMAL"
    GAME      = "GAME"
    PHOTO     = "PHOTO"
    INVISIBLE = "INVISIBLE"
    FUTURE    = "FUTURE"

# ── Intent labels ─────────────────────────────────────────────────────────────
class Intent:
    WAKE    = "WAKE"
    GENERAL = "GENERAL"
    REALTIME= "REALTIME"
    COMMAND = "COMMAND"
    EXIT    = "EXIT"

# ── UI ────────────────────────────────────────────────────────────────────────
WINDOW_TITLE  = "Smart Mirror"
FONT_FAMILY   = "Helvetica Neue"
BG_COLOR      = "#000000"
FG_COLOR      = "#FFFFFF"
ACCENT_COLOR  = "#888888"
HIGHLIGHT     = "#CCCCCC"
TRANSITION_MS = 400

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ── Photobooth camera ────────────────────────────────────────────────────────
# -1  → auto-detect USB webcam (default; see photobooth.py:_resolve_camera_index)
#  0+ → explicit cv2 index override
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "-1"))
