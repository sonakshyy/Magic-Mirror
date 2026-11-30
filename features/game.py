"""
╔══════════════════════════════════════════════════════════════════════╗
║              🎮  SMART MIRROR — GAMES HUB  🎮                       ║
║  Modular CLI Game System | Pluggable into GUI / Voice later          ║
╚══════════════════════════════════════════════════════════════════════╝

Architecture:
  GameManager          → Central controller (menu, routing, loop)
  NeverHaveIEver       → Game 1  (Hinglish, spicy)
  TruthOrDare          → Game 2  (Hinglish, unhinged)
  DissBattle           → Game 3  (Hinglish + English, ganda roast)
  Antakshari           → Game 4  (expanded song DB)

Each game is a self-contained class with a .run() entry point.
Image/audio hooks are marked with # [ASSET HOOK] for future GUI/voice integration.
"""

import random
import time
import sys
import os

# ─────────────────────────────────────────────────────────────────────────────
#  UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

def clear():
    """Clear terminal screen (cross-platform)."""
    os.system("cls" if os.name == "nt" else "clear")

def slow_print(text: str, delay: float = 0.03):
    """Print text character by character for dramatic effect."""
    for ch in text:
        print(ch, end="", flush=True)
        time.sleep(delay)
    print()

def banner(title: str, emoji: str = "🎮"):
    """Print a styled section banner."""
    width = 60
    print("\n" + "═" * width)
    print(f"  {emoji}  {title.upper()}")
    print("═" * width)

def prompt(msg: str, valid: list = None) -> str:
    """
    Get validated user input.
    If `valid` list provided, keeps asking until a valid choice is entered.
    """
    while True:
        raw = input(f"\n  ▶ {msg} ").strip()
        if not raw:
            print("  ⚠  Kuch toh type kar bhai!")
            continue
        if valid:
            if raw.lower() in [v.lower() for v in valid]:
                return raw.lower()
            print(f"  ⚠  Inme se ek choose kar: {', '.join(valid)}")
        else:
            return raw

def ask_continue(action: str = "play again") -> bool:
    """Ask user if they want to continue. Returns True = yes."""
    ans = prompt(f"{action}? (y/n):", valid=["y", "n", "yes", "no"])
    return ans in ["y", "yes"]

def play_beep():
    """
    [ASSET HOOK] Play a beep / countdown sound.
    Replace with pygame or subprocess audio call for actual sound.
    In CLI mode: uses terminal bell as fallback.
    """
    print("\a", end="", flush=True)   # terminal bell

def countdown_321():
    """3-2-1 countdown with boom. [ASSET HOOK] plug in real audio here."""
    for n in ["3", "2", "1"]:
        print(f"\n  ⏳  {n}...", end="", flush=True)
        play_beep()    # [ASSET HOOK] play tick.mp3
        time.sleep(0.9)
    print()
    slow_print("\n  💥  BOOM!! 💥", delay=0.05)
    play_beep()        # [ASSET HOOK] play boom.mp3
    time.sleep(0.4)

# ─────────────────────────────────────────────────────────────────────────────
#  GAME 2 — NEVER HAVE I EVER  (Hinglish, college-edition, spicy asf)
# ─────────────────────────────────────────────────────────────────────────────

