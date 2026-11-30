"""
features/games/game_engine.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Bridges game.py logic (NeverHaveIEver, TruthOrDare, DissBattle, Antakshari)
with the mirror's GUI + TTS pipeline.

Key behaviours
──────────────
• All game text is spoken via the pipeline TTS in Hindi (lang="hi").
• Antakshari plays actual audio clips from assets/music/*.mpeg via pygame.
• NeverHaveIEver / TruthOrDare / DissBattle use fully random, non-repeating
  question cycles (reshuffled automatically when exhausted).
• When user says "games khelna hai" the pipeline calls the GameSelector which
  asks "Kaun sa game khelna hai?" and waits for the next utterance to select.
• Game state is held per-game-id so games resume correctly.
"""
from __future__ import annotations

import logging
import os
import random
import threading
import time

logger = logging.getLogger(__name__)

# ── Base path for music clips ─────────────────────────────────────────────────
_HERE      = os.path.dirname(os.path.abspath(__file__))          # features/games/
_REPO_ROOT = os.path.dirname(os.path.dirname(_HERE))             # project root
_MUSIC_DIR = os.path.join(_REPO_ROOT, "assets", "music")

# ── pygame audio helper ───────────────────────────────────────────────────────
_PYGAME_OK = False
try:
    import pygame
    # Try initializing pygame display-less (no video needed for audio only)
    if not pygame.get_init():
        pygame.init()
    if not pygame.mixer.get_init():
        try:
            pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=2048)
            pygame.mixer.init()
        except Exception:
            # Try with different settings if default fails
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=1024)
            except Exception:
                pass
    _PYGAME_OK = pygame.mixer.get_init() is not None and pygame.mixer.get_init() is not False
    if _PYGAME_OK:
        logger.info("pygame mixer initialized: %s", pygame.mixer.get_init())
    else:
        logger.warning("pygame mixer could not be initialized — Antakshari music disabled")
except Exception as _e:
    logger.warning("pygame not available for music: %s", _e)


def _play_music(path: str):
    """Play a music clip; blocks until finished (runs in worker thread)."""
    if not _PYGAME_OK:
        logger.info("[MUSIC] Would play: %s", path)
        return
    if not os.path.isfile(path):
        logger.warning("[MUSIC] File not found: %s", path)
        return
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
    except Exception as exc:
        logger.warning("[MUSIC] Playback error for %s: %s", path, exc)


def _stop_music():
    if _PYGAME_OK:
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

# ── Shared exit keywords for all games ───────────────────────────────────────
_EXIT_KWS = [
    "band karo", "band kar", "chod do", "chhoddo", "leave", "bye",
    "alvida", "khatam", "finish", "end game", "game band",
    "exit", "stop", "back", "wapas", "rukao",
]

def _is_exit(text: str) -> bool:
    t = text.lower().strip()
    return any(kw in t for kw in _EXIT_KWS)



# ═════════════════════════════════════════════════════════════════════════════
#  ANTAKSHARI SONG DATABASE  — only songs that have real files in assets/music
# ═════════════════════════════════════════════════════════════════════════════
# Format: letter → list of (display_name, filename_in_assets_music)
# Display name is what the TTS will say (in Hindi transliteration style).
# The last Hindi alphabet letter of the display name determines next_letter.

