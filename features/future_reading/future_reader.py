"""
features/future_reading/future_reader.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Sheesha ki Nazar — Future Reading + Mirror Compliment

Flow:
  1. Mirror asks for birthdate (din + mahina)
  2. User says e.g. "15 March" or "pandra teen"
  3. Mirror asks for favourite color
  4. User says e.g. "red" / "laal" / "blue"
  5. Mirror speaks:
       • a Past line  (from corpus)
       • a Present line (from corpus)
       • a Future line  (from corpus)
       • a personalised mirror compliment based on color + birth-month
  pipeline.future.handle_input(text, lang)  is called each turn.
  pipeline.future.start(lang)               resets and starts.
"""
from __future__ import annotations

import logging
import random
import re

from core.event_bus import bus

logger = logging.getLogger(__name__)

# ── Corpus ────────────────────────────────────────────────────────────────────
_PAST: list[str] = []
_PRESENT: list[str] = []
_FUTURE: list[str] = []

try:
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    import features.Future_reading as _fr
    _PAST    = getattr(_fr, "PAST_LINES",    [])
    _PRESENT = getattr(_fr, "PRESENT_LINES", [])
    _FUTURE  = getattr(_fr, "FUTURE_LINES",  [])
except Exception as _e:
    logger.warning("Could not import Future_reading corpus: %s", _e)

# ── Month name → number ───────────────────────────────────────────────────────
_MONTH_MAP: dict[str, int] = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6,
    "july": 7, "jul": 7, "august": 8, "aug": 8, "september": 9, "sep": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
    "janvari": 1, "febarwari": 2, "maarach": 3, "aprel": 4, "mei": 5,
    "jun": 6, "julai": 7, "agast": 8, "sitambar": 9, "aktoobar": 10,
    "navambar": 11, "disambar": 12,
}

_HINDI_NUM: dict[str, int] = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5,
    "chhe": 6, "chhah": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandra": 15, "pandrah": 15, "solah": 16, "solha": 16,
    "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20,
    "ikkis": 21, "baais": 22, "teis": 23, "chaubees": 24, "pachis": 25,
    "chabbis": 26, "sattais": 27, "atthais": 28, "untees": 29,
    "tees": 30, "ikatees": 31,
}

# ── Color → (trait, compliment) ───────────────────────────────────────────────
_COLOR_DATA: dict[str, tuple[str, str]] = {
    "red":      ("passionate aur bold",
                 "Tere andar ek natural leader chhupa hai — log tujhpe rely karte hain bina bole."),
    "laal":     ("passionate aur bold",
                 "Tere andar ek natural leader chhupa hai — log tujhpe rely karte hain bina bole."),
    "blue":     ("calm aur trustworthy",
                 "Tera dil sachcha hai — log tujhpe aankhein band karke trust karte hain, aur woh sahi karte hain."),
    "neela":    ("calm aur trustworthy",
                 "Tera dil sachcha hai — log tujhpe aankhein band karke trust karte hain, aur woh sahi karte hain."),
    "green":    ("balanced aur creative",
                 "Teri soch fresh rehti hai — tū problems ko aise angle se dekhta hai jo auron ko nahi dikhta."),
    "hara":     ("balanced aur creative",
                 "Teri soch fresh rehti hai — tū problems ko aise angle se dekhta hai jo auron ko nahi dikhta."),
    "yellow":   ("optimistic aur cheerful",
                 "Teri presence se room roshan hota hai — log seriously tere aane ka wait karte hain."),
    "peela":    ("optimistic aur cheerful",
                 "Teri presence se room roshan hota hai — log seriously tere aane ka wait karte hain."),
    "purple":   ("mysterious aur artistic",
                 "Tujhme ek unique depth hai — tū ek painting hai jo samjhne ke liye baar baar dekhna padta hai."),
    "baingani": ("mysterious aur artistic",
                 "Tujhme ek unique depth hai — tū ek painting hai jo samjhne ke liye baar baar dekhna padta hai."),
    "pink":     ("warm aur compassionate",
                 "Teri caring nature teri sabse badi superpower hai — log tere saath genuinely safe feel karte hain."),
    "gulabi":   ("warm aur compassionate",
                 "Teri caring nature teri sabse badi superpower hai — log tere saath genuinely safe feel karte hain."),
    "orange":   ("energetic aur daring",
                 "Teri energy contagious hai — tū room mein aa jaye toh atmosphere hi badal jaata hai."),
    "narangi":  ("energetic aur daring",
                 "Teri energy contagious hai — tū room mein aa jaye toh atmosphere hi badal jaata hai."),
    "black":    ("strong aur magnetic",
                 "Teri personality naturally magnetic hai — log tujhse attract hote hain bina wajah jaane."),
    "kaala":    ("strong aur magnetic",
                 "Teri personality naturally magnetic hai — log tujhse attract hote hain bina wajah jaane."),
    "white":    ("pure aur peaceful",
                 "Teri aura peaceful hai — tujhse milke log automatically better feel karte hain. Yeh gift bahut kam logon ke paas hoti hai."),
    "safed":    ("pure aur peaceful",
                 "Teri aura peaceful hai — tujhse milke log automatically better feel karte hain. Yeh gift bahut kam logon ke paas hoti hai."),
    "grey":     ("wise aur grounded",
                 "Tū hype mein nahi aata, apne dimag se soochta hai — yeh real maturity hai."),
    "gray":     ("wise aur grounded",
                 "Tū hype mein nahi aata, apne dimag se soochta hai — yeh real maturity hai."),
    "brown":    ("reliable aur real",
                 "Log jaante hain ki tū genuine hai — koi drama nahi, bas sachchi warmth. Aur yeh rare hai."),
}
_DEFAULT_COMPLIMENT = (
    "unique aur interesting",
    "Sheesha bolta hai — tū genuinely special hai. Mirror jhooth nahi bolta."
)

