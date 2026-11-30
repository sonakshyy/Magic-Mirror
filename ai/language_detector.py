# """
# ai/language_detector.py — Detects response language from STT text.

# After speech_to_text._post_process() runs, text arriving here is always
# in Roman script (Devanagari has been transliterated). Detection is therefore
# purely Latin-alphabet based.

# Returns 'hi' (respond in Hindi/Hinglish) or 'en' (respond in English).
# """
# from __future__ import annotations

# import re
# import logging

# logger = logging.getLogger(__name__)

# # Devanagari block — if ANY survives transliteration, it's Hindi
# _DEVANAGARI = re.compile(r'[\u0900-\u097F]')

# # Strong Hindi-indicator words written in Roman script (Hinglish vocabulary)
# _HINDI_WORDS = {
#     # Question / discourse
#     "kya", "kyun", "kaise", "kaisa", "kaisi", "kaun", "kahan", "kab",
#     # Verbs / connectors
#     "hai", "hain", "tha", "thi", "the", "hoga", "hogi", "karo", "karo",
#     "batao", "bolo", "sun", "dekho", "jao", "aao",
#     # Negation / affirmation
#     "nahi", "nah", "haan", "bilkul",
#     # Pronouns
#     "mujhe", "mera", "meri", "tera", "teri", "uska", "uski",
#     "hum", "aap", "tum", "main",
#     # Common nouns
#     "khana", "pani", "ghar", "dost", "yaar", "bhai", "behen",
#     "mausam", "khabar", "samay", "din", "raat", "aaj", "kal",
#     # Commands / interjections
#     "theek", "accha", "acha", "shukriya", "dhanyawad", "chalo",
#     # Transliterated wake/command words
#     "wapas", "khelo", "sheesha", "mausam", "bhavishya",
# }


# def detect_language(text: str) -> str:
#     """
#     Return 'hi' if the text is Hindi/Hinglish, else 'en'.
#     Input is expected to be lower-case Roman script (post-transliteration).
#     """
#     if not text:
#         return "en"

#     # Devanagari remnants → definitely Hindi
#     if _DEVANAGARI.search(text):
#         return "hi"

#     # Count Hindi keyword hits
#     words      = re.findall(r'\b[a-z]+\b', text.lower())
#     hindi_hits = sum(1 for w in words if w in _HINDI_WORDS)

#     # Threshold: ≥2 Hindi words OR >30 % of total words
#     if hindi_hits >= 2 or (words and hindi_hits / len(words) > 0.30):
#         return "hi"

#     # langdetect as tiebreaker (optional dep — graceful fallback)
#     try:
#         from langdetect import detect
#         if detect(text) == "hi":
#             return "hi"
#     except Exception:
#         pass

#     return "en"

"""
ai/language_detector.py — Detects response language from STT text.

After speech_to_text._post_process() runs, text arriving here is always
in Roman script (Devanagari has been transliterated). Detection is therefore
purely Latin-alphabet based.

Returns 'hi' (respond in Hindi/Hinglish) or 'en' (respond in English).
"""
from __future__ import annotations

import re
import logging

logger = logging.getLogger(__name__)

# Devanagari block — if ANY survives transliteration, it's Hindi
_DEVANAGARI = re.compile(r'[\u0900-\u097F]')