ANTAKSHARI_SONGS: dict[str, list[tuple[str, str]]] = {
    "A": [
        ("Aashiqana",                       "A_aashiqana.mpeg"),
        ("Agar Main Ruk Gayi Abhi",         "A_agar mai ruk gayi abhi.mpeg"),
        ("Aisa Bhi Kya Hai Mann Mera",      "A_aisa bhi kya h mann mera.mpeg"),
        ("Apne Ruthe Paraye Ruthe Allah Wariyan", "A_apne ruthei praye ruthei allah waariyaa.mpeg"),
    ],
    "B": [
        ("Balam Pichkari",                  "B_balam pichkari.mpeg"),
        ("Bekhayali",                       "B_bekhayalii.mpeg"),
    ],
    "C": [
        ("Chal Chaiyya Chaiyya",            "C_chal chaiyyaaa.mpeg"),
        ("Channa Mereya",                   "C_channa mareya.mpeg"),
    ],
    "D": [
        ("Dekhu Main Jab Bhi Aaina",        "D_dekhun m jab bhi ayena.mpeg"),
        ("Dheere Dheere Tu Mere Lafzon Mein","D_dheere dheere tu mere lafzon m.mpeg"),
        ("Dum Maaro Dum",                   "D_dum maaro dum.mpeg"),
    ],
    "E": [
        ("Ek Ladki Ko Dekha Toh Aisa Laga", "E_ek ladki ko dekha toh aisa laga.mpeg"),
        ("Enna Sona Q Rabne Banaya",        "E_enna sonaaa q rabne bnayaa.mpeg"),
    ],
    "F": [
        ("Falak Tak Chal Saath Mere",       "F_falak tak chal sath mere.mpeg"),
    ],
    "G": [
        ("Gehra Hua",                       "G_gehra huaa.mpeg"),
        ("Gumnaam Hai Koi Badnaam Hai Koi", "G_gumnaam hai koi badnaam hai koi.mpeg"),
    ],
    "H": [
        ("Haal Jo Mera Hai Main Sahiba",    "H_haal jo mera h m sahibaa.mpeg"),
        ("Han Hum Badalne Lage",            "H_han hum badalne lgei girne smbhlne lgei.mpeg"),
        ("Hum Pyaar Karne Wale",            "H_hum pyaar krne waleiii.mpeg"),
        ("Hum Tere Bin Ab Reh Nahi Sakte",  "H_hum tere bin ab reh nahi sakte.mpeg"),
        ("Humnava Mere Tu Hai Toh Meri Raah","H_humnava mere tu hai toh meri raha chalei kaise jiunga m tere bina.mpeg"),
    ],
    "I": [
        ("Ik Vaari Aa Bhi Ja Yaara",        "I_ik wadi aa bhi ja yaaraaa.mpeg"),
        ("Ikk Kudi",                        "I_Ikk kudiii.mpeg"),
        ("Ishq Junoon Jab Had Se Bhar Jaye","I_ishq junun jab had se bhar jaye.mpeg"),
        ("Ishq Mubarak Dard Mubarak",       "I_ishq mubarak dard mubarak.mpeg"),
    ],
    "J": [
        ("Janam Janam",                     "J_janam janam.mpeg"),
        ("Jispe Rakhe Tune Qadam Sitare",   "J_jispe rakhei tune kadam sitareeee.mpeg"),
    ],
    "K": [
        ("Kaisi Teri Khudgarzi Kabira",     "K_kaisi teri khudgarzi kabiraaa.mpeg"),
        ("Ke Darkhwast Hai Yeh",            "K_ke darkhasht hai ye.mpeg"),
        ("Kehte Hain Khuda Ne",             "K_kehte h khuda ne ish jahan m sabhi k liye.mpeg"),
        ("Khairiyat",                       "K_khariyat.mpeg"),
    ],
    "L": [
        ("Lag Ja Gale",                     "L_lag ja galeii.mpeg"),
        ("Like Malai Pista Barfi Jalebi Baby","L_like malaii pistaa barfi jalebi babyyy.mpeg"),
    ],
    "M": [
        ("Main Rang Sharbaton Ka",          "M_m rang sharbaton ka.mpeg"),
        ("Manwa Laage",                     "M_manwa lage.mpeg"),
        ("Maine Toh Tere Naal Nachna",      "M_mene toh tere naal nachna.mpeg"),
        ("Mujhe Tere Saath Rehna Hai",      "M_mujhe tere sath rehna h.mpeg"),
        ("Mujhko Na Jitna",                 "M_mujhko na jitna mujhpe utna ish dil ko tujhpe hone laga itbaar chahun m ya na.mpeg"),
    ],
    "N": [
        ("Nachde Ne Saare",                 "N_nachde ne sarei rang milke aaj hil dul k.mpeg"),
        ("Nahi Main Nahi Dungi",            "N_nahi m nhi dungi idk bipasha.mpeg"),
        ("Naina Kya Kasoor Ve",             "N_naina kya kasoor ve.mpeg"),
        ("Nainowale Ne",                    "N_nainowalee neeee.mpeg"),
    ],
    "O": [
        ("O Khuda Batade Kya Lakiro Mein Likha","O_o khudaaa btade kya lakiro m likhaaa.mpeg"),
        ("O Saathi Tere Bina",              "O_o saathiii tere binaa.mpeg"),
        ("O Sajni Re",                      "O_o sajni reeeeeee.mpeg"),
    ],
    "P": [
        ("Pehla Nasha",                     "P_pehla nasha.mpeg"),
        ("Proper Patola",                   "P_proper patolaa.mpeg"),
        ("Puchhe Tu Ki Tujhmein Main Kya Dekhta","P_puchei tu ki tujhmei m kya dekhta.mpeg"),
    ],
    "Q": [
        ("Q Roye Har Baat Pe Bandeya",      "Q_q roye har baat pe bandeya.mpeg"),
    ],
    "R": [
        ("Raghupati Raghav",                "R_raghupati raghav.mpeg"),
        ("Ram Chahe Leela Chahe",           "R_ram chahei lila chahei.mpeg"),
    ],
    "S": [
        ("Saat Samundar Par Main Tere Peeche","S_sath samundar par m tere pichei pichei aa gayi.mpeg"),
        ("Sun Saathiya",                    "S_sun saathiyaa.mpeg"),
    ],
    "T": [
        ("Tu Baat Kare Ya",                 "T_tu baat karei yaa.mpeg"),
        ("Tum Mere Ho Is Pal Mere Ho",      "T_tum mere ho ish pal mere hoo.mpeg"),
    ],
    "U": [
        ("Ude Dil Befikre",                 "U_ude dill befikree .mpeg"),
        ("Uff Teri Ada",                    "U_uff teri adaaa.mpeg"),
        ("Uski Aankhon Mein Faila Kajal",   "U_ushki aankhon m faila kajal.mpeg"),
    ],
    "V": [
        ("Vaaste",                          "V_vaaste.mpeg"),
    ],
    "W": [
        ("Woh Lamhe Woh Baatein",           "W_woh lamhe woh baaten.mpeg"),
    ],
    "X": [],  # no songs — fallback to nearby letter
    "Y": [
        ("Ye Kya Baat Hai Aaj Ki Chandni Mein","Y_ye kya baat h aajki chandni m.mpeg"),
        ("Ye Rooh Bhi Meri",                "Y_ye rooh bhi merii.mpeg"),
    ],
    "Z": [
        ("Zara Zara Touch Me",              "Z_zara zara touch me touch me.mpeg"),
    ],
}


def _extract_last_letter(text: str) -> str | None:
    """Return the last ASCII alpha character of text, uppercased."""
    for ch in reversed(text.strip()):
        if ch.isalpha() and ch.isascii():
            return ch.upper()
    return None