class NeverHaveIEver:
    """
    College-edition Never Have I Ever — full Hinglish mode, unfiltered.
    Player answers yes/no → witty AI reaction.
    Questions shuffled, no repeats per session.
    """

    QUESTIONS = [

# Academic Chaos
"Never have I ever... exam hall mein baith ke life choices reconsider kiye ho.",
"Never have I ever... answer likhte likhte teacher ko emotional story suna di ho paper mein.",
"Never have I ever... exam ke last 5 minute mein pura paper speedrun mode mein likha ho.",
"Never have I ever... answer nahi aata tha toh handwriting hi sundar bana di ho.",
"Never have I ever... guess kiya ho MCQ aur woh galat hone ke saath saath insulting bhi nikla ho.",
"Never have I ever... pura semester chill kiya aur exam se ek raat pehle 'main genius hoon' feel kiya.",
"Never have I ever... exam hall mein ceiling fan ko 10 minute tak stare kiya ho.",
"Never have I ever... group project mein sab kaam ek bande pe daal diya ho aur khud 'moral support' diya ho.",
"Never have I ever... paper khatam karke bahar aake realise kiya ho question ulta padh liya tha.",
"Never have I ever... teacher ke saamne intelligent banne ki acting ki ho.",

# College / Social Chaos
"Never have I ever... kisi teacher par crush aya ho aur uske class mein hi uski aankhon mein kho gaya ho.",
"Never have I ever... class bunk ki aur phir campus mein hi teacher se takra gaya.",
"Never have I ever... crush ko dekh ke phone nikal ke pretend kiya 'important call hai'.",
"Never have I ever... friend ko bola '5 minute mein aaraha hoon' aur 40 minute baad nikla.",
"Never have I ever... kisi ko message type kiya 10 minute tak... aur phir send hi nahi kiya.",
"Never have I ever... insta story post ki aur 30 second mein check kiya kisne dekhi.",
"Never have I ever... kisi ka message dekha aur pretend kiya 'abhi dekha hi nahi'.",
"Never have I ever... random reel dekhte dekhte 2 ghante gayab kar diye.",
"Never have I ever... canteen ka khana kha ke regret kiya aur phir next day phir wahi khaya.",

# Absolutely Unhinged Chaos
"Never have I ever... phone unlock kiya aur 10 second baad socha — 'main kya karne aaya tha?'",
"Never have I ever... mirror mein khud ko dekh ke random movie dialogue practice kiya ho.",
"Never have I ever... shower mein imaginary interview ya fight jeeti ho.",
"Never have I ever... apna hi old message padh ke socha 'yeh maine bheja tha??'.",
"Never have I ever... kisi ka naam bhool gaya aur conversation mein 'bhai' spam kiya.",
"Never have I ever... kisi ko stalk krte time galti se uski posts like krdi ho.",
"Never have I ever... ek meme itna funny laga ki 10 logon ko forcefully bhej diya.",
"Never have I ever... class mein hasi rokne ki koshish ki aur aur zyada hasi aa gayi.",
"Never have I ever... phone charge pe lagaya aur 2 minute baad phir haath mein le liya.",
"Never have I ever... late ho raha tha par phir bhi mirror mein hairstyle fix kiya.",
"Never have I ever... kisi ko wave kiya aur realise hua woh kisi aur ko wave kar raha tha.",
"Never have I ever... kisi ko 'bye' bolke same direction mein awkward walk kiya.",
"Never have I ever... random embarrassing moment yaad aaya aur khud se 'why am I like this' bola.",
"Never have I ever... bina wajah 2 baje raat ko life overthink ki.",
]
    YES_REACTIONS = [
        "💀 Bhai tu toh legend hai. Campus security ko call karna chahiye.",
        "😂 Respect. Yeh sab karne ke liye bhi ek talent chahiye.",
        "🔥 Tere jaisa nahi dekha. Sach mein. Ekdum raw material.",
        "😭 Hamara bhi aisa hi tha. Hum nahi bolenge kisiko.",
        "👀 Yaar, tune toh dil jeet liya. Gande trike se, par jeet liya.",
        "💀 Tune uthke choose kiya chaoss. Respect bhi hai, darr bhi.",
        "🤣 Tere baare mein ek documentary banana chahiye — 'Survival of the Laziest'.",
        "🙈 Bhai main bataunga nahi — par mere notes mein ye likha hai.",
        "🫡 Ekdum khula khiladi. Koi mask nahi. Dil khol ke kaam kiya.",
    ]

    NO_REACTIONS = [
        "😇 Haan haan, sab yahi bolte hain. Bilkul pakka na?",
        "🤨 Suspicious. Bahut clean image hai teri. Doubt hai.",
        "🧘 Arey wah! Discipline wala banda. Rare species hai tu.",
        "🫡 Maanta hoon. Boring hai par respectable hai.",
        "👏 Good for you bhai. Ab apni trophy le aur chup ho ja.",
        "🫠 Okay theek hai. Believe kiya. Mostly. 70% toh pakka.",
        "😑 Sure jan. Tujh pe itna trust nahi hai, par chalne de.",
    ]

    def run(self):
        banner("NEVER HAVE I EVER", "🙈")
        questions = self.QUESTIONS.copy()
        random.shuffle(questions)
        round_num = 1

        for q in questions:
            print(f"\n  📍 Round {round_num}")
            slow_print(f"  {q}")

            ans = prompt("Tune kiya hai yeh? (yes / no):", ["yes", "no", "y", "n"])
            if ans in ["yes", "y"]:
                print(f"\n  {random.choice(self.YES_REACTIONS)}")
            else:
                print(f"\n  {random.choice(self.NO_REACTIONS)}")

            round_num += 1
            if not ask_continue("Agla sawaal"):
                break

        print("\n  🎉 Tera raaz safe hai... mostly. AI ne screenshot nahi liya. Probably.")

# ─────────────────────────────────────────────────────────────────────────────
#  GAME 3 — TRUTH OR DARE  (Hinglish, unfiltered, chaotic good)
# ─────────────────────────────────────────────────────────────────────────────

