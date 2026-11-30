"""
╔══════════════════════════════════════════════════════╗
║       🔮 SHEESHA-E-NASEEB — THE MAGIC MIRROR 🔮     ║
║        Future Reading Generator  |  Hinglish Mode    ║
╚══════════════════════════════════════════════════════╝

HOW IT WORKS:
  Pehla number  →  PAST   (kya hua tha tere saath)
  Doosra number →  PRESENT (abhi kya chal raha hai)
  Teesra number →  FUTURE  (kya hone wala hai)
  
  Teen lines milke ek chaotic, poetic reading banate hain.
  Har baar alag — seedha teri kismat se.
"""

import random
import time
import sys
import os

# ═══════════════════════════════════════════════════════════
#  PAST LINES  — n1 se milta hai  (jo ho chuka)
#  Each entry: a string with {n} placeholder for the number
# ═══════════════════════════════════════════════════════════

PAST_LINES = [
    "Pichle {n} dino mein tune {n} baar socha tha 'aaj se pakka'",
    "Tune {n} chapters padhne ka plan banaya tha pichli raat",
    "{n} baar teri alarm baji, tune {n} baar snooze kiya",
    "Teri pichle {n} din ki sleep schedule ek crime hai",
    "Tune pichle semester {n}% attendance maintain ki — sheesha shocked tha",
    "{n} reels dekh ke socha tha 'bas ek aur' — woh {n} ghante baad bhi chal raha tha",
    "Tune apne crush ko sirf {n} baar dekha — ya {n} baar stalk kiya, matter of perspective",
    "Pichle {n} dino mein tune {n} plans banaye aur {n}% follow kiya",
    "Teri {n}th deadline pe bhi tu late tha — pattern clear hai",
    "{n} assignments pending the aur tune tab bhi reel scroll ki",
    "Tune {n} baar apne best friend ko bola 'bhai kal milte hain'",
    "Tera GPA {n} nahi tha, lekin tu pretend karta tha ki sab theek hai",
    "Tune {n} motivational videos dekhe lekin ek bhi kaam nahi kiya",
    "{n} baar socha tha placement prep karni hai — aaj bhi wahi soch raha hai",
    "Hostel mein pichle {n} din tune mess ka khana khaya aur {n} baar complain ki",
    "Tune {n} log ke saath plans banaye jo {n}% cancel ho gaye",
    "Pichla {n} din ka screen time report aaya tha — tune delete kar diya",
    "Teri {n} saal purani procrastination ki habit abhi bhi alive hai",
]

# ═══════════════════════════════════════════════════════════
#  PRESENT LINES  — n2 se milta hai  (abhi kya ho raha)
# ═══════════════════════════════════════════════════════════

PRESENT_LINES = [
    "aur abhi {n} baje bhi teri aankhein phone pe hain",
    "aur is waqt teri battery {n}% pe hai — charger door hai",
    "aur abhi {n} unread notifications teri wait kar rahi hain",
    "lekin abhi bhi {n}% energy Instagram pe ja rahi hai",
    "aur is waqt tu {n} assignments ki jagah yeh reading dekh raha hai",
    "aur tera dil abhi {n}% confused hai",
    "lekin sheesha dekh raha hai — abhi {n} kaam pending hain",
    "aur abhi teri neend {n} ghante ki deficit mein chal rahi hai",
    "aur is waqt {n} log tere baare mein kuch soch rahe hain — tu nahi jaanta",
    "aur abhi teri coffee thandi ho chuki hai {n} minute pehle",
    "lekin tera present {n}% 'bas thoda aur time chahiye' pe chal raha hai",
    "aur is waqt tera crush {n}% unaware hai ki tu exist bhi karta hai",
    "lekin {n} log abhi bhi tujh pe believe karte hain — sheesha mein dekha",
    "aur abhi {n} minute mein kuch important hone wala hai — teri nazar kahaan hai",
    "lekin abhi bhi teri potential ka {n}% sota pada hai",
    "aur is waqt tera best friend bhi exactly yahi kar raha hai — {n}% similarity",
    "aur {n} decisions hain jo tu kal pe daal raha hai",
    "lekin mirror dekh raha hai — aaj bhi {n} chances waste ho rahe hain",
]