# ── Birth-month vibe ──────────────────────────────────────────────────────────
_MONTH_VIBE: dict[int, str] = {
    1:  "January born log determined hote hain — ek baar thaan li toh baat khatam.",
    2:  "February born mein ek beautiful depth hoti hai — emotional intelligence off the charts.",
    3:  "March born log passionate hote hain — jo bhi karte hain, dil se karte hain.",
    4:  "April born log bold hote hain — pehla qadam uthane mein darte nahi.",
    5:  "May born log stubborn hain — lekin usi stubborness se unke sapne poore hote hain.",
    6:  "June born log charming hote hain — log inse milna chahte hain bina kisi wajah ke.",
    7:  "July born mein creativity hoti hai jo aksar chhup jaati hai — lekin jab nikle toh kamal.",
    8:  "August born log natural performers hain — spotlight inke liye bani hai.",
    9:  "September born detail-oriented hote hain — inka kaam khud bol ke dikhata hai.",
    10: "October born log balanced hote hain — inki life mein ek rhythm hota hai.",
    11: "November born intense hote hain — ya poora karte hain ya karte hi nahi.",
    12: "December born adventurous hote hain — zindagi inke liye ek grand adventure hai.",
}


# ── Parsing helpers ───────────────────────────────────────────────────────────

def _extract_day_month(text: str) -> tuple[int | None, int | None]:
    """Parse a loose date utterance → (day, month). Both can be None."""
    text = text.lower().strip()
    day, month = None, None

    # Replace Hindi number words
    for word, val in sorted(_HINDI_NUM.items(), key=lambda x: -len(x[0])):
        text = re.sub(r"\b" + re.escape(word) + r"\b", str(val), text)

    # Detect month name
    for mname, mnum in sorted(_MONTH_MAP.items(), key=lambda x: -len(x[0])):
        if mname in text:
            month = mnum
            text = text.replace(mname, " ").strip()
            break

    nums = [int(n) for n in re.findall(r"\b\d+\b", text)]

    if month is None:
        if len(nums) >= 2:
            day, month = nums[0], nums[1]
        elif len(nums) == 1:
            day = nums[0]
    else:
        if nums:
            day = nums[0]

    if day   is not None and not (1 <= day   <= 31): day   = None
    if month is not None and not (1 <= month <= 12): month = None

    return day, month


def _extract_color(text: str) -> str:
    """Return best matching color key from text."""
    t = text.lower()
    # Exact key match
    for key in _COLOR_DATA:
        if key in t:
            return key
    # First word fallback
    first = t.split()[0] if t.split() else "unique"
    return first