class TruthOrDare:
    """
    College-edition Truth or Dare — Hinglish chaos edition.
    Player picks Truth or Dare each round — gets a random question/challenge.
    """

    TRUTHS = [
        # Desi college life truths
        "Aisa konsa sabse bada juth hai jo tune teacher ko bola or woh kaam aa gya?",
        "Class mein aaj tak ka sabse embarrassing moment kya tha? Poora bata, chhupaana nahi.",
        "College mein crush hai ya tha? Naam bata. Yahan koi safe nahi hai.",
        "Abhi tak ka sabse ganda grade kaunsi subject mein aaya — aur kya excuse diya ghar pe?",
        "Kabhi exam mein cheat kiya? Ek baar bhi, ek line bhi? Sach bol.",
        "Ghar pe college ke baare mein kya jhooth bola hai jo abhi bhi chal raha hai?",
        "Is college mein sabse overrated banda/bandi kaun lgta hai tujhe — honest reh, yahan sabhi judge karenge.",
        "Phone mein abhi sabse embarrassing cheez kya hai? Gallery? Chats? Apps?",
        "Tune kabhi apne crush ko accidentaly message kra h? Kiya h toh kya tha usme?",
        "Raat ko sabse ganda khaana kya order kiya hai jab akela tha?",
        "Pichhle hafte Google pe sabse weird chiz kya search ki thi — aur kyun?",
        "Agar abhi teri search history loud speaker pe padhi jaaye — 1 se 10 mein kitna darr lagega?",
        "Apne baare mein kaunsi rumor hai jo tujhe secretly pasand hai?",
        "Pehla college crush kaun tha — aur kya unhe pata hai abhi bhi?",
        "Sabse bekar assignment kaunsa tha jo tune jaante hue bhi submit kiya?",
        "Kabhi kisi ki eavesdropping kri?? juth mat bol pkka kri h tune! bta aisa kya suna jo ek crazy gossip ban gya?",
        "Tera best friend tujhe ek stranger ke saamne honestly describe kare toh kya bolega?",
        "Is semester mein sabse zyada paise kahan barbaad kiye — honestly?",
        "Aisa konsa app ya chat h jo tune apne phone m hide kri h or kyu?",
    ]

    DARES = [
        # Unhinged Hinglish dares
        "Abhi apne last WhatsApp contact ko voice note bhej — 'Yaar, tujhse kuch zaroori baat karni hai' — fir ushei 2 din tak ghost kar.",
        "Group ko teri gallery 30 second ke liye de. Cover mat karna, hath hataye rakh!",
        "Apne crush ya kisi random contact ko message kar: 'Arey tujhe yaad kar raha tha yaar 👀' — sabko reply dikhana.",
        "Agle 3 rounds tak fake British accent mein bol. agar kuch galat bola toh penalty.",
        "Ek food delivery app pe call kar aur pooch 'Kya aap emotional support deliver karte ho?'",
        "Abhi Instagram pe ek blank story daal amazing mirror k sath with the text 'mirror ne kaha ki mai gay hu, koi sticker nahi. Sirf void.'",
        "Group tere phone se kisi ko bhi ek message type kare aur bheje. Tu nahi rokega.",
        "Uth ke last gaana jo suna tha. Sharmaana mat.",
        "15 push-ups abhi. Koi excuse nahi chalega wrna penalty.",
        "Phone wallpaper group decide karega — ale 5 din wahi rahega.",
        "Apnei momma ya papa ko call kar and keh 'i love you momma and papa', aur speaker m rkhna yawr phone.",
        "Aakhri sapna yaad hai? Poora dramatic tarike se suna, acting ke saath.",
        "Koi bhi group mein tere face pe pen se kuch draw kare — tu rok nahi skta.",
        "1 minute ka stand-up college life pe — abhi, khadey hokar.",
        "Sabse teekhi cheez jo available hai uska ek chammach kha — 2 minute paani nahi.",
        "Kisi ke saath 1 hour phone swap kar.",
        "Ek same sex friend ko call kar aur pooch 'Kya yeh mere honei wali wife/husband ka number hai?' — straightforward hokar.",
        "Ek minute mein apni zindagi ki kahaani ek Bollywood trailer ki tarah suna.",
        "Group mein sabse nearest banda/bandi ke haath pe kuch likh kr aa — jo bhi dil mein aaye.",
        "10 minutes tak villain laugh kar.",
        "Apne crush ko ek random compliment bhej, aur uska screenshot group mein share kar.", 
    ]
    
    def run(self):
        banner("TRUTH OR DARE 🔥", "🎭")
        used_truths = []
        used_dares  = []
        round_num   = 1

        while True:
            print(f"\n  🎲 Round {round_num}")
            choice = prompt("Bol — truth ya dare?", ["truth", "dare", "t", "d"])

            if choice in ["truth", "t"]:
                available = [q for q in self.TRUTHS if q not in used_truths]
                if not available:
                    used_truths = []
                    available   = self.TRUTHS.copy()
                    print("  🔁 Truths reshuffle ho rahe hain...")

                q = random.choice(available)
                used_truths.append(q)
                slow_print(f"\n  🤔 TRUTH: {q}")

            else:
                available = [d for d in self.DARES if d not in used_dares]
                if not available:
                    used_dares = []
                    available  = self.DARES.copy()
                    print("  🔁 Dares reshuffle ho rahe hain...")

                d = random.choice(available)
                used_dares.append(d)
                slow_print(f"\n  😈 DARE: {d}")

            round_num += 1
            if not ask_continue("Aage chalein"):
                break

        print("\n  🏆 Yawr aap toh bhot crazy insaan ho.")

# ─────────────────────────────────────────────────────────────────────────────
#  GAME 4 — DISS BATTLE  (Hinglish + English, raw roast mode)
# ─────────────────────────────────────────────────────────────────────────────

class DissBattle:
    """
    Turn-based roast battle — Hinglish + English, zero mercy.
    Player drops a line → AI fires back with a curated savage diss.
    Roasts are funny and sharp, not genuinely hateful.
    """

