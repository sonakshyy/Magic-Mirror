from __future__ import annotations
import os
import re
import sys
from dataclasses import dataclass
from typing import Optional
# Read .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# API keys
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

@dataclass
class Decision:
    kind: str
    original: str | list

    def format(self) -> str:
        if self.kind == "multi" and isinstance(self.original, list):
            # original is a list of (kind, original) tuples
            return "[" + ", ".join([f"{k} ({o})" for k, o in self.original]) + "]"
        return f"{self.kind} {self._wrap(self.original)}"

    @staticmethod
    def _wrap(text: str) -> str:
        return f"({text.strip()})"


# -------------------------
# Heuristic Fallback
# -------------------------
_REALTIME_KEYWORDS = {"today", "latest", "now", "current", "score", "scores", "weather", "stock", "price", "breaking", "live", "ticker", "news", "update"}
_AUTOMATION_KEYWORDS = {"open", "launch", "play", "download", "install", "run", "create", "write", "type", "send", "email", "automate", "click", "press", "start", "stop"}

_URL_PATTERN = re.compile(r"(https?://|www\.)")
_TIME_WORD_PATTERN = re.compile(r"\b(today|now|current|latest|recent|yesterday|tomorrow)\b", re.I)
_TASK_VERB_PATTERN = re.compile(r"\b(open|launch|play|run|create|download|install|send|write)\b", re.I)

def heuristic_decide(query: str) -> Decision:
    q = query.lower().strip()

    # Exit/goodbye detection
    if any(word in q for word in ["bye", "goodbye", "see you", "exit", "quit"]):
        return Decision("exit", query)

    # Play song/music detection (anywhere in the query)
    if "play" in q:
        # Multiple play
        if " and " in q or "," in q:
            items = [a.strip() for a in re.split(r"and|,", q) if "play" in a]
            return Decision("play", ", ".join(items) if items else query)
        # Try to extract what to play
        match = re.search(r"play\s+(.+)", q)
        if match:
            return Decision("play", match.group(1).strip())
        return Decision("play", query)

    # Open application or website (anywhere in the query)
    if "open" in q or "launch" in q:
        # Multiple open
        if " and " in q or "," in q:
            apps = [a.strip() for a in re.split(r"and|,", q) if "open" in a or "launch" in a]
            return Decision("open", ", ".join(apps) if apps else query)
        match = re.search(r"(open|launch)\s+(.+)", q)
        if match:
            return Decision("open", match.group(2).strip())
        return Decision("open", query)

    # Close application or website (anywhere in the query)
    if "close" in q:
        if " and " in q or "," in q:
            apps = [a.strip() for a in re.split(r"and|,", q) if "close" in a]
            return Decision("close", ", ".join(apps) if apps else query)
        match = re.search(r"close\s+(.+)", q)
        if match:
            return Decision("close", match.group(1).strip())
        return Decision("close", query)

    # Generate image
    if "generate image" in q or "create image" in q or "draw" in q:
        match = re.search(r"(generate|create|draw)\s+(?:an?|the)?\s*image(?:\s+of)?\s*(.+)", q)
        if match:
            return Decision("generate image", match.group(2).strip())
        return Decision("generate image", query)

    # Reminder
    if "remind me" in q or "set a reminder" in q or "reminder" in q:
        return Decision("reminder", query)

    # System tasks
    if any(word in q for word in ["mute", "unmute", "volume up", "volume down", "increase volume", "decrease volume"]):
        return Decision("system", query)

    # Content generation
    if any(word in q for word in ["write", "compose", "draft", "make", "create"]) and any(word in q for word in ["email", "application", "code", "story", "content", "letter"]):
        return Decision("content", query)

    # Google search
    if "search google" in q or ("google" in q and "search" in q):
        return Decision("google search", query)

    # YouTube search
    if "search youtube" in q or ("youtube" in q and "search" in q):
        return Decision("youtube search", query)

    # Realtime: news, weather, stocks, scores, etc.
    if any(word in q for word in ["news", "weather", "score", "scores", "stock", "price", "update", "headline", "current", "latest", "now", "today", "breaking", "live", "ticker"]):
        return Decision("realtime", query)

    # If nothing else matches, default to general
    return Decision("general", query)