# ═════════════════════════════════════════════════════════════════════════════
#  FutureReader
# ═════════════════════════════════════════════════════════════════════════════

class FutureReader:
    """
    Stateful session.
    • pipeline.future.start(lang)          → reset and begin
    • pipeline.future.handle_input(text)   → feed each user utterance
    """

    _STATE_IDLE      = "idle"
    _STATE_BIRTHDATE = "waiting_birthdate"
    _STATE_COLOR     = "waiting_color"
    _STATE_DONE      = "done"

    def __init__(self, pipeline):
        self._p     = pipeline
        self._state = self._STATE_IDLE
        self._day:   int | None = None
        self._month: int | None = None
        self._color: str = "unique"

    # ── Public ───────────────────────────────────────────────────────────────

    def start(self, lang: str = "hi"):
        self._state = self._STATE_BIRTHDATE
        self._day   = None
        self._month = None
        self._color = "unique"

        self._speak(
            "Sheesha ki nazar abhi padh raha hai teri kismat... "
            "Pehle bata — tera janm kab hua? "
            "Din aur mahina bolo, jaise 'pandra march' ya 'seven july'."
        )
        bus.future_step_update.emit("birthdate", "🎂  Apna janam din batao…")

    def handle_input(self, text: str, lang: str = "hi"):
        if self._state == self._STATE_BIRTHDATE:
            self._on_birthdate(text)
        elif self._state == self._STATE_COLOR:
            self._on_color(text)
        # DONE / IDLE — ignore

    # ── Private ──────────────────────────────────────────────────────────────

    def _on_birthdate(self, text: str):
        day, month = _extract_day_month(text)

        if day is None and month is None:
            self._speak(
                "Sheesha samajh nahi paya. Ek baar phir bol — "
                "jaise 'pandra march' ya '7 july'."
            )
            return

        self._day   = day   or 1
        self._month = month or 1
        self._state = self._STATE_COLOR

        mname = self._month_name(self._month)
        self._speak(
            f"Achha — {self._day} {mname}. "
            "Sheesha note kar raha hai... "
            "Ab ek aur raaz bata — tera sabse favourite color kaunsa hai?"
        )
        bus.future_step_update.emit("color", "🎨  Apna favourite color batao…")

    def _on_color(self, text: str):
        self._color = _extract_color(text)
        self._state = self._STATE_DONE
        self._generate_reading()

    def _generate_reading(self):
        try:
            n1 = (self._day   or 1) % 9 + 1
            n2 = (self._month or 1) % 9 + 1
            n3 = ((self._day or 1) + (self._month or 1)) % 9 + 1

            if _PAST and _PRESENT and _FUTURE:
                past    = random.choice(_PAST   ).replace("{n}", str(n1))
                present = random.choice(_PRESENT).replace("{n}", str(n2))
                future  = random.choice(_FUTURE ).replace("{n}", str(n3))
            else:
                past    = f"Pichle {n1} dino mein tune sab kuch plan kar rakha tha"
                present = f"Aur abhi {n2} cheezein teri wait kar rahi hain"
                future  = f"Agle {n3} din teri zindagi mein kuch naya aane wala hai"

            _, compliment = _COLOR_DATA.get(self._color, _DEFAULT_COMPLIMENT)
            month_vibe    = _MONTH_VIBE.get(self._month, "Tera janam kuch khaas rakhta hai tujhe.")

            reading = (
                f"{past}. "
                f"{present}. "
                f"{future}. "
                f"Aur aaj sheesha ek baat kehna chahta hai — "
                f"{compliment} "
                f"{month_vibe}"
            )

            self._speak(reading)
            bus.future_step_update.emit("result", reading)
            bus.future_result_ready.emit(reading)

        except Exception as exc:
            logger.exception("FutureReader._generate_reading error: %s", exc)

    def _speak(self, text: str):
        try:
            self._p.speak(text, "hi")
        except Exception as exc:
            logger.warning("FutureReader._speak error: %s", exc)

    @staticmethod
    def _month_name(m: int) -> str:
        names = [
            "", "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December",
        ]
        return names[m] if 1 <= m <= 12 else str(m)