class DissBattle:
    """
    Turn-based roast battle — rap style Hinglish + English.
    AI spits poetic diss bars like a rap battle.
    Funny, savage, rhythmic — not actually hateful.
    """

    DISSES = [

        # Academic rap roasts
        "Tera CGPA itna low, bhai graph bhi neeche jaaye — \
        professor ne bola 'yeh student nahi, academic surprise hai bhai'.",

        "Tu bolta padhunga kal, kal bolta padhunga aaj — \
        semester khatam, tu wahi khada jaise tutorial hai koi raaj.",

        "Teri attendance itni ghost mode mein — bhai paranormal lagta hai, \
        college ke CCTV mein bhi tera existence mythical lagta hai.",

        "Group project mein tera role tha 'naam likhwaana' — \
        kaam zero, lekin credit lene ka talent puraana.",

        "Tu library jaata hai AC ke liye, knowledge ke liye nahi — \
        books tujhe dekh ke bolti 'bhai humse milna zaroori nahi'.",

        "Notes tere itne messy, doctor ki writing fail ho jaaye — \
        khud padhne baithe toh khud hi samajh na paaye.",


        # Lifestyle rap roasts

        "Tera diet plan Monday se start hota roz — \
        Friday tak burger jeet jaata, plan ho jaata close.",

        "Alarm 7 ka set, uthta 10 baje tu — \
        phir bolta 'bhai time hi nahi mila kuch karne ko, kya kru bta tu'.",

        "Tu bolta hustle karega, par Netflix khol deta — \
        dreams tere rocket jaise, efforts scooter maar deta.",

        "Teri productivity WiFi jaisi — kabhi fast kabhi gayab — \
        kaam shuru hone se pehle hi motivation ho jaata khatam sahib.",


        # Personality rap roasts
        "Tu main character banna chahta, lekin script mein twist hai — \
        bhai tu background extra hai jiska naam bhi missed hai.",

        "Bhai tu woh notification hai jo sabne permanently off kar diya hai.",

        "Tera confidence bada loud, par talent thoda mute — \
        jaise mic full volume pe ho par speaker hi toot.",

        "Tu bolta deep thinker hu, par thought buffering karte — \
        brain tera loading screen pe permanently atke.",

        "Tu group chat mute kare phir bole 'update kya hai?' — \
        bhai problem bhi tu hi aur complaint bhi tu hi hai.",

        "Tera attention span short reel jaisa — blink kare aur gaya — \
        teacher ne bola focus kar, tu meme bankar aa gaya.",


        # Extra savage rap lines
        "Tera future itna blur jaise low resolution stream — \
        kundali wale ne bola 'bhai iska plot twist hai super extreme'.",

        "Tu bolta 'dekha jayega', plan tera wahi hai — \
        destiny bhi confuse hai ki yeh banda karega kya, iski toh existence bhi ajib hai.",

        "Teri life ek loading screen — progress bar nahi badhta — \
        sab log level up kar gaye, tu tutorial mein hi hai atka.",

        "Tu itna unpredictable nahi jitna tu sochta hai — \
        AI ne tujhe 3 moves pehle hi checkmate kar diya bhai, ab bhi apneaap ko cool smjhta hai??",

        "Tera resume jaise koi fiction novel, LinkedIn pe drama — \
        HR bole 'story achhi hai par skill ka kya scene hai yafir sirf hai tere paas trauma?'",

        "Tu overthink kare raat bhar philosophical mode mein — \
        subah uthke wahi banda jo assignment bhool gaya phone mein.",

        "Tera swag itna loud par impact bilkul halki hawa — \
        jaise trailer blockbuster ka aur movie nikle bakwaas bhai bol wah.",

    
# Roast with rhyme flow
"Tu motivational reel dekh ke inspired ho jaata hai — \
phir phone rakhte hi wahi banda phir so jaata hai.",

"Tu bolta 'main alag hoon', par sach thoda tragic hai — \
NPC bhi tujhse zyada story relevant hai.",

"Tu itna lost rehta jaise WiFi bina password — \
signal toh aata hai par connection bilkul awkward.",


# Personality savage bars",

"Tu itna slow react karta jaise 2007 ka browser — \
situation khatam ho jaati tab tera dimaag karta answer.",

"Tera confidence loud hai par logic bahut halka — \
jaise speaker full bass pe ho par gaana hi faltu nikla.",

"Tu roast karne aaya tha par khud roast ho gaya — \
jaise maggi banate waqt cooker explode ho gaya.",

# Absolute chaos ones
"Tu rap battle mein aaya tha king banne ke dream leke — \
ab ja raha clown ban ke audience ki meme banke.",

"Tera swag itna fake jaise Instagram ka flex — \
real life mein tu boring h jaise 5 rupees ka crax",

"Tu khud ko villain samajhta par plot mein twist hai — \
bhai tu kya krega side quest, tu toh tutorial ka glitch hai.",
    ]

    COMEBACK_TAUNTS = [

        "Ohhh bars giraaye tune? Theek hai sun ab asli flow:",
        "Warm-up tha kya? Ab sun AI ka proper show:",
        "Tu rhyme kare ya complaint? Chalo sun jawab:",
        "Nice try rapper sahab… ab sun real jawab:",
        "Bas itna? Bhai abhi toh intro tha — sun verse:",
        "Beat drop ho gaya bhai, ab sun AI ka curse:",
        "Mic pass kiya tune? Galti kar di bhai:",
        "Thoda heat laaya tune… ab sun aag kya hoti hai bhai:",
        "Yeh rap battle hai bhai, nursery rhyme nahi — sun:",
        "Tu line bole, AI punchline deta — ready ho jaa:",

    ]
    
    def run(self):
        banner("DISS BATTLE 🎤", "🔥")
        slow_print("  Welcome to the roast arena. Tu pehle diss kr fir m hiss krunga. Rona allowed nahi hai nahi isko serious lena.")
        print("  (Type 'exit' to forfeit — fattu)\n")

        remaining_disses = self.DISSES.copy()
        random.shuffle(remaining_disses)
        round_num = 1

        while True:
            print(f"\n  🎤 Round {round_num} — Drop teri line:")
            user_line = input("  Tu: ").strip()

            if not user_line:
                print("  ⚠  Chup rehna diss nahi hai. Kuch bol.")
                continue

            if user_line.lower() in ["exit", "quit", "stop"]:
                slow_print("\n  🏳️  Tune forfeit kiya. Bold choice. AI respects cowardice as a survival strategy.")
                break

            # Refill if we've used all disses
            if not remaining_disses:
                remaining_disses = self.DISSES.copy()
                random.shuffle(remaining_disses)
                print("\n  🔁 (AI reloading the clip — tera toh abhi start hua tha...)")

            diss = remaining_disses.pop()
            taunt = random.choice(self.COMEBACK_TAUNTS)

            print(f"\n  {taunt}")
            slow_print(f"  🤖 AI: {diss}", delay=0.025)

            round_num += 1

            if not ask_continue("Aur lega? (agar himmat hai toh)"):
                slow_print("\n  🎤 AI drops the mic. GG bhai, GG.")
                break

# ─────────────────────────────────────────────────────────────────────────────
#  GAME 5 — ANTAKSHARI  (expanded song DB)
# ─────────────────────────────────────────────────────────────────────────────