def _get_song_for_letter(letter: str, exclude: set[str]) -> tuple[str, str, str] | None:
    """
    Return (display_name, filename, actual_letter) for letter.
    Tries letter first, then scans alphabet forward, then backward.
    Skips songs in `exclude` set (filenames already used this session).
    """
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    idx = alphabet.index(letter) if letter in alphabet else 0
    candidates = [letter] + list(alphabet[idx + 1:]) + list(alphabet[:idx])
    for c in candidates:
        songs = ANTAKSHARI_SONGS.get(c, [])
        available = [s for s in songs if s[1] not in exclude]
        if not available:
            available = songs  # reset if all used
        if available:
            name, fname = random.choice(available)
            return name, fname, c
    return None


# ═════════════════════════════════════════════════════════════════════════════
#  BASE GAME CLASS
# ═════════════════════════════════════════════════════════════════════════════

class BaseGame:
    """Common interface for all games."""

    def __init__(self, pipeline):
        self._p = pipeline          # Pipeline instance (for .speak() and .tts)
        self._active = False

    def start(self, lang: str = "hi"):
        raise NotImplementedError

    def handle_input(self, text: str, lang: str = "hi"):
        """Called when user speaks something while this game is active."""
        pass

    def stop(self):
        self._active = False
        _stop_music()

    # Convenience: always speak in Hindi for games
    def _say(self, text: str):
        try:
            self._p.speak(text, "hi")
        except Exception as exc:
            logger.warning("_say error (game=%s): %s", self.__class__.__name__, exc)

    def _show(self, text: str):
        """Push text to the game output label on screen."""
        from core.event_bus import bus
        try:
            bus.game_output.emit(text)
        except RuntimeError:
            pass
        except Exception as exc:
            logger.warning("_show error: %s", exc)

    def _return_to_selector(self):
        """
        Clean exit from any game → back to the 'choose a game' screen.

        • Deletes THIS instance from pipeline cache → fresh state next time.
        • Deletes stale selector cache → fresh greeting.
        • Stays in GAME mode, re-shows games screen, restarts GameSelector.
        """
        from core.event_bus import bus
        from core.config import Mode

        self._active = False
        _stop_music()

        # Remove self from pipeline cache so next play is always fresh
        game_id = next(
            (k for k, v in self._p._games.items() if v is self), None
        )
        if game_id and game_id in self._p._games:
            del self._p._games[game_id]

        # Also flush stale selector so it greets fresh
        if "selector" in self._p._games:
            del self._p._games["selector"]

        self._p.mode.set_mode(Mode.GAME)
        self._p.set_active_game("selector")

        bus.switch_screen.emit("games")
        bus.game_selected.emit("selector")  # GamesScreen: reset highlight + output

        # Wait for exit-line TTS to finish before selector speaks
        time.sleep(1.2)
        selector = get_game("selector", self._p)
        selector.start("hi")


# ═════════════════════════════════════════════════════════════════════════════
#  NEVER HAVE I EVER
# ═════════════════════════════════════════════════════════════════════════════

_NHIE_QUESTIONS = [
    "Never have I ever... exam hall mein baith ke life choices reconsider kiye hain.",
    "Never have I ever... answer likhte likhte teacher ko emotional story suna di ho paper mein.",
    "Never have I ever... exam ke last paanch minute mein pura paper speedrun mode mein likha.",
    "Never have I ever... answer nahi aata tha toh handwriting hi sundar bana di.",
    "Never have I ever... guess kiya MCQ aur woh galat bhi nikla aur insulting bhi.",
    "Never have I ever... pura semester chill kiya aur exam se ek raat pehle genius feel kiya.",
    "Never have I ever... exam hall mein ceiling fan ko das minute tak ghoorte raha.",
    "Never have I ever... group project mein sab kaam ek bande pe daal ke khud moral support diya.",
    "Never have I ever... kisi teacher par crush aaya aur unki class mein aankhon mein kho gaya.",
    "Never have I ever... class bunk ki aur phir campus mein teacher se takra gaya.",
    "Never have I ever... crush ko dekh ke phone nikal ke pretend kiya ki important call hai.",
    "Never have I ever... dost ko bola paanch minute mein aata hoon aur chalees minute baad nikla.",
    "Never have I ever... kisi ko message type kiya das minute tak aur phir send hi nahi kiya.",
    "Never have I ever... Instagram story post ki aur tees second mein dekha kisne dekhi.",
    "Never have I ever... kisi ka message dekha aur pretend kiya abhi dekha hi nahi.",
    "Never have I ever... random reel dekhte dekhte do ghante gayab kar diye.",
    "Never have I ever... phone unlock kiya aur das second baad socha main kya karne aaya tha.",
    "Never have I ever... mirror mein khud ko dekh ke movie dialogue practice kiya.",
    "Never have I ever... shower mein imaginary interview ya fight jeeti.",
    "Never have I ever... apna hi old message padh ke socha yeh maine bheja tha.",
    "Never have I ever... kisi ka naam bhool gaya aur poori conversation mein bhai spam kiya.",
    "Never have I ever... kisi ko stalk karte waqt galti se unki post like kar di.",
    "Never have I ever... ek meme itna funny laga ki das logon ko forcefully bhej diya.",
    "Never have I ever... late ho raha tha par phir bhi mirror mein hairstyle fix kiya.",
    "Never have I ever... kisi ko wave kiya aur realize hua woh kisi aur ko wave kar raha tha.",
    "Never have I ever... bina wajah raat ko do baje life overthink ki.",
    "Never have I ever... canteen ka khaana kha ke regret kiya aur agli baar phir wahi khaya.",
    "Never have I ever... phone charge pe lagaya aur do minute baad phir haath mein le liya.",
]