# Filtered Hinglish vocabulary (Removed English homonyms like 'banana', 'bus', 'do', etc.)
_HINDI_WORDS = {
    # Postpositions / Particles
    "ka", "ki", "ke", "ko", "mein", "se", "pe", "par", "ne", "tak", "bhi", 
    "hi", "toh", "wala", "wali", "wale", "waala", "waali", "waale", "liye", 
    "saath", "baad", "pehle", "upar", "neeche", "andar", "bahar", "aage", "peeche", 
    "bina", "sirf", "bas",
    
    # Pronouns
    "main", "mujhe", "mujhko", "mera", "meri", "mere", "humara", "humari", "hamare", 
    "hum", "aap", "aapka", "aapki", "aapke", "aapko", "tum", "tumhara", "tumhari", 
    "tumhare", "tumhe", "tumko", "tera", "teri", "tere", "tu", "tujhe", "tujhko", 
    "woh", "vo", "voh", "uska", "uski", "uske", "use", "usse", "unka", "unki", 
    "unke", "unhe", "unhone", "yeh", "iska", "iski", "iske", "ise", "inhe", "inhone",
    
    # Question Words
    "kya", "kyun", "kyunki", "kaise", "kaisa", "kaisi", "kaun", "kauna", "kaunsa", 
    "kaunsi", "kahan", "kab", "kitna", "kitni", "kitne", "kidhar",
    
    # Common Verbs / Verb Forms (Filtered 'do', 'go', 'le', 'banana')
    "hai", "hain", "tha", "thi", "the", "hoga", "hogi", "honge", "hoke", "hua", 
    "hui", "hue", "ho", "hona", "kar", "karo", "karna", "karta", "karti", "karte", 
    "kiya", "kiye", "karoge", "karunga", "karungi", "jao", "jana", "jata", 
    "jati", "jate", "gaya", "gayi", "gaye", "aao", "aana", "aata", "aati", 
    "aate", "aaya", "aayi", "aaye", "lena", "leta", "leti", "lete", 
    "liya", "dena", "deta", "deti", "dete", "diya", "diye", "bol", 
    "bolo", "bolna", "bolta", "bolti", "bolte", "bola", "boli", "bole", "sun", 
    "suno", "sunna", "sunta", "sunti", "sunte", "suna", "suni", "sune", "dekh", 
    "dekho", "dekhna", "dekhta", "dekhti", "dekhte", "dekha", "dekhi", "dekhe", 
    "reh", "raho", "rehna", "rehta", "rehti", "rehte", "raha", "rahi", "rahe", 
    "baith", "baitho", "baithna", "baitha", "baithi", "chal", "chalo", "chalna", 
    "chalta", "chalti", "chalte", "chala", "chali", "khao", "khana", "khata", 
    "khati", "khate", "khaya", "khayi", "khaaye", "piyo", "peena", "peeta", 
    "peeti", "peete", "piya", "piyi", "banata", "banati", 
    "banate", "banaya", "banayi", "samjho", "samajhna", "samajhta", "samajhti", 
    "milna", "milta", "milti", "milte", "mila", "mili", "mile", "milega", "milegi", 
    "milenge", "chahiye", "chahta", "chahti", "chahte", "chahna", "sochna", 
    "sochta", "sochti", "likhna", "padhna", "khelna", "wapas", "khelo", "sheesha",
    "mausam", "bhavishya",
    
    # Negation / Affirmation / Interjections
    "nahi", "nahin", "na", "mat", "nah", "haan", "ha", "bilkul", "zaroor", "zarur", 
    "sahi", "galat", "thik", "theek", "accha", "acha", "achha", "arre", "oye", 
    "yaar", "bhai", "dost", "janu", "beta", "bete", "beti", "ji", "maafi", "shukriya", 
    "dhanyawad", "chup", "ruk", "ruko", "bata", "batao",
    
    # Common Nouns / Adjectives (Filtered 'bus', 'train', 'time', etc.)
    "ghar", "makaan", "kaam", "baat", "cheez", "tarah", "jagah", "waqt", "din", 
    "raat", "subah", "shaam", "dopahar", "aaj", "kal", "parso", "abhi", "jaldi", 
    "dheere", "thoda", "bahut", "zyada", "kam", "bura", "naya", "purana", "bada", 
    "chota", "lamba", "chhota", "pehla", "doosra", "teesra", "aakhri", "chai", 
    "pani", "khana", "dudh", "doodh", "roti", "chawal", "sabzi", "daal", "namak", 
    "mirch", "meetha", "khatta", "teekha", "garam", "thanda", "paisa", "rupiya", 
    "dukaan", "bazaar", "raasta", "sadak", "gaadi", "khabar",
    "mota", "patla", "gora", "kala", "lal", "neela", "peela", "hara", "safed", 
    "sundar", "badsurat", "tez", "dheema", "mushkil", "aasaan", "sasta", "mahanga", 
    "bhari", "halka", "khali", "bhara", "saaf", "ganda",
    
    # Connectors / Discourse
    "aur", "ya", "lekin", "magar", "phir", "isliye", "jab", "tab", "waisa", 
    "agar", "warna", "waise", "matlab", "yani", "seedha", "sidha",
    
    # Numbers / Time
    "ek", "teen", "char", "paanch", "chhe", "chhai", "saat", "aath", "nau", 
    "das", "gyarah", "barah", "tera", "chaudah", "pandrah", "solah", "satrah", 
    "atharah", "unnees", "bees", "pachaas", "sau", "kabhi", "hamesha", "aksar", 
    "turant", "pichle", "agle", "kuch", "sab", "poora"
}


def detect_language(text: str) -> str:
    """
    Return 'hi' if the text is Hindi/Hinglish, else 'en'.
    Input is expected to be lower-case Roman script (post-transliteration).
    """
    if not text:
        return "en"

    # Devanagari remnants → definitely Hindi
    if _DEVANAGARI.search(text):
        return "hi"

    # Count Hindi keyword hits
    words      = re.findall(r'\b[a-z]+\b', text.lower())
    hindi_hits = sum(1 for w in words if w in _HINDI_WORDS)

    # Threshold: ≥2 Hindi words OR >30 % of total words
    if hindi_hits >= 2 or (words and hindi_hits / len(words) > 0.30):
        return "hi"

    # langdetect as tiebreaker (optional dep — graceful fallback)
    try:
        from langdetect import detect
        if detect(text) == "hi":
            return "hi"
    except Exception:
        pass

    return "en"