class Antakshari:
    """
    Antakshari — turn-based song game.

    Rules:
      1. User enters a song name (or any text).
      2. System extracts the LAST valid English alphabet character.
      3. System picks a song from its A-Z database starting with that letter.
      4. The letter of that song's last character becomes the next challenge.
      5. Loop continues until user exits.

    [ASSET HOOK] Each letter maps to a list of (song_name, clip_path) tuples.
    When integrated into a voice/GUI system:
      - Call play_clip(clip_path) to trigger audio playback on the mirror.
      - Display song metadata (name, film, artist) on screen.
    Replace clip_path placeholders with real audio file paths.
    """

    # ── EXPANDED SONG DATABASE ──
    # Format: letter → list of (song_name, film/album, clip_path_placeholder)
    # [ASSET HOOK] Replace "assets/antakshari/X_songname.mp3" with real audio files
    SONGS = {
        "A": [
            ("Ae Dil Hai Mushkil",        "ADHM",             "assets/antakshari/A_ae_dil.mp3"),
            ("Apna Time Aayega",           "Gully Boy",        "assets/antakshari/A_apna_time.mp3"),
            ("Abhi Mujh Mein Kahin",       "Agneepath",        "assets/antakshari/A_abhi_mujh.mp3"),
            ("Agar Tum Saath Ho",          "Tamasha",          "assets/antakshari/A_agar_tum.mp3"),
            ("Aaj Ki Raat",                "Don",              "assets/antakshari/A_aaj_ki_raat.mp3"),
            ("Aankhon Ki Gustakhiyan",     "Hum Dil De Chuke", "assets/antakshari/A_aankhon.mp3"),
            ("Arijit Singh Medley",        "Various",          "assets/antakshari/A_arijit.mp3"),
            ("Aashiq Banaya Aapne",        "Aashiq Banaya",    "assets/antakshari/A_aashiq.mp3"),
            ("Aaj Phir",                   "Hate Story 2",     "assets/antakshari/A_aaj_phir.mp3"),
            ("Akhiyaan",                   "Akhiyaan",         "assets/antakshari/A_akhiyaan.mp3"),
        ],
        "B": [
            ("Badtameez Dil",              "Yeh Jawaani",      "assets/antakshari/B_badtameez.mp3"),
            ("Balam Pichkari",             "Yeh Jawaani",      "assets/antakshari/B_balam.mp3"),
            ("Baar Baar Dekho",            "BARD",             "assets/antakshari/B_baar_baar.mp3"),
            ("Bulleya",                    "Sultan",           "assets/antakshari/B_bulleya.mp3"),
            ("Bekhayali",                  "Kabir Singh",      "assets/antakshari/B_bekhayali.mp3"),
            ("Baarish",                    "Half Girlfriend",  "assets/antakshari/B_baarish.mp3"),
            ("Bhool Bhulaiyaa",            "Bhool Bhulaiyaa",  "assets/antakshari/B_bhool.mp3"),
            ("Baby Ko Bass Pasand Hai",    "Sultan",           "assets/antakshari/B_baby_ko.mp3"),
            ("Bol Do Na Zara",             "Azhar",            "assets/antakshari/B_bol_do.mp3"),
            ("Binte Dil",                  "Padmaavat",        "assets/antakshari/B_binte.mp3"),
        ],
        "C": [
            ("Chaiyya Chaiyya",            "Dil Se",           "assets/antakshari/C_chaiyya.mp3"),
            ("Channa Mereya",              "Ae Dil Hai",       "assets/antakshari/C_channa.mp3"),
            ("Chittiyan Kalaiyan",         "Roy",              "assets/antakshari/C_chittiyan.mp3"),
            ("Chaleya",                    "Jawan",            "assets/antakshari/C_chaleya.mp3"),
            ("Chahun Main Ya Naa",         "Aashiqui 2",       "assets/antakshari/C_chahun.mp3"),
            ("Chhod Diya",                 "Bazaar",           "assets/antakshari/C_chhod.mp3"),
        ],
        "D": [
            ("Dilbaro",                    "Raazi",            "assets/antakshari/D_dilbaro.mp3"),
            ("Dil Dhadakne Do",            "DDD",              "assets/antakshari/D_dil_dhadakne.mp3"),
            ("Dard Karara",                "Dum Laga",         "assets/antakshari/D_dard.mp3"),
            ("Dastaan-E-Om Shanti Om",     "Om Shanti",        "assets/antakshari/D_dastaan.mp3"),
            ("Duniyaa",                    "Luka Chuppi",      "assets/antakshari/D_duniyaa.mp3"),
            ("Dil Hai Hindustani",         "Dil Hai Hind.",    "assets/antakshari/D_dil_hind.mp3"),
            ("Do Ghoont",                  "Ek Mini Katha",    "assets/antakshari/D_do_ghoont.mp3"),
            ("Dheeme Dheeme",              "Pati Patni",       "assets/antakshari/D_dheeme.mp3"),
        ],
        "E": [
            ("Ek Ladki Ko Dekha",          "1942 A Love Story","assets/antakshari/E_ek_ladki.mp3"),
            ("Enna Sona",                  "OK Jaanu",         "assets/antakshari/E_enna_sona.mp3"),
            ("Ek Ajnabee Haseena Se",      "Ajnabee",          "assets/antakshari/E_ek_ajnabee.mp3"),
            ("Ek Pal Ka Jeena",            "Kaho Na Pyaar Hai","assets/antakshari/E_ek_pal.mp3"),
        ],
        "F": [
            ("Falak Tak",                  "Tashan",           "assets/antakshari/F_falak.mp3"),
            ("Filhaal",                    "Single",           "assets/antakshari/F_filhaal.mp3"),
            ("Fitoor",                     "Fitoor",           "assets/antakshari/F_fitoor.mp3"),
        ],
        "G": [
            ("Galliyan",                   "Ek Villain",       "assets/antakshari/G_galliyan.mp3"),
            ("Gerua",                      "Dilwale",          "assets/antakshari/G_gerua.mp3"),
            ("Ghar Se Nikalte Hi",         "Meri Pyaari",      "assets/antakshari/G_ghar_se.mp3"),
            ("Ghungroo",                   "War",              "assets/antakshari/G_ghungroo.mp3"),
            ("Gali Gali",                  "KGF Chapter 1",    "assets/antakshari/G_gali.mp3"),
            ("Garmi",                      "Street Dancer",    "assets/antakshari/G_garmi.mp3"),
        ],
        "H": [
            ("Hawayein",                   "Jab Harry Met",    "assets/antakshari/H_hawayein.mp3"),
            ("Humdard",                    "Ek Villain",       "assets/antakshari/H_humdard.mp3"),
            ("Humari Adhuri Kahani",       "HAK",              "assets/antakshari/H_humari.mp3"),
            ("Husn Hai Suhana",            "Coolie No 1",      "assets/antakshari/H_husn.mp3"),
            ("Hawa Banke",                 "Rustom",           "assets/antakshari/H_hawa.mp3"),
            ("High Rated Gabru",           "Fukrey Returns",   "assets/antakshari/H_high_rated.mp3"),
        ],
        "I": [
            ("Ik Vaari Aa",                "Raabta",           "assets/antakshari/I_ik_vaari.mp3"),
            ("Ilahi",                      "Yeh Jawaani",      "assets/antakshari/I_ilahi.mp3"),
            ("Ikk Kudi",                   "Udta Punjab",      "assets/antakshari/I_ikk_kudi.mp3"),
            ("Ishq Wala Love",             "SOTY",             "assets/antakshari/I_ishq_wala.mp3"),
        ],
        "J": [
            ("Janam Janam",                "Dilwale",          "assets/antakshari/J_janam.mp3"),
            ("Jeena Jeena",                "Badlapur",         "assets/antakshari/J_jeena.mp3"),
            ("Jo Bhi Main",                "Rockstar",         "assets/antakshari/J_jo_bhi.mp3"),
            ("Judaai",                     "Judaai",           "assets/antakshari/J_judaai.mp3"),
            ("Jee Ni Karda",               "Bharat",           "assets/antakshari/J_jee_ni.mp3"),
            ("Jab Tak Hai Jaan",           "JTHJ",             "assets/antakshari/J_jab_tak.mp3"),
        ],
        "K": [
            ("Kabira",                     "Yeh Jawaani",      "assets/antakshari/K_kabira.mp3"),
            ("Kal Ho Na Ho",               "KHNH",             "assets/antakshari/K_kal_ho.mp3"),
            ("Khairiyat",                  "Chhichhore",       "assets/antakshari/K_khairiyat.mp3"),
            ("Kesariya",                   "Brahmastra",       "assets/antakshari/K_kesariya.mp3"),
            ("Kuch Toh Hua Hai",           "SOTY",             "assets/antakshari/K_kuch_toh.mp3"),
            ("Kalank",                     "Kalank",           "assets/antakshari/K_kalank.mp3"),
            ("Kun Faya Kun",               "Rockstar",         "assets/antakshari/K_kun_faya.mp3"),
        ],
        "L": [
            ("Lag Ja Gale",                "Woh Kaun Thi",     "assets/antakshari/L_lag_ja.mp3"),
            ("Laal Ishq",                  "Ram-Leela",        "assets/antakshari/L_laal.mp3"),
            ("Luka Chuppi",                "Rang De Basanti",  "assets/antakshari/L_luka.mp3"),
            ("Lo Maan Liya",               "Raaz Reboot",      "assets/antakshari/L_lo_maan.mp3"),
            ("Lehra Do",                   "83",               "assets/antakshari/L_lehra_do.mp3"),
        ],
        "M": [
            ("Mast Magan",                 "2 States",         "assets/antakshari/M_mast.mp3"),
            ("Main Rang Sharbaton Ka",     "Phata Poster",     "assets/antakshari/M_main_rang.mp3"),
            ("Meri Aashiqui",              "Aashiqui 2",       "assets/antakshari/M_meri.mp3"),
            ("Manwa Laage",                "Happy New Year",   "assets/antakshari/M_manwa.mp3"),
            ("Maahi Ve",                   "Highway",          "assets/antakshari/M_maahi.mp3"),
            ("Mann Bharrya",               "Mann Bharrya",     "assets/antakshari/M_mann.mp3"),
            ("Mera Naam Tu",               "Zero",             "assets/antakshari/M_mera_naam.mp3"),
            ("Mit Jaayenge",               "Jubin Nautiyal",   "assets/antakshari/M_mit_jaayenge.mp3"),
        ],
        "N": [
            ("Naina Da Kya Kasoor",        "Andhadhun",        "assets/antakshari/N_naina.mp3"),
            ("Naach Meri Jaan",            "Tubelight",        "assets/antakshari/N_naach.mp3"),
            ("Nazm Nazm",                  "Bareilly",         "assets/antakshari/N_nazm.mp3"),
            ("Nachde Ne Saare",            "Baar Baar Dekho",  "assets/antakshari/N_nachde.mp3"),
            ("Noor E Khuda",               "My Name Is Khan",  "assets/antakshari/N_noor.mp3"),
        ],
        "O": [
            ("O Saathi",                   "Baaghi 2",         "assets/antakshari/O_saathi.mp3"),
            ("Oh Humsafar",                "Single",           "assets/antakshari/O_humsafar.mp3"),
            ("O Re Piya",                  "Aaja Nachle",      "assets/antakshari/O_re_piya.mp3"),
            ("Oh Ho Ho Ho",                "Happy Hardy",      "assets/antakshari/O_oh_ho.mp3"),
        ],
        "P": [
            ("Phir Bhi Tumko Chaahunga",   "Half Girlfriend",  "assets/antakshari/P_phir_bhi.mp3"),
            ("Pehla Nasha",                "Jo Jeeta",         "assets/antakshari/P_pehla.mp3"),
            ("Pashmina",                   "Fitoor",           "assets/antakshari/P_pashmina.mp3"),
            ("Pyaar Hota Kayi Baar Hai",   "Sitara",           "assets/antakshari/P_pyaar_hota.mp3"),
            ("Pachtaoge",                  "Single",           "assets/antakshari/P_pachtaoge.mp3"),
            ("Proper Patola",              "Namaste England",  "assets/antakshari/P_proper.mp3"),
        ],
        "Q": [
            ("Qismat",                     "Qismat",           "assets/antakshari/Q_qismat.mp3"),
            ("Qismat 2",                   "Qismat 2",         "assets/antakshari/Q_qismat2.mp3"),
        ],
        "R": [
            ("Raataan Lambiyan",           "Shershaah",        "assets/antakshari/R_raataan.mp3"),
            ("Rockstar",                   "Rockstar",         "assets/antakshari/R_rockstar.mp3"),
            ("Ranjha",                     "Shershaah",        "assets/antakshari/R_ranjha.mp3"),
            ("Raabta",                     "Raabta",           "assets/antakshari/R_raabta.mp3"),
            ("Rabba Mere",                 "Agneepath",        "assets/antakshari/R_rabba.mp3"),
            ("Roke Na Ruke Naina",         "Badrinath Ki D.",  "assets/antakshari/R_roke_na.mp3"),
        ],
        "S": [
            ("Sooraj Dooba Hai",           "Roy",              "assets/antakshari/S_sooraj.mp3"),
            ("Safar",                      "Jab Harry Met",    "assets/antakshari/S_safar.mp3"),
            ("Sunn Raha Hai",              "Aashiqui 2",       "assets/antakshari/S_sunn.mp3"),
            ("Shayad",                     "Love Aaj Kal",     "assets/antakshari/S_shayad.mp3"),
            ("Senorita",                   "Zindagi Na Milegi","assets/antakshari/S_senorita.mp3"),
            ("Satranga",                   "Animal",           "assets/antakshari/S_satranga.mp3"),
            ("Saware",                     "Phantom",          "assets/antakshari/S_saware.mp3"),
            ("Sajni",                      "Laapataa Ladies",  "assets/antakshari/S_sajni.mp3"),
            ("Sun Sathiya",                "ABCD 2",           "assets/antakshari/S_sun_sathiya.mp3"),
        ],
        "T": [
            ("Tujhe Kitna Chahne Lage",    "Kabir Singh",      "assets/antakshari/T_tujhe.mp3"),
            ("Tum Hi Aana",                "Marjaavaan",       "assets/antakshari/T_tum_hi.mp3"),
            ("Teri Mitti",                 "Kesari",           "assets/antakshari/T_teri_mitti.mp3"),
            ("Tu Hi Yaar Mera",            "Pataakha",         "assets/antakshari/T_tu_hi_yaar.mp3"),
            ("Tere Bin",                   "Bas Ek Pal",       "assets/antakshari/T_tere_bin.mp3"),
            ("Taare Gin",                  "Hichki",           "assets/antakshari/T_taare.mp3"),
            ("Tum Se Hi",                  "Jab We Met",       "assets/antakshari/T_tum_se.mp3"),
            ("Tenu Suit Suit Karda",       "Hindi Medium",     "assets/antakshari/T_suit.mp3"),
        ],
        "U": [
            ("Udd Jaa Kaale Kaawa",        "Gadar",            "assets/antakshari/U_udd_jaa.mp3"),
            ("Uff Teri Ada",               "Karthik Calling",  "assets/antakshari/U_uff.mp3"),
            ("Unbelievable",               "B Praak",          "assets/antakshari/U_unbelievable.mp3"),
            ("Ude Dil Befikre",            "Befikre",          "assets/antakshari/U_ude.mp3"),
        ],
        "V": [
            ("Vaaste",                     "Single",           "assets/antakshari/V_vaaste.mp3"),
            ("Ve Maahi",                   "Kesari",           "assets/antakshari/V_ve_maahi.mp3"),
            ("Vaseegara",                  "Minnale",          "assets/antakshari/V_vaseegara.mp3"),
        ],
        "W": [
            ("Woh Ladki Jo",               "Dil To Pagal",     "assets/antakshari/W_woh_ladki.mp3"),
            ("Wait",                       "B Praak",          "assets/antakshari/W_wait.mp3"),
            ("Woh Pehli Baar",             "Pyaar Mein",       "assets/antakshari/W_woh_pehli.mp3"),
        ],
        "X": [
            # Rare letter — system falls back to nearby letter automatically
        ],
        "Y": [
            ("Yaar Naa Miley",             "Kick",             "assets/antakshari/Y_yaar.mp3"),
            ("Yeh Raatein",                "Raaz",             "assets/antakshari/Y_yeh_raatein.mp3"),
            ("Yeh Dil Deewana",            "Pardes",           "assets/antakshari/Y_yeh_dil.mp3"),
            ("Yeh Tune Kya Kiya",          "Once Upon A Time", "assets/antakshari/Y_yeh_tune.mp3"),
            ("Yeh Aaina",                  "Aaina",            "assets/antakshari/Y_yeh_aaina.mp3"),
        ],
        "Z": [
            ("Zara Si Dil Mein",           "Jannat",           "assets/antakshari/Z_zara.mp3"),
            ("Zehnaseeb",                  "Hasee Toh",        "assets/antakshari/Z_zehnaseeb.mp3"),
            ("Zara Zara",                  "RHTDM",            "assets/antakshari/Z_zara_zara.mp3"),
            ("Zindagi Do Pal Ki",          "Kites",            "assets/antakshari/Z_zindagi.mp3"),
        ],
    }

    def play_clip_hook(self, song_name: str, film: str, clip_path: str):
        """
        [ASSET HOOK] Replace this method body with actual audio playback.
        In voice/GUI mode:
          - pygame.mixer.music.load(clip_path) → .play()
          - Or call OS audio player subprocess
          - Display metadata on mirror screen
        """
        print(f"\n  🎵 Now Playing  : {song_name}")
        print(f"     Film/Album   : {film}")
        print(f"     [AUDIO HOOK] : Would play → {clip_path}")

    def extract_last_alpha(self, text: str) -> str | None:
        """Extract the last English alphabet character from input, uppercased."""
        for ch in reversed(text.strip()):
            if ch.isalpha() and ch.isascii():
                return ch.upper()
        return None

    def get_song_for_letter(self, letter: str):
        """
        Find a random song whose name starts with `letter`.
        Falls back by scanning nearby letters if the target is empty (e.g. X).
        Returns (song_name, film, clip_path) or None.
        """
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        start_idx = alphabet.index(letter) if letter in alphabet else 0

        # Try the target letter first, then scan forward, then backward
        candidates = [letter] + list(alphabet[start_idx+1:]) + list(alphabet[:start_idx])
        for candidate in candidates:
            songs = self.SONGS.get(candidate, [])
            if songs:
                return random.choice(songs), candidate
        return None, None

    def run(self):
        banner("ANTAKSHARI 🎶", "🎵")
        slow_print("  Rules: Tu ek gaana bol → AI woh gaana bolega jiska pehla letter tera gaana khatam karta hai.")
        print("  (Type 'exit' karne pe game khatam)\n")

        round_num    = 1
        prev_letter  = None   # The letter the user MUST start with

        while True:
            if prev_letter:
                print(f"\n  🔤 Tera gaana shuru hona chahiye:  *** {prev_letter} *** se")
            else:
                print("\n  🎤 Koi bhi gaane se shuru kar — jaa!")

            print(f"  📍 Tera Turn (Round {round_num})")
            user_song = input("  Tu: ").strip()

            if not user_song:
                print("  ⚠  Kuch toh bol bhai — gaana bata!")
                continue

            if user_song.lower() in ["exit", "quit", "stop"]:
                slow_print("\n  🎶 Antakshari khatam. Gaane toh hamesha rehte hain.")
                break

            # Validate user's song starts with the required letter
            first_alpha = None
            for ch in user_song:
                if ch.isalpha() and ch.isascii():
                    first_alpha = ch.upper()
                    break

            if prev_letter and first_alpha != prev_letter:
                print(f"  ❌ Tera gaana '{prev_letter}' se shuru hona chahiye — dobara try kar!")
                continue

            # Extract last letter of user's song
            last_letter = self.extract_last_alpha(user_song)
            if not last_letter:
                print("  ⚠  Valid letter nahi mila. English gaane ka naam bata.")
                continue

            print(f"\n  ✅ Got it! Tere gaane ka aakhri letter → '{last_letter}'")
            print(f"  🤖 AI '{last_letter}' se gaana choose kar raha hai...")
            time.sleep(0.8)

            result, actual_letter = self.get_song_for_letter(last_letter)
            if not result:
                slow_print(f"  😅 AI ke paas '{last_letter}' se gaana nahi — AI passes! Teri dobara baari.")
                prev_letter = None
            else:
                song_name, film, clip_path = result
                if actual_letter != last_letter:
                    print(f"  ('{last_letter}' pe gaana nahi mila, fallback '{actual_letter}' pe)")

                self.play_clip_hook(song_name, film, clip_path)  # [ASSET HOOK]

                # Next player must start with the last letter of AI's song
                next_required = self.extract_last_alpha(song_name)
                prev_letter = next_required
                if next_required:
                    print(f"\n  ➡  Tera agla gaana shuru hona chahiye:  *** {next_required} *** se")

            round_num += 1
            if not ask_continue("Antakshari jaari rakhen"):
                slow_print("\n  🎵 Thanks for playing! Gaana kabhi band mat karna.")
                break