_NHIE_YES = [
    "Bhai tu toh legend hai. Sach mein.",
    "Respect hai yaar, aisa karne ke liye bhi talent chahiye.",
    "Tere jaisa nahi dekha. Ekdum raw material.",
    "Hamara bhi aisa hi tha. Hum nahi bolenge kisiko.",
    "Tune uthke choose kiya chaos. Darr bhi hai, respect bhi.",
    "Tere baare mein ek documentary banani chahiye — Survival of the Laziest.",
    "Bhai main bataunga nahi — par mere notes mein yeh likha hai.",
    "Ekdum khula khiladi. Koi mask nahi.",
]

_NHIE_NO = [
    "Haan haan, sab yahi bolte hain. Bilkul pakka na?",
    "Suspicious. Bahut clean image hai teri. Doubt hai.",
    "Wah wah! Discipline wala banda. Rare species hai tu.",
    "Maanta hoon. Boring hai par respectable hai.",
    "Good for you bhai. Ab apni trophy le aur chup ho ja.",
    "Okay theek hai. Believe kiya. Mostly. Satthar percent toh pakka.",
]


class NeverHaveIEver(BaseGame):
    def __init__(self, pipeline):
        super().__init__(pipeline)
        self._remaining: list[str] = []
        self._awaiting_answer = False

    def start(self, lang: str = "hi"):
        self._active = True
        self._remaining = _NHIE_QUESTIONS.copy()
        random.shuffle(self._remaining)
        self._awaiting_answer = False
        self._say(
            "Never Have I Ever shuru ho raha hai! "
            "Main sawaal puchunga, tum haan ya na mein jawab dena."
        )
        time.sleep(0.3)
        self._ask_next()

    def _ask_next(self):
        if not self._remaining:
            self._remaining = _NHIE_QUESTIONS.copy()
            random.shuffle(self._remaining)
        q = self._remaining.pop(0)
        self._show(q)
        self._say(q)
        self._awaiting_answer = True

    def stop(self):
        self._active = False
        self._remaining = []
        self._awaiting_answer = False

    def handle_input(self, text: str, lang: str = "hi"):
        if not self._active:
            return
        if _is_exit(text):
            self._say("Never Have I Ever band kiya. Tera raaz safe hai... mostly.")
            self._return_to_selector()
            return
        if self._awaiting_answer:
            self._awaiting_answer = False
            if any(kw in text.lower() for kw in ["haan", "ha", "yes", "kar", "kiya", "karta", "karti", "hua", "tha"]):
                reaction = random.choice(_NHIE_YES)
            else:
                reaction = random.choice(_NHIE_NO)
            self._show(reaction)
            self._say(reaction)
            time.sleep(1.5)   # let the reaction land before next question
            self._ask_next()
        else:
            # User spoke out of turn — just move to next question
            time.sleep(0.5)
            self._ask_next()


# ═════════════════════════════════════════════════════════════════════════════
#  TRUTH OR DARE
# ═════════════════════════════════════════════════════════════════════════════

_TOD_TRUTHS = [
    "Aisa konsa sabse bada jhooth hai jo tune teacher ko bola aur kaam aa gaya?",
    "Class mein aaj tak ka sabse embarrassing moment kya tha? Poora bata.",
    "College mein crush hai ya tha? Naam bata. Yahan koi safe nahi.",
    "Abhi tak ka sabse ganda grade kaunsi subject mein aaya aur ghar pe kya excuse diya?",
    "Kabhi exam mein cheat kiya? Ek baar bhi, ek line bhi? Sach bol.",
    "Ghar pe college ke baare mein kya jhooth bola hai jo abhi bhi chal raha hai?",
    "Phone mein abhi sabse embarrassing cheez kya hai? Gallery? Chats? Apps?",
    "Tune kabhi apne crush ko accidentaly message kiya hai? Kya tha usme?",
    "Raat ko sabse ganda khaana kya order kiya jab akela tha?",
    "Pichhle hafte Google pe sabse weird cheez kya search ki thi?",
    "Agar abhi teri search history loudspeaker pe padhi jaaye, ek se das mein kitna darr lagega?",
    "Apne baare mein kaunsi rumor hai jo tujhe secretly pasand hai?",
    "Pehla college crush kaun tha aur kya unhe pata hai abhi bhi?",
    "Kabhi kisi ki eavesdropping ki? Kya suna jo ek crazy gossip ban gaya?",
    "Tera best friend tujhe ek stranger ke saamne honestly describe kare toh kya bolega?",
    "Is semester mein sabse zyada paise kahan barbaad kiye?",
    "Aisa konsa app ya chat hai jo tune phone mein hide kiya hai aur kyun?",
    "Sabse bekar assignment kaunsa tha jo tune jaante hue bhi submit kiya?",
]

_TOD_DARES = [
    "Abhi apne last WhatsApp contact ko voice note bhej — Yaar tujhse kuch zaroori baat karni hai — phir use do din tak ghost kar.",
    "Apne crush ya kisi random contact ko message kar — Arey tujhe yaad kar raha tha yaar — sabko reply dikhana.",
    "Uth ke woh gaana gao jo last suna tha. Sharmana mat.",
    "Pandreh push-ups abhi. Koi excuse nahi chalega.",
    "Apni momma ya papa ko call kar aur keh I love you momma papa. Phone speaker pe rakhna.",
    "Aakhri sapna yaad hai? Poora dramatic tarike se suna, acting ke saath.",
    "Ek minute ka stand-up college life pe — abhi, khade hokar.",
    "Ek minute mein apni zindagi ki kahaani ek Bollywood trailer ki tarah suna.",
    "Apne crush ko ek random compliment bhej aur uska screenshot group mein share kar.",
    "Kisi bhi dost ko call kar aur pooch Yaar kya chal raha hai mujhe teri bahut yaad aa rahi thi.",
    "Ek gaana do minute mein compose karo — lyrics bhi tumhari, dhun bhi tumhari.",
    "Kisi ke saath ek ghante ke liye phone swap karo.",
    "Group mein sabse nearest insaan ke haath pe kuch likh ke aa, jo bhi dil mein aaye.",
    "Agle teen rounds tak sirf royals ki tarah baat karo — ekdum shahi andaaz mein.",
    "Khud ke baare mein paanch cheezein bolni hain — ek compliment ek roast ke baad baari baari.",
]