# ═══════════════════════════════════════════════════════════
#  FUTURE LINES  — n3 se milta hai  (kya hone wala hai)
# ═══════════════════════════════════════════════════════════

FUTURE_LINES = [
    "Aane wale {n} dino mein ek plot twist aayega — teri taiyaari nahi hai.",
    "{n} ghante baad ek notification aayega jo teri raat barbaad kar dega.",
    "Agle {n} ghante mein tu khud se {n} jhootey waade karega.",
    "Destiny bol rahi hai: {n} din baad ek chance aayega — tu so raha hoga.",
    "Ek email aayega {n} dino mein — 'Unfortunately...' se shuroo hoga. Mirror sympathetic hai.",
    "{n} saal baad tu yeh moment yaad karega aur hasega. Ya royega. Sheesha 50-50 bol raha hai.",
    "Agle {n} ghante tere liye decisive hain — teri chai bhi thandi ho jaayegi.",
    "Kuch toh hoga {n} din baad — mirror clear nahi bata sakta, Mercury retrograde mein hai.",
    "{n} din ke andar ek conversation hogi jo sab badal degi — ya nahi bhi hogi.",
    "Teri placement {n} mahine door hai — aur tu abhi bhi 'time hai' wali phase mein hai.",
    "Agle {n} dino mein {n} log tujhe yaad karenge — ek tere crush bhi honge. Shayad.",
    "Koi {n} din mein tujhe ek advice dega — sun lena, warna {n} saal baad pachtaayega.",
    "{n} ghante baad teri neend mein ek dream aayega jisme sab sorted tha — waking up will hurt.",
    "Mirror predict kar raha hai: {n} din mein ek maggi khayega aur life better feel hogi.",
    "Aane wale {n} din test karenge ki teri friendship real hai ya sirf notes wali.",
    "Kuch {n} din mein hoga — teri diary mein nahi likha, teri destiny mein hai.",
    "{n} dino ke andar tu ek decision lega jo puri zindagi yaad rahega. Soch ke lena — ya mat soch, tu karega kya tha.",
    "Agle {n} ghante mein {n} kaam hone the — sheesha jaanta hai kya hoga. Tu bhi jaanta hai.",
]

# ═══════════════════════════════════════════════════════════
#  CHAOS CONNECTORS — past + present + future ko jodte hain
#  Dramatically, poetically, and with maximum chaotic energy
# ═══════════════════════════════════════════════════════════

CONNECTORS = [
    "...",
    " — aur yahi toh teri tragedy hai —",
    " — sheesha ne sab dekha, sab record kiya —",
    " — isliye toh mirror ro raha hai —",
    " — yeh coincidence nahi, yeh teri kismat hai —",
    " — stars yahi bol rahe the, tu sun nahi raha tha —",
    " — teri destiny ne WhatsApp pe bhi message kiya tha, tune dekha nahi —",
    " — cosmic forces agree kar rahe hain —",
    " — teri naani ko bhi pata tha —",
    " — Mercury retrograde mein tha, blame karo use —",
]

# ═══════════════════════════════════════════════════════════
#  CLOSING PUNCHES — reading ke baad ek final roast
# ═══════════════════════════════════════════════════════════

CLOSING_PUNCHES = [
    "Sheesha ne bola, baaki tu samajh.",
    "Mirror out. Teri destiny tumhare haath mein hai — theek se pakad.",
    "Yeh reading screenshot kar le. Proofs rakho.",
    "Sheesha ki 100% accuracy guarantee nahi — lekin teri procrastination ki hai.",
    "Jai ho. Assignment abhi bhi pending hai.",
    "Mirror ne jo dekha woh bata diya. Baaki teri marzi.",
    "Iss reading ka print nikaal aur apni wall pe laga — reminder.",
    "Sheesha ab khamosh hai. Tujhe sochna chahiye.",
    "Yeh padh ke jo feel hua na — wahi teri real reaction hai.",
    "Mirror off. Tu on reh — ek kaam kar aaj.",
    "Destiny ka invoice generate ho raha hai. Payment: ek productive din.",
    "Sheesha muskuraya, phir thoda roya. Teeno numbers sab bol dete hain.",
]