# ─────────────────────────────────────────────────────────────────────────────
#  GAME MANAGER — Central Controller
# ─────────────────────────────────────────────────────────────────────────────

class GameManager:
    """
    Central hub controller.
    Displays menu, routes to games, loops back after each game session.
    Designed to be voice/GUI extensible — swap input() calls with
    voice_listen() or GUI button callbacks without touching game logic.
    """

    GAMES = {
        "1": ("Never Have I Ever",        "🙈",  NeverHaveIEver),
        "2": ("Truth or Dare",            "🎭",  TruthOrDare),
        "3": ("Diss Battle",              "🎤",  DissBattle),
        "4": ("Antakshari",               "🎵",  Antakshari),
        "0": ("Exit",                     "🚪",  None),
    }

    def display_menu(self):
        clear()
        width = 60
        print("\n" + "█" * width)
        print("█" + " " * (width - 2) + "█")
        print("█" + "    🎮  SMART MIRROR — GAMES HUB  🎮    ".center(width - 2) + "█")
        print("█" + " " * (width - 2) + "█")
        print("█" * width)
        print()
        for key, (name, emoji, _) in self.GAMES.items():
            if key == "0":
                print()
            print(f"    [{key}]  {emoji}  {name}")
        print()
        print("─" * width)

    def run(self):
        """Main loop — show menu, route to game, repeat until exit."""
        slow_print("\n  🪞 Smart Mirror Games Hub load ho raha hai...", delay=0.02)
        time.sleep(0.5)

        while True:
            self.display_menu()
            choice = prompt("Game choose karo (0-5):", list(self.GAMES.keys()))

            if choice == "0":
                slow_print("\n  👋 Chal bye! Wapas aana jab haarna ho.")
                sys.exit(0)

            name, emoji, GameClass = self.GAMES[choice]

            if GameClass is None:
                break

            # Instantiate and run the selected game
            game = GameClass()
            try:
                game.run()
            except KeyboardInterrupt:
                print("\n\n  ⚠  Game interrupt hua. Menu pe wapas ja raha hoon...")

            print("\n")
            input("  ENTER dabao main menu pe wapas jaane ke liye...")

# ─────────────────────────────────────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        manager = GameManager()
        manager.run()
    except KeyboardInterrupt:
        print("\n\n  👋 Games Hub se nikal gaya. Bye bhai!")
        sys.exit(0)