class TruthOrDare(BaseGame):
    def __init__(self, pipeline):
        super().__init__(pipeline)
        self._rem_truths: list[str] = []
        self._rem_dares:  list[str] = []
        self._awaiting_choice = False

    def start(self, lang: str = "hi"):
        self._active = True
        self._rem_truths = _TOD_TRUTHS.copy()
        self._rem_dares  = _TOD_DARES.copy()
        random.shuffle(self._rem_truths)
        random.shuffle(self._rem_dares)
        self._awaiting_choice = False
        self._say("Truth or Dare shuru ho raha hai! Bolo — truth ya dare?")
        self._awaiting_choice = True

    def stop(self):
        self._active = False
        self._rem_truths = []
        self._rem_dares = []
        self._awaiting_choice = False

    def handle_input(self, text: str, lang: str = "hi"):
        if not self._active:
            return
        if _is_exit(text):
            self._say("Truth or Dare band kiya. Yawr aap toh bahut crazy insaan ho!")
            self._return_to_selector()
            return

        if self._awaiting_choice:
            if any(kw in text.lower() for kw in ["truth", "sach", "t"]):
                self._awaiting_choice = False
                self._give_truth()
            elif any(kw in text.lower() for kw in ["dare", "d"]):
                self._awaiting_choice = False
                self._give_dare()
            else:
                self._say("Bhai bolo na — truth ya dare?")

    def _give_truth(self):
        if not self._rem_truths:
            self._rem_truths = _TOD_TRUTHS.copy()
            random.shuffle(self._rem_truths)
        q = self._rem_truths.pop(0)
        self._show(f"TRUTH: {q}")
        self._say(f"Truth: {q}")
        time.sleep(1.0)
        self._say("Agla round — truth ya dare?")
        self._awaiting_choice = True

    def _give_dare(self):
        if not self._rem_dares:
            self._rem_dares = _TOD_DARES.copy()
            random.shuffle(self._rem_dares)
        d = self._rem_dares.pop(0)
        self._show(f"DARE: {d}")
        self._say(f"Dare: {d}")
        time.sleep(1.0)
        self._say("Agla round — truth ya dare?")
        self._awaiting_choice = True


# ═════════════════════════════════════════════════════════════════════════════
#  DISS BATTLE
# ═════════════════════════════════════════════════════════════════════════════

_DISSES = [
    "Tera CGPA itna low hai, professor ne bola yeh student nahi academic surprise hai bhai.",
    "Tu bolta padhunga kal, kal bolta padhunga aaj. Semester khatam tu wahi khada.",
    "Teri attendance itni ghost mode mein, college ke CCTV mein bhi tera existence mythical lagta hai.",
    "Group project mein tera role tha naam likhwaana. Kaam zero lekin credit lene ka talent puraana.",
    "Tu library jaata hai AC ke liye, knowledge ke liye nahi.",
    "Tera diet plan Monday se start hota roz. Friday tak burger jeet jaata plan ho jaata close.",
    "Alarm saat ka set, uthta das baje tu. Phir bolta time hi nahi mila kuch karne ko.",
    "Tu bolta hustle karega par Netflix khol deta. Dreams tere rocket jaise efforts scooter.",
    "Tu main character banna chahta lekin bhai tu background extra hai jiska naam bhi missed hai.",
    "Bhai tu woh notification hai jo sabne permanently off kar diya hai.",
    "Tera confidence bada loud par talent thoda mute. Jaise mic full volume pe ho par speaker hi toot.",
    "Tu bolta deep thinker hoon par thought buffering karta rehta hai. Brain tera loading screen pe atka.",
    "Tu group chat mute kare phir bole update kya hai? Problem bhi tu aur complaint bhi tu.",
    "Tera attention span short reel jaisa. Teacher ne bola focus kar, tu meme bankar aa gaya.",
    "Teri life ek loading screen hai. Progress bar nahi badhta. Sab log level up kar gaye tu tutorial mein atka.",
    "Tu itna unpredictable nahi jitna tu sochta hai. AI ne tujhe teen moves pehle checkmate kar diya.",
    "Tera swag itna fake jaise Instagram ka flex. Real life mein tu boring hai jaise paanch rupaye ka chips.",
    "Tu rap battle mein aaya tha king banne ke sapne leke. Ab ja raha hai clown ban ke audience ki meme banke.",
    "Motivational reel dekh ke inspired ho jaata hai. Phone rakhte hi wahi banda phir so jaata hai.",
    "Tu itna slow react karta jaise do hazaar saat ka browser. Situation khatam hoti hai tab tera dimaag karta jawab.",
]