# ─────────────────────────────────────────────
#  UI HELPERS
# ─────────────────────────────────────────────

CRYSTAL_BALLS = ["🔮", "🌙", "⚡", "🌀", "💫", "🪬", "🌟", "🎱", "✨", "🫧", "🪩", "🌈"]

def clear():
    os.system('cls' if os.name == 'nt' else 'clear')

def slow_print(text, delay=0.028):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def dramatic_dots(msg, dots=6, delay=0.38):
    print(f"\n    {msg}", end="", flush=True)
    for _ in range(dots):
        time.sleep(delay)
        print(".", end="", flush=True)
    print()

def spinning_loader(msg="Teri teen zindagiyan decode ho rahi hain", cycles=3):
    frames = ["◐", "◓", "◑", "◒"]
    print()
    for i in range(cycles * len(frames)):
        sys.stdout.write(f"\r    {frames[i % len(frames)]}  {msg}...")
        sys.stdout.flush()
        time.sleep(0.15)
    sys.stdout.write(f"\r    ✅  {msg}... COMPLETE!              \n")
    sys.stdout.flush()

def get_number(prompt, lo=0, hi=99):
    while True:
        try:
            val = int(input(prompt))
            if lo <= val <= hi:
                return val
            print(f"    ⚠️  Arre bhai, {lo} aur {hi} ke beech mein bolna tha!")
        except ValueError:
            print("    ⚠️  Number chahiye, poetry baad mein!")

def fate_descriptor(score):
    tiers = [
        (10,  "💀 critical condition"),
        (22,  "🫠 suspicious AF"),
        (35,  "😐 average (expected)"),
        (48,  "🤔 thoda promising"),
        (60,  "😤 bold energy"),
        (73,  "🔥 powerful vibes"),
        (87,  "⚡ unstoppable (almost)"),
        (100, "👑 LEGENDARY (shayad)"),
    ]
    for ceiling, label in tiers:
        if score <= ceiling:
            return label
    return "👑 LEGENDARY"

def wrap_and_print(text, width=58, indent="    ", delay=0.022):
    words = text.split()
    line = indent
    for word in words:
        if len(line) + len(word) + 1 > width:
            slow_print(line.rstrip(), delay=delay)
            line = indent + word + " "
        else:
            line += word + " "
    if line.strip():
        slow_print(line.rstrip(), delay=delay)

# ═══════════════════════════════════════════════════════════
#  CORE READING ENGINE
# ═══════════════════════════════════════════════════════════

def generate_reading(n1, n2, n3):
    """
    n1 → PAST   → shapes the past line
    n2 → PRESENT → shapes the present line  
    n3 → FUTURE  → shapes the future line
    
    Seed = numbers + current second → same numbers give slightly
    different readings on different tries (destiny evolves!)
    """
    # Blend the seed with current time so same numbers ≠ same reading always
    time_salt = int(time.time()) % 97  # changes every ~97 seconds
    seed = (n1 * 9973 + n2 * 5381 + n3 * 3571 + time_salt * 113) % (10**9)
    rng = random.Random(seed)

    past_tmpl    = rng.choice(PAST_LINES)
    present_tmpl = rng.choice(PRESENT_LINES)
    future_tmpl  = rng.choice(FUTURE_LINES)
    connector1   = rng.choice(CONNECTORS)
    connector2   = rng.choice(CONNECTORS)
    closing      = rng.choice(CLOSING_PUNCHES)
    ball         = rng.choice(CRYSTAL_BALLS)

    past_line    = past_tmpl.replace("{n}", str(n1))
    present_line = present_tmpl.replace("{n}", str(n2))
    future_line  = future_tmpl.replace("{n}", str(n3))

    # Combine into one flowing reading
    full_reading = f"{past_line}{connector1} {present_line}{connector2} {future_line} {closing}"

    # Fate score: weighted blend of all three
    fate = (n1 * 11 + n2 * 17 + n3 * 7 + time_salt * 3) % 100

    return full_reading, past_line, present_line, future_line, closing, ball, fate