# -------------------------
# Model-based classification (preamble)
# -------------------------
def model_classify_with_cohere(query: str, model: str = "large") -> Optional[Decision]:
    if not COHERE_API_KEY:
        return None
    try:
        import cohere
        co = cohere.Client(COHERE_API_KEY)
        preamble = """
You are a very accurate Decision-Making Model, which decides what kind of a query is given to you.
You will decide whether a query is a 'general' query, a 'realtime' query, or is asking to perform any task or automation like 'open facebook, instagram', 'can you write a application and open it in notepad'.
*** Do not answer any query, just decide what kind of query is given to you. ***

-> Respond with 'general (query)' if a query can be answered by a language model (conversational AI chatbot) and does not require up-to-date or live information. General queries include:
    - Factual questions about history, science, or general knowledge: "Who is Albert Einstein?", "What is photosynthesis?", "Define gravity."
    - Explanations, definitions, or advice: "How can I study more effectively?", "Explain quantum computing.", "What is the meaning of life?"
    - Personal or conversational statements: "Hello, how are you?", "Tell me a joke.", "Thanks for your help."
    - Questions about time, date, or general facts: "What is the capital of France?", "What is Python programming language?", "Who was Akbar?"
    - Incomplete or ambiguous queries: "Who is he?", "What's his net worth?", "Tell me more about him."
    - Example queries and responses:
        - Query: "Who is Elon Musk?" → general (Who is Elon Musk?)
        - Query: "Tell me a joke." → general (Tell me a joke.)
        - Query: "What is the capital of Japan?" → general (What is the capital of Japan?)
        - Query: "How do I improve my memory?" → general (How do I improve my memory?)
        - Query: "Who was Akbar?" → general (Who was Akbar?)
        - Query: "What is the time?" → general (What is the time?)
        - Query: "Thanks, I really liked it." → general (Thanks, I really liked it.)

-> Respond with 'realtime (query)' if a query requires up-to-date, live, or current information that changes frequently or is only available from real-world sources, APIs, or the internet. 
Realtime queries often include but are not limited to:
    - **Weather and Temperature:** "what is the weather today?", "current temperature in Delhi", "is it raining now?", "temperature in New York right now", "humidity in Mumbai", "weather forecast for tomorrow", "how hot is it in Dubai?", "is it snowing in Toronto?", "air quality index today"
    - **News:** "latest news", "breaking news", "what's happening now?", "today's headlines", "recent updates on elections", "news update"
    - **Sports:** "live cricket score", "current football scores", "who won the match today?", "NBA results now", "tennis match live"
    - **Stocks/Finance:** "current stock price of Apple", "bitcoin price now", "market updates", "exchange rate today", "gold price today"
    - **Trends/Events:** "what's trending now?", "recent earthquake", "COVID-19 cases today", "traffic update", "festival dates this year"
    - **Other signals:** Any query with words like: today, now, current, latest, recent, live, breaking, update, headline, forecast, statistics, report, alert, trend, stats, temperature, humidity, market, ticker, scores, price, weather, news, exchange rate, air quality, pollution, rainfall, snow, heatwave, cold wave, sunrise, sunset.
    - Example queries and responses:
        - Query: "What is the weather in New York right now?" → realtime (What is the weather in New York right now?)
        - Query: "Show me the latest news headlines." → realtime (Show me the latest news headlines.)
        - Query: "Current bitcoin price" → realtime (Current bitcoin price)
        - Query: "Live football scores" → realtime (Live football scores)
        - Query: "COVID-19 cases today" → realtime (COVID-19 cases today)
        - Query: "Who is the president of the USA now?" → realtime (Who is the president of the USA now?)
        - Query: "Stock market update" → realtime (Stock market update)
        - Query: "Breaking news" → realtime (Breaking news)
        - Query: "What is trending on Twitter today?" → realtime (What is trending on Twitter today?)
        - Query: "Temperature in Paris right now" → realtime (Temperature in Paris right now)
        - Query: "Air quality index in Beijing" → realtime (Air quality index in Beijing)
        - Query: "Is it raining in London?" → realtime (Is it raining in London?)
        - Query: "Humidity in Singapore today" → realtime (Humidity in Singapore today)
        - Query: "Weather forecast for tomorrow" → realtime (Weather forecast for tomorrow)

-> Respond with 'open (application name or website name)' if a query is asking to open any application or website.
    - Example: "open facebook and instagram" → open facebook, open instagram
    - Example: "open instagram and snapchat" → open instagram, open snapchat
    - Example: "open whatsapp, telegram and discord" → open whatsapp, open telegram, open discord
    - Example: "can you open notepad and calculator" → open notepad, open calculator
    - Example: "please open chrome, edge, and firefox" → open chrome, open edge, open firefox

-> Respond with 'close (application name)' if a query is asking to close any application or website.
    - Example: "close facebook and youtube" → close facebook, close youtube
    - Example: "close instagram and snapchat" → close instagram, close snapchat
    - Example: "close notepad, calculator and paint" → close notepad, close calculator, close paint
    - Example: "please close chrome and edge" → close chrome, close edge

-> Respond with 'play (song name)' if a query is asking to play any song.
    - Example: "please play afsanay on youtube" → play afsanay
    - Example: "play despacito" → play despacito
    - Example: "play music" → play music
    - Example: "play the next song" → play the next song
    - Example: "play shape of you and faded" → play shape of you, play faded

-> Respond with 'generate image (image prompt)' if a query is requesting to generate an image.
    - Example: "generate a image of a dog" → generate image of a dog
    - Example: "create image of a sunset" → generate image of a sunset
    - Example: "draw a cat" → generate image of a cat

-> Respond with 'reminder (datetime with message)' if a query is requesting to set a reminder.
    - Example: "remind me to call mom at 8pm" → reminder call mom at 8pm
    - Example: "set a reminder for meeting tomorrow at 10am" → reminder meeting tomorrow at 10am

-> Respond with 'system (task name)' if a query is asking to mute, unmute, volume up, volume down, etc.
    - Example: "can you mute the pc" → system mute
    - Example: "can you unmute the pc" → system unmute
    - Example: "increase volume" → system volume up
    - Example: "decrease volume" → system volume down

-> Respond with 'content (topic)' if a query is asking to write any type of content (application, code, email, etc).
    - Example: "write a application to my principal for leave" → content application to principal for leave
    - Example: "compose an email to my boss" → content email to my boss
    - Example: "draft a resignation letter" → content resignation letter

-> Respond with 'google search (topic)' if a query is asking to search a specific topic on google.
    - Example: "can you search carry minati on google" → google search carry minati
    - Example: "search python tutorials on google" → google search python tutorials

-> Respond with 'youtube search (topic)' if a query is asking to search a specific topic on youtube.
    - Example: "can you search carry minati on youtube" → youtube search carry minati
    - Example: "search coding tutorials on youtube" → youtube search coding tutorials

-> For multi-intent queries, respond with each intent separated by a comma.
    - Example: "can you search carry minati on youtube and google" → youtube search carry minati, google search carry minati
    - Example: "open facebook, telegram and close whatsapp" → open facebook, open telegram, close whatsapp
    - Example: "play despacito and open spotify" → play despacito, open spotify

*** If the query is asking to perform multiple tasks, respond with each task separated by a comma. ***
*** If the user is saying goodbye or wants to end the conversation, respond with 'exit'. ***
*** Do not answer the query, only classify it as described above. ***
"""
        prompt = preamble + f"\nQuery: \"{query}\"\nResult:"
        resp = co.generate(model=model, prompt=prompt, max_tokens=60, temperature=0.0)
        text = resp.generations[0].text.strip()
        # Split multiple outputs by comma
        results = []
        for part in text.split(","):
            m = re.match(
                r"^(general|realtime|open|close|play|generate image|reminder|system|content|google search|youtube search|exit)\s*\((.*)\)$",
                part.strip(), re.I)
            if m:
                kind = m.group(1).lower()
                orig = m.group(2).strip()
                results.append((kind, orig))
        if results and len(results) > 1:
            return Decision("multi", results)
        elif results:
            kind, orig = results[0]
            return Decision(kind, orig)
        return Decision("general", text)
    except Exception:
        pass
    return None