_COMEBACK_TAUNTS = [
    "Ohhh bars giraaye tune? Theek hai sun ab asli flow:",
    "Warm-up tha kya? Ab sun AI ka proper jawab:",
    "Nice try rapper sahab... ab sun asli jawab:",
    "Bas itna? Bhai abhi toh intro tha, sun verse:",
    "Mic pass kiya tune? Galti kar di bhai:",
    "Thoda heat laaya tune... ab sun aag kya hoti hai:",
    "Tu line bole, AI punchline deta. Ready ho jaa:",
]


class DissBattle(BaseGame):
    def __init__(self, pipeline):
        super().__init__(pipeline)
        self._remaining: list[str] = []

    def start(self, lang: str = "hi"):
        self._active = True
        self._remaining = _DISSES.copy()
        random.shuffle(self._remaining)
        self._say(
            "Welcome to the roast arena! "
            "Tu pehle kuch bol, phir main hiss karunga. "
            "Band karna ho toh bol wapas."
        )

    def stop(self):
        self._active = False
        self._remaining = []

    def handle_input(self, text: str, lang: str = "hi"):
        if not self._active:
            return
        if _is_exit(text):
            self._say("AI drops the mic. GG bhai, GG.")
            self._return_to_selector()
            return

        if not self._remaining:
            self._remaining = _DISSES.copy()
            random.shuffle(self._remaining)

        taunt = random.choice(_COMEBACK_TAUNTS)
        diss  = self._remaining.pop(0)
        full  = f"{taunt} {diss}"
        self._show(full)
        self._say(full)


# ═════════════════════════════════════════════════════════════════════════════
#  ANTAKSHARI
# ═════════════════════════════════════════════════════════════════════════════

# ═════════════════════════════════════════════════════════════════════════════
#  ANTAKSHARI  — Revised flow (v2)
#
#  Turn order
#  ----------
#  1. AI picks a random song, plays a ~3-sec clip, announces the song name.
#  2. AI tells user the LAST LETTER of that song (the letter they must start with).
#  3. AI waits and FULLY LISTENS to the user singing / saying a song name.
#  4. After user finishes, AI asks:
#       "Is [LAST_WORD] your last word? Say haan/yes to confirm or bolo sahi
#        last word."
#  5. User confirms OR corrects the last word.
#  6. AI picks a song starting with the confirmed letter, plays it, loops.
#
#  Rules
#  -----
#  - AI FIRST listens completely, THEN confirms the last letter.
#  - Never ask before listening.
#  - Song selection is STRICTLY from assets/music/ by initial letter.
#  - Hindi (Devanagari) text is transliterated before letter extraction.
# ═════════════════════════════════════════════════════════════════════════════

def _devanagari_to_roman(text: str) -> str:
    """
    Phonetic transliteration of Devanagari → Roman (ASCII) so we can
    extract the initial/final English letter for Antakshari matching.

    Covers vowels, matras, consonants and special symbols as specified.
    Returns the input unchanged if it contains no Devanagari.
    """
    # ── Vowel diacritics (matras) — order matters: longer sequences first ──
    MATRAS = [
        ("ाि", "aai"), ("ाई", "aaee"),
        ("ाु", "au"),  ("ाू", "aoo"),
        ("ाे", "ae"),  ("ाै", "aai"),
        ("ाो", "ao"),  ("ाौ", "aau"),
        ("ा",  "aa"),  ("ि",  "i"),
        ("ी",  "ee"),  ("ु",  "u"),
        ("ू",  "oo"),  ("ृ",  "ri"),
        ("े",  "e"),   ("ै",  "ai"),
        ("ो",  "o"),   ("ौ",  "au"),
        ("ं",  "n"),   ("ः",  "h"),
        ("्",  ""),    ("़",  ""),
    ]
    # ── Independent vowels ────────────────────────────────────────────────
    VOWELS = [
        ("अ", "a"),  ("आ", "aa"), ("इ", "i"),  ("ई", "ee"),
        ("उ", "u"),  ("ऊ", "oo"), ("ऋ", "ri"), ("ए", "e"),
        ("ऐ", "ai"), ("ओ", "o"),  ("औ", "au"),
    ]
    # ── Consonants (ka-series → ha) ───────────────────────────────────────
    CONSONANTS = [
        ("क्ष", "ksha"), ("त्र", "tra"), ("ज्ञ", "gya"),
        ("क", "ka"),  ("ख", "kha"), ("ग", "ga"),  ("घ", "gha"), ("ङ", "nga"),
        ("च", "cha"), ("छ", "chha"),("ज", "ja"),  ("झ", "jha"), ("ञ", "nya"),
        ("ट", "ta"),  ("ठ", "tha"), ("ड", "da"),  ("ढ", "dha"), ("ण", "na"),
        ("त", "ta"),  ("थ", "tha"), ("द", "da"),  ("ध", "dha"), ("न", "na"),
        ("प", "pa"),  ("फ", "pha"), ("ब", "ba"),  ("भ", "bha"), ("म", "ma"),
        ("य", "ya"),  ("र", "ra"),  ("ल", "la"),  ("व", "va"),
        ("श", "sha"), ("ष", "shha"),("स", "sa"),  ("ह", "ha"),
    ]

    if not any('\u0900' <= c <= '\u097F' for c in text):
        return text

    result = text
    for deva, roman in MATRAS:
        result = result.replace(deva, roman)
    for deva, roman in VOWELS:
        result = result.replace(deva, roman)
    for deva, roman in CONSONANTS:
        result = result.replace(deva, roman)
    return result