def display_reading(n1, n2, n3):
    dramatic_dots("    Past, present, future merge ho rahe hain", dots=5, delay=0.40)
    spinning_loader()
    time.sleep(0.3)

    full, past, present, future, closing, ball, fate = generate_reading(n1, n2, n3)
    desc = fate_descriptor(fate)

    print()
    print("    ╔════════════════════════════════════════════════════╗")
    slow_print(f"    ║  {ball}  SHEESHA BOLTA HAI                              ║", delay=0.010)
    print("    ╚════════════════════════════════════════════════════╝")
    print()

    # Show number meanings
    slow_print(f"    📖  {n1}  →  PAST     |  {n2}  →  PRESENT  |  {n3}  →  FUTURE", delay=0.018)
    print()
    print("    ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄")
    print()

    # Past
    slow_print("    ⏮  PAST  :", delay=0.03)
    wrap_and_print(f"  {past.capitalize()}.", delay=0.020)
    print()

    # Present
    slow_print("    ⏸  PRESENT  :", delay=0.03)
    wrap_and_print(f"  {present.strip().capitalize()}.", delay=0.020)
    print()

    # Future
    slow_print("    ⏭  FUTURE  :", delay=0.03)
    wrap_and_print(f"  {future}", delay=0.020)
    print()

    # Closing punch — the mirror's final word
    print("    ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄")
    slow_print(f"    🪞  {closing}", delay=0.035)
    print()
    print("    ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄")
    slow_print(f"    🎯  Fate Score  :  {fate}/100  —  {desc}", delay=0.018)
    slow_print(f"    🔢  Aura Total  :  {n1 + n2 + n3}  (tera cosmic fingerprint)", delay=0.018)
    print("    ══════════════════════════════════════════════════════")


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────

def main():
    clear()
    print()
    print("    ╔══════════════════════════════════════════════════════╗")
    print("    ║  ✨   S H E E S H A - E - N A S E E B   ✨         ║")
    print("    ║        The Magic Mirror of College Destiny           ║")
    print("    ╚══════════════════════════════════════════════════════╝")
    print()
    slow_print("    Swagat hai teri Mirror-e-Qismat mein, mere dost.", delay=0.04)
    slow_print("    Teen numbers — teen dimensions of teri zindagi btate hain.", delay=0.04)
    slow_print("    Pehla = PAST.  Doosra = PRESENT.  Teesra = FUTURE.", delay=0.04)
    slow_print("    Soch ke choose karna. Main Mirror hoon, mujhe sab pta h...... ya fir shayad nahi but tu choose kar yaara\n", delay=0.04)

    input("    ⏎  Press Enter jab tu ready ho... ")

    round_num = 1
    while True:
        print(f"\n    {'═' * 54}")
        print(f"\n    🌀  Reading #{round_num}  —  Teen numbers, ek poori kahaani.\n")

        n1 = get_number("    ⏮  Pehla  (PAST)     0–99 :  ")
        n2 = get_number("    ⏸  Doosra (PRESENT)  0–99 :  ")
        n3 = get_number("    ⏭  Teesra (FUTURE)   0–99 :  ")

        display_reading(n1, n2, n3)

        round_num += 1
        print()
        again = input("    Dobara try karna hai? (y/n) :  ").strip().lower()
        if again != 'y':
            print()
            slow_print("    Mirror band ho raha hai... lekin teri destiny abhi bhi open hai.", delay=0.04)
            slow_print("    (Assignment abhi bhi pending hai. Sheesha yaad dila ke ja raha hai.)", delay=0.04)
            print()
            print("    ✨  Alvida, mere confuse dost.  Khuda Hafiz.  ✨")
            print()
            break

if __name__ == "__main__":
    main()