# -------------------------
# Top-level classify
# -------------------------
def classify(query: str, prefer_model: bool = True) -> Decision:
    # Always try model first if prefer_model is True and API key is set
    if prefer_model and COHERE_API_KEY:
        dec = model_classify_with_cohere(query)
        if dec:
            return dec
    # Fallback to heuristic only if model is not available or fails
    return heuristic_decide(query)


# -------------------------
# CLI / Interactive
# -------------------------
def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Decision-making model CLI")
    parser.add_argument("query", nargs="*", help="Query text to classify (or read from stdin)")
    parser.add_argument("--no-model", action="store_true", help="Force disable model and only use heuristic")
    args = parser.parse_args(argv)

    if args.query:
        query_text = " ".join(args.query)
    else:
        query_text = sys.stdin.read().strip()

    decision = classify(query_text, prefer_model=not args.no_model)
    print(decision.format())


def interactive_loop(prefer_model=True):
    print(">>> Type your query (type 'exit' or 'quit' to stop):")
    while True:
        try:
            user_input = input(">>> ")
            if user_input.strip().lower() in {"exit", "quit"}:
                break
            decision = classify(user_input, prefer_model=prefer_model)
            print(f"[{decision.format()}]")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break


if __name__ == "__main__":
    if len(sys.argv) == 1:
        interactive_loop()
    else:
        main()