class Antakshari(BaseGame):
    """
    Antakshari — strict listen-first, confirm-last-letter flow.

    State machine
    -------------
      IDLE           → game not started
      AI_PLAYING     → AI is announcing + playing clip
      USER_SINGING   → waiting for user to sing (FULL listen, no timeout interruption)
      CONFIRMING     → AI asked "is X your last word?" — awaiting haan/na
      AI_TURN        → AI picks next song from confirmed letter
    """

    # How many seconds user gets before a gentle nudge (not a cut-off)
    USER_SING_TIMEOUT = 15

    class _Phase:
        IDLE         = "idle"
        AI_PLAYING   = "ai_playing"
        USER_SINGING = "user_singing"
        CONFIRMING   = "confirming"

    def __init__(self, pipeline):
        super().__init__(pipeline)
        self._phase: str         = self._Phase.IDLE
        self._used_songs: set    = set()
        self._pending_letter: str | None = None   # extracted from user's song
        self._user_song_text: str        = ""     # what user actually said
        self._nudge_timer: threading.Timer | None = None

    # ── Lifecycle ──────────────────────────────────────────────────────────

    def start(self, lang: str = "hi"):
        self._active = True
        self._phase  = self._Phase.IDLE
        self._used_songs.clear()
        self._cancel_nudge()

        self._say(
            "Antakshari shuru ho rahi hai! "
            "Main pehle ek gaana sunaunga. "
            "Phir tum us gaane ke aakhri akshar se gaana sunao. "
            "Poora gaana gaao, main sunuunga. Ready? Shuru karte hain!"
        )
        time.sleep(0.3)
        self._ai_turn(start_letter=random.choice("ABCDEFGHIJKLMNOPRS"))

    def stop(self):
        self._active = False
        self._phase  = self._Phase.IDLE
        self._cancel_nudge()
        _stop_music()

    # ── AI turn ────────────────────────────────────────────────────────────

    def _ai_turn(self, start_letter: str):
        """Pick a song, play clip, announce last letter, then hand turn to user."""
        self._phase = self._Phase.AI_PLAYING

        result = _get_song_for_letter(start_letter, self._used_songs)
        if not result:
            self._say("Mujhe koi gaana yaad nahi is akshar se. Tum koi bhi gaana gao!")
            self._hand_to_user(required_letter=None)
            return

        song_name, fname, actual_letter = result
        self._used_songs.add(fname)

        if actual_letter != start_letter:
            self._say(
                f"{start_letter} se gaana nahi mila, "
                f"isliye {actual_letter} se suna raha hoon."
            )

        self._show(f"🎵 {song_name}")
        self._say(f"Mera gaana hai — {song_name}!")

          # Play music clip — block until song finishes naturally, then hand turn
        music_path = os.path.join(_MUSIC_DIR, fname)
        t = threading.Thread(target=_play_music, args=(music_path,), daemon=True)
        t.start()
        t.join()

        # The letter user must START their song with = last letter of AI's song
        next_letter = _extract_last_letter(song_name)

        if next_letter:
            self._show(f"🎤 Tumhari baari! {next_letter} se gaana gao")
            self._say(
                f"Ab tumhari baari! "
                f"{next_letter} se koi Bollywood gaana gao. "
                f"Poora gaana gaao — main sun raha hoon!"
            )
        else:
            self._show("🎤 Tumhari baari! Koi bhi gaana gao")
            self._say("Ab tumhari baari! Koi bhi gaana gao. Poora sunata hoon!")

        self._hand_to_user(required_letter=next_letter)

    def _hand_to_user(self, required_letter: str | None):
        """Transition to USER_SINGING phase and start nudge timer."""
        self._phase = self._Phase.USER_SINGING
        self._pending_letter = required_letter
        self._user_song_text = ""
        self._start_nudge_timer()

    # ── User turn ──────────────────────────────────────────────────────────

    def handle_input(self, text: str, lang: str = "hi"):
        if not self._active:
            return

        t_lower = text.strip().lower()

        # ── Exit command always works ──────────────────────────────────────
        if _is_exit(text):
            self._say("Antakshari band ki. Bahut achha gaaya tumne!")
            self._return_to_selector()
            return

        # ── Route by current phase ─────────────────────────────────────────
        if self._phase == self._Phase.USER_SINGING:
            self._handle_user_singing(text)
        elif self._phase == self._Phase.CONFIRMING:
            self._handle_confirmation(text)

    def _handle_user_singing(self, text: str):
        """
        User just sang / said a song name.
        Cancel the nudge, extract the LAST word/letter, then ASK to confirm.
        Never act on the letter without confirmation first.
        """
        self._cancel_nudge()
        self._user_song_text = text.strip()

        # ── Extract last letter from what user said ────────────────────────
        roman_for_last = _devanagari_to_roman(self._user_song_text)
        last_letter = _extract_last_letter(roman_for_last)

        if not last_letter:
            # fallback: just pick a random letter so game continues
            last_letter = random.choice("ABCDEFGHIJKLMNOPRS")

        # ── Extract last WORD for confirmation prompt ──────────────────────
        words = self._user_song_text.strip().split()
        last_word = words[-1] if words else self._user_song_text
        self._pending_letter = last_letter   # tentative

        # ── Ask for confirmation ───────────────────────────────────────────
        self._phase = self._Phase.CONFIRMING
        self._cancel_nudge()
        self._show(f"✅ Tumne suna: {self._user_song_text}")
        self._say(
            f"Wah! Tumhara gaana sunke acha laga. "
            f"Kya '{last_word}' tumhara last word hai? "
            f"Haan ya na mein bolo — ya sahi last word bolo."
        )

    def _handle_confirmation(self, text: str):
        """
        User either confirmed 'haan/yes' or gave a correction.
        After confirmation → AI plays its song from the confirmed letter.
        """
        t_lower = text.strip().lower()
        roman   = _devanagari_to_roman(t_lower)

        # ── Positive confirmation ──────────────────────────────────────────
        if any(kw in roman for kw in ["haan", "ha", "yes", "correct", "sahi", "thik", "bilkul"]):
            confirmed_letter = self._pending_letter
            self._say(
                f"Zabardast! Ab main {confirmed_letter} se gaana sunata hoon!"
            )
            time.sleep(0.2)
            self._ai_turn(start_letter=confirmed_letter)
            return

        # ── User gave a correction (not a clear yes/no) ───────────────────
        # Treat their correction text as the new last word
        correction_roman = _devanagari_to_roman(text.strip())
        corrected_letter = _extract_last_letter(correction_roman)

        if corrected_letter:
            self._pending_letter = corrected_letter
            words = text.strip().split()
            corrected_word = words[-1] if words else text.strip()
            self._say(
                f"Theek hai! '{corrected_word}' ka last letter {corrected_letter} hai. "
                f"Ab main {corrected_letter} se gaana sunata hoon!"
            )
            time.sleep(0.2)
            self._ai_turn(start_letter=corrected_letter)
        else:
            # Could not parse correction — ask again
            self._say(
                "Samajh nahi aaya. Haan bolo agar last word sahi tha, "
                "ya sahi last word bolo."
            )
            # Stay in CONFIRMING phase

    # ── Nudge timer (gentle reminder only — does NOT cut off user) ─────────

    def _cancel_nudge(self):
        if self._nudge_timer is not None:
            self._nudge_timer.cancel()
            self._nudge_timer = None

    def _start_nudge_timer(self):
        self._cancel_nudge()

        def _nudge():
            if self._active and self._phase == self._Phase.USER_SINGING:
                letter = self._pending_letter or "kisi bhi"
                self._show(f"⏳ {letter} se gaana gaao!")
                self._say(
                    f"Arre yaar, tera turn hai! "
                    f"{letter} se koi gaana gaao. Main sun raha hoon!"
                )
                # Reset timer — keep nudging gently, never force-stop
                self._start_nudge_timer()

        self._nudge_timer = threading.Timer(self.USER_SING_TIMEOUT, _nudge)
        self._nudge_timer.daemon = True
        self._nudge_timer.start()


# ═════════════════════════════════════════════════════════════════════════════
#  GAME SELECTOR  (shown when user says "games khelna hai" — asks which one)
# ═════════════════════════════════════════════════════════════════════════════

class GameSelector(BaseGame):
    """
    Temporary "game" active while we're waiting for the user to pick a game.
    Once they name a game, we hand off to the real game engine.
    """
    def __init__(self, pipeline):
        super().__init__(pipeline)

    def start(self, lang: str = "hi"):
        self._active = True
        self._say(
            "Konsa game khelna hai? "
            "Never Have I Ever, Truth or Dare, Diss Battle, ya Antakshari?"
        )

    def handle_input(self, text: str, lang: str = "hi"):
        if not self._active:
            return
        t = text.lower()
        from core.event_bus import bus

        game_id = None
        if any(kw in t for kw in ["never", "kabhi nahi", "i ever"]):
            game_id = "never_have_i_ever"
        elif any(kw in t for kw in ["truth", "dare", "sach", "jhooth"]):
            game_id = "truth_or_dare"
        elif any(kw in t for kw in ["diss", "roast", "battle"]):
            game_id = "diss_battle"
        elif any(kw in t for kw in ["antakshari", "antak", "gaana", "gana", "song", "music"]):
            game_id = "antakshari"
        elif any(kw in t for kw in ["back", "wapas", "band", "nahi", "cancel", "exit"]):
            self._active = False
            self._say("Theek hai, game zone band kiya.")
            from core.config import Mode
            self._p.mode.set_mode(Mode.NORMAL)
            bus.switch_screen.emit("assistant")
            self._p.set_active_game(None)
            return
        else:
            self._say(
                "Samajh nahi aaya. Bolo — Never Have I Ever, Truth or Dare, "
                "Diss Battle, ya Antakshari."
            )
            return

        # Switch active game in pipeline, then start it
        self._active = False
        # Reset the target game instance so it starts fresh
        if game_id in self._p._games:
            del self._p._games[game_id]
        self._p.set_active_game(game_id)
        bus.game_selected.emit(game_id)
        engine = get_game(game_id, self._p)
        engine.start("hi")


def _launch_game(pipeline, game_id: str, lang: str):
    """Start a game immediately (called from GameSelector on worker thread)."""
    engine = get_game(game_id, pipeline)
    engine.start(lang)


# ═════════════════════════════════════════════════════════════════════════════
#  FACTORY
# ═════════════════════════════════════════════════════════════════════════════

_REGISTRY: dict[str, type] = {
    "never_have_i_ever": NeverHaveIEver,
    "truth_or_dare":     TruthOrDare,
    "diss_battle":       DissBattle,
    "antakshari":        Antakshari,
    "selector":          GameSelector,
}


def get_game(game_id: str, pipeline) -> "BaseGame":
    """
    Return game engine instance for game_id, cached on the pipeline object.
    Using pipeline._games as cache (not a module-level dict) prevents stale
    instances from persisting across sessions and avoids C++ Qt object errors
    when the pipeline is recreated.
    """
    if not hasattr(pipeline, "_games"):
        pipeline._games = {}
    if game_id not in pipeline._games:
        cls = _REGISTRY.get(game_id)
        if cls is None:
            raise ValueError(f"Unknown game_id: {game_id!r}")
        pipeline._games[game_id] = cls(pipeline)
    return pipeline._games[game_id]
