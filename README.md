<<<<<<< HEAD
# 🪞 Smart Mirror — AI-Powered Magic Mirror

A fully voice-controlled smart mirror system built with Python and PyQt5.
Features dual AI assistants (**Smarty** and **Sweety**), multi-language
support (Hindi, English, Hinglish), real-time data, games, photobooth,
invisible mode, and a mystic future-reading experience.

---

## 📁 Project Structure

```
smart_mirror/
├── main.py                          # Entry point
├── requirements.txt
├── setup.sh                         # One-command setup
├── package.sh                       # Zip for distribution
├── .env.example                     # API key template
│
├── core/
│   ├── config.py                    # All config & constants
│   ├── event_bus.py                 # Singleton PyQt5 signal bus
│   ├── mode_manager.py              # IDLE/NORMAL/GAME/PHOTO/INVISIBLE/FUTURE
│   ├── assistant_manager.py         # Smarty & Sweety personalities
│   ├── intent_classifier.py         # WAKE/GENERAL/REALTIME/COMMAND/EXIT
│   └── pipeline.py                  # Central orchestrator
│
├── voice/
│   ├── wake_word.py                 # Continuous background listener (QThread)
│   ├── speech_to_text.py            # Azure STT (Hindi + English + Hinglish)
│   └── text_to_speech.py            # Azure TTS with neural voices
│
├── ai/
│   ├── groq_client.py               # Groq LLM wrapper
│   ├── real_time.py                 # Weather & news API fetcher
│   └── language_detector.py         # Hindi/English/Hinglish detector
│
├── ui/
│   ├── app.py                       # QMainWindow + QStackedWidget
│   ├── music_player.py              # pygame-based audio (Antakshari)
│   └── screens/
│       ├── base_screen.py           # Shared base (subtitle, listening dot)
│       ├── idle_screen.py           # Clock, date, weather
│       ├── assistant_screen.py      # Avatar, response, mode hints
│       ├── games_screen.py          # Game menu & output area
│       ├── photobooth_screen.py     # Camera preview + capture
│       ├── invisible_screen.py      # Pure black screen
│       └── future_screen.py         # Sheesha Bolta Hai UI
│
├── features/
│   ├── games/
│   │   └── game_engine.py           # 5 games: SPS, NHIE, T/D, Diss, Antakshari
│   └── future_reading/
│       └── future_reader.py         # 3-number fate reader
│
└── assets/
    ├── music/                        # MP3/WAV files for Antakshari
    │   └── A_Aashiqui.mp3           # Example: named by first letter
    ├── images/                       # Optional avatar/icon assets
    └── photos/                       # Auto-created photobooth captures
=======
# 🪞✨ Magic Mirror — Sheesha Bolta Hai

<p align="center">
  <i>"What if your mirror wasn't just a mirror, but someone you could actually talk to?"</i>
</p>

<p align="center">
  <b>An AI-powered smart mirror that talks, listens, plays, roasts you, tells you the weather, takes your pictures, and occasionally pretends to know your future.</b>
</p>

---

## ⋆｡°✩ Welcome to the Mirror ✩°｡⋆

Meet **Magic Mirror** — an IoT-enabled, AI-powered smart mirror built to make everyday interactions a little more magical.

Behind the mirror is a conversational AI system with two personalities, voice interaction, real-time information, interactive games, a camera-powered photo booth, a little fortune-telling magic, and more.

Whether you need someone to answer your questions, tell you if it's going to rain, play Antakshari, challenge you to a diss battle, or simply keep you company while you get ready — your mirror is listening.

And yes, it has personalities.

---

## ♡ Meet Your Mirror Companions

<table>
<tr>
<td width="50%" align="center">

### 🧑🏻‍💼 Smarty

**Your cool, calm & collected companion.**

A gentle, confident, slightly cheeky AI with a composed voice and a logical personality.

He's the kind of companion who gives you thoughtful answers, keeps things chill, and doesn't make a big deal out of everything.

*Calm energy. Smart conversations. A little attitude.*

</td>

<td width="50%" align="center">

### 🎀 Sweety

**Your sweet, fun & expressive companion.**

A warm, lively, playful AI with an expressive voice and a personality that makes conversations feel a little more fun.

She's here for the gossip, the giggles, the random questions, the games, and everything in between.

*Sweet energy. Fun conversations. Main-character vibes.*

</td>
</tr>
</table>

Choose who you want to talk to simply by calling their name.

**"Hey Smarty!"**  
**"Hello Sweety!"**

Your mirror wakes up, switches into their personality, and you're good to go.

---

## ✨ What Can This Mirror Do?

### 🗣️ Talk to It. It Talks Back.

A voice-first conversational assistant designed for natural, everyday interaction.

- Wake-word activation
- AI-powered conversational responses
- Personality-specific behavior
- Speech recognition and voice synthesis
- Hindi, English & Hinglish interaction
- Language-aware responses
- Voice-controlled navigation
- Background wake-word listening

No need to constantly press buttons or navigate menus.

Just say hello.

---

### 🌦️ Your Everyday Information Buddy

Get information without reaching for your phone.

- 🌤️ Current weather
- 🌧️ Weather updates and forecasts
- 📰 News headlines
- 🔎 Real-time web search
- 💬 General knowledge and conversational queries

Ask things like:

> "Aaj mausam kaisa hai?"

> "What's happening in the news?"

> "Explain black holes to me."

> "Search for something interesting."

And your mirror responds.

---

### 📸 The Mirror's Photo Booth

Because getting ready in front of a mirror should occasionally turn into a photoshoot.

The built-in photo booth brings a camera preview, selectable visual templates, and interactive photo capture directly into the mirror interface.

**Photo booth features:**

- Live camera preview
- Template/filter selection
- Multi-slot photo compositions
- Camera auto-detection
- Voice-triggered capture
- Countdown before capturing
- Automatic photo composition
- Captured photos saved locally

Strike a pose. Choose a frame. Let the mirror handle the rest.

*Currently, photo capture is implemented. Video recording is not currently part of the implemented photo booth workflow.*

---

### 🔮 Sheesha Bolta Hai — Future Reading

A little mystery. A little personality. A lot of dramatic mirror energy.

The mirror asks you for:

- 🎂 Your birthday
- 🎨 Your favourite colour

And generates a personalized reading featuring:

- Past
- Present
- Future
- Birth-month personality vibes
- Colour-based personality traits
- A personalized compliment from the mirror

Because everyone deserves to be told they're special by their mirror once in a while.

*For entertainment purposes only. The mirror is magical, not a certified astrologer.*

---

## 🎮 The Game Zone

The mirror isn't just smart. It's competitive.

Enter Game Mode and choose from a collection of conversational games powered by AI and interactive game logic.

### 🎵 Antakshari

The mirror starts with a song, plays a music clip, and gives you the letter you need to continue.

Your turn. Sing or say your song. The mirror listens, checks your ending word, confirms the ending letter, and finds the next song.

A little Bollywood nostalgia. A little friendly competition.

### 🔥 Diss Battle

You start the roast.

The AI comes back with its own diss.

Then we compare the damage.

**Rules:** Keep it funny. Keep it creative. Don't cry when the mirror wins.

### 🤫 Never Have I Ever

The mirror asks the questions.

You answer honestly.

The mirror reacts accordingly.

Your secrets are safe with the mirror.

...mostly.

### 🎭 Truth or Dare

Pick your poison.

Truth questions, dares, random challenges, and a companion that won't let you escape the game that easily.

### ✊ Stone, Paper, Scissors

A classic showdown against the mirror.

Choose your move and see whether your AI companion is lucky, strategic, or just a sore winner.

---

## 🪄 A Little Extra Magic

### 🧙 Harry Potter / Invisible Mode

A special visual experience exploring camera-based colour detection and background effects.

The project includes a colour-selection utility, HSV-based colour masking, background capture, and camera processing functionality for an invisibility-style visual effect.

Because why build a magic mirror without a little magic?

### 🫥 Invisible Mode

A dedicated black-screen mode designed to make the mirror display disappear visually when needed.

Sometimes the best screen is no screen.

---

## 🧠 Under the Hood

This project isn't just a collection of features glued together.

It uses a modular architecture with a central interaction pipeline that handles wake words, speech recognition, intent classification, assistant activation, mode management, feature routing, and UI updates.

```mermaid
flowchart TD
    A[🎤 Microphone] --> B[Wake Word Detector]
    B --> C[Speech Recognition]
    C --> D[Intent Classifier]

    D --> E{Intent / Mode}

    E --> F[Smarty]
    E --> G[Sweety]
    E --> H[Real-Time Information]
    E --> I[Game Zone]
    E --> J[Photo Booth]
    E --> K[Future Reading]
    E --> L[Invisible Mode]

    F --> M[AI Response]
    G --> M
    H --> M
    I --> N[Game Engine]
    J --> O[Camera & Compositor]
    K --> P[Personalized Reading]

    M --> Q[Text-to-Speech]
    N --> Q
    P --> Q

    Q --> R[🪞 Mirror Display]
```

### Architecture Highlights

- **Central Pipeline:** Orchestrates voice input, intent classification, AI responses, modes, and feature routing.
- **Event Bus:** Communicates between components using PyQt signals.
- **Mode Manager:** Controls the current interaction state and allowed commands.
- **Intent Classifier:** Handles wake words, navigation commands, feature selection, and conversational intent.
- **Assistant Manager:** Manages the active AI personality and its voice.
- **Modular Feature System:** Keeps games, photo booth, future reading, AI, voice, and UI components separated.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| 🐍 Python | Core application and feature logic |
| 🖥️ PyQt5 | GUI, screens, event-driven interface |
| 🧠 Groq | LLM-powered conversations |
| 🎙️ SpeechRecognition | Speech-to-text |
| 🔊 Edge TTS | Neural text-to-speech |
| 🎧 PyGame | Audio playback and music |
| 📷 OpenCV | Camera processing and photo booth |
| 🌐 Requests | API requests and real-time data |
| 🔎 Google Search | Web search and information retrieval |
| 🗣️ LangDetect | Language detection |
| ⚙️ Python-dotenv | Environment configuration |

---

## 📂 Project Structure

```text
Magic-Mirror/
│
├── main.py
├── requirements.txt
├── setup.sh
├── package.sh
├── .env.example
├── .gitignore
│
├── core/                         # 🧠 Application core
│   ├── config.py
│   ├── event_bus.py
│   ├── mode_manager.py
│   ├── assistant_manager.py
│   ├── intent_classifier.py
│   ├── pipeline.py
│   └── state_manager.py
│
├── ai/                           # 🤖 AI & intelligence
│   ├── groq_client.py
│   ├── real_time.py
│   ├── web_search.py
│   └── language_detector.py
│
├── voice/                        # 🎙️ Voice system
│   ├── wake_word.py
│   ├── speech_to_text.py
│   └── text_to_speech.py
│
├── ui/                            # 🪞 Mirror interface
│   ├── app.py
│   ├── music_player.py
│   └── screens/
│       ├── base_screen.py
│       ├── idle_screen.py
│       ├── assistant_screen.py
│       ├── games_screen.py
│       ├── photobooth_screen.py
│       ├── future_screen.py
│       └── invisible_screen.py
│
├── features/                       # ✨ Experiences
│   ├── Model.py
│   ├── game.py
│   ├── HarryPotter.py
│   ├── Future_reading.py
│   ├── photobooth.py
│   │
│   ├── games/
│   │   └── game_engine.py
│   │
│   └── future_reading/
│       └── future_reader.py
│
└── assets/
    ├── images/
    ├── music/
    └── photos/
>>>>>>> origin/main
```

---

<<<<<<< HEAD
## ⚡ Quick Start

```bash
# 1. Clone / extract the project
cd smart_mirror

# 2. Run the setup script
bash setup.sh

# 3. Fill in your API keys
nano .env          # or use any text editor

# 4. Activate venv and run
source .venv/bin/activate
python main.py
```

---

## 🔑 API Keys Required

| Service | Purpose | Free Tier |
|---------|---------|-----------|
| [Azure Cognitive Services](https://azure.microsoft.com/en-us/products/ai-services/speech-services) | TTS + STT | 5h free/month |
| [Groq](https://console.groq.com) | LLM (Llama 3 70B) | Generous free tier |
| [OpenWeatherMap](https://openweathermap.org/api) | Weather | 1000 calls/day free |
| [NewsAPI](https://newsapi.org) | News headlines | 100 calls/day free |

---

## 🎙️ Voice Commands

### Wake Words
- `"Hello Smarty"` / `"Hey Smarty"` — Activate Smarty (male, logical)
- `"Hello Sweety"` / `"Hey Sweety"` — Activate Sweety (female, warm)

### Navigation
| Command | Action |
|---------|--------|
| `"Open games"` / `"Khelo"` | Switch to Game Zone |
| `"Photobooth"` / `"Click photo"` | Switch to Photobooth |
| `"Go invisible"` / `"Chhup jao"` | Enter Invisible Mode |
| `"Future reading"` / `"Sheesha bolta hai"` | Start Future Reading |
| `"Go back"` / `"Wapas"` | Return to Assistant screen |
| `"Exit"` / `"Band karo"` | Deactivate assistant → Idle |

### Games (in Game Mode)
- `"Stone Paper Scissors"` | `"Never Have I Ever"` | `"Truth or Dare"`
- `"Diss Battle"` | `"Antakshari"`

### General Queries
- `"Chai kaise banate hai?"` (Hindi)
- `"What is quantum computing?"`
- `"Aaj ka mausam kaisa hai?"` (Weather)
- `"Latest news kya hai?"` (News)

### Photobooth (in Photo Mode)
- `"Take photo"` / `"Selfie"` / `"Photo lo"`

---

## 🎵 Antakshari Music Files

Place audio files in `assets/music/` named with a letter prefix:
```
assets/music/
├── A_Aashiqui.mp3
├── B_Bahut_Pyaar.mp3
├── D_Dil_Diya_Gallan.mp3
├── K_Kabira.mp3
└── T_Tum_Hi_Ho.mp3
```
Say a letter → mirror plays a matching song.

---

## 🧠 Architecture

```
Microphone
    │
    ▼
WakeWordDetector (QThread) ──── always running
    │
    ├── wake phrase? ──► AssistantManager.activate() ──► TTS greeting
    │
    └── speech? ──► STTEngine.listen_once()
                        │
                        ▼
                 IntentClassifier.classify()
                        │
                   ModeManager gate
                        │
              ┌─────────┼──────────┬────────────┐
              ▼         ▼          ▼            ▼
           WAKE      GENERAL    REALTIME    COMMAND
              │         │          │            │
              │    GroqClient  WeatherAPI   UI switch
              │         │    + GroqClient       │
              └─────────┴──────────┴────────────┘
                                │
                           TTSEngine
                                │
                           Qt UI update
```

---

## 🛠️ Troubleshooting

**No microphone detected**
```bash
# Check ALSA devices
arecord -l
# Set default mic in /etc/asound.conf if needed
```

**PyAudio install fails on Linux**
```bash
sudo apt-get install portaudio19-dev
pip install pyaudio
```

**Azure TTS silent / error**
- Verify `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` in `.env`
- Check your Azure subscription is active
- System will fall back to pyttsx3 automatically

**Qt platform error on headless systems**
```bash
export QT_QPA_PLATFORM=xcb
# or for Wayland:
export QT_QPA_PLATFORM=wayland
```

---

## 📝 License

MIT — free to use, modify, and deploy.
=======
## 🚀 Getting Started

### Prerequisites

- Python **3.10 or newer**
- Microphone
- Speaker/headphones
- Webcam for photo booth features
- Display for the smart mirror interface
- Internet connection for AI, speech services, weather, news, and search

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/Magic-Mirror.git
cd Magic-Mirror
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

**Windows:**

```bash
.venv\Scripts\activate
```

**Linux:**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

On Linux, PyAudio may require PortAudio development packages:

```bash
sudo apt-get install portaudio19-dev python3-pyaudio
```

### 4. Configure your environment

Create a `.env` file from the example:

```bash
cp .env.example .env
```

On Windows, simply copy `.env.example` and rename the copy to `.env`.

Add the required API keys and configure your preferred city.

### 5. Run the mirror

```bash
python main.py
```

And there you go.

Your mirror is officially awake. 🪞

---

## 🔑 Configuration

The project uses environment variables for API credentials and runtime configuration.

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | AI conversational responses |
| `GROQ_MODEL` | Model selection |
| `OPENWEATHER_API_KEY` | Weather information |
| `WEATHER_CITY` | Default city |
| `WEATHER_UNITS` | Metric or imperial |
| `NEWS_API_KEY` | News retrieval |
| `NEWS_COUNTRY` | News region |
| `NEWS_MAX_ITEMS` | Number of headlines |
| `LISTEN_TIMEOUT` | Listening timeout |
| `PHRASE_LIMIT` | Speech duration limit |
| `CAMERA_INDEX` | Camera selection |

Check `.env.example` for the complete configuration.

---

## 🎙️ Try Saying...

| Say this | Your mirror does |
|---|---|
| `Hey Smarty` | Wakes up Smarty |
| `Hello Sweety` | Wakes up Sweety |
| `What's the weather?` | Tells you the weather |
| `Tell me the news` | Fetches news |
| `Search for ...` | Performs a web search |
| `Open games` | Opens the Game Zone |
| `Antakshari` | Starts the song game |
| `Truth or Dare` | Starts Truth or Dare |
| `Diss Battle` | Starts a roast battle |
| `Never Have I Ever` | Starts the game |
| `Photobooth` | Opens the camera experience |
| `Take photo` | Captures a photo |
| `Future reading` | Starts Sheesha Bolta Hai |
| `Go invisible` | Turns on Invisible Mode |
| `Go back` | Returns to the previous assistant experience |
| `Exit` | Deactivates the companion |

The system also supports Hindi and Hinglish commands. You don't have to sound like a robot to talk to one.

---

## 🎵 Adding Songs for Antakshari

The Antakshari engine uses local audio files from:

```text
assets/music/
```

Organize songs using a letter prefix:

```text
assets/music/
├── A_song_name.mp3
├── B_song_name.mp3
├── C_song_name.mp3
└── ...
```

The game selects songs based on the required starting letter and available music assets.

Add your favourite songs, build your playlist, and let the mirror challenge you.

---

## 🪞 The Vision

Magic Mirror was built around a simple idea:

**Technology shouldn't always feel like a tool. Sometimes, it should feel like company.**

A screen that greets you.  
A voice that remembers its personality.  
A mirror that answers questions.  
A game that makes you laugh.  
A photoshoot when you're feeling cute.  
A little future-reading when you're feeling curious.

An everyday object, reimagined as an interactive AI experience.

---

## 🧪 Project Status

| Feature | Status |
|---|---|
| Voice activation | ✅ Implemented |
| Dual AI personalities | ✅ Implemented |
| Hindi / English / Hinglish | ✅ Implemented |
| AI conversation | ✅ Implemented |
| Weather | ✅ Integrated |
| News | ✅ Integrated |
| Web search | ✅ Integrated |
| Game Zone | ✅ Implemented |
| Antakshari music gameplay | ✅ Implemented |
| Truth or Dare | ✅ Implemented |
| Never Have I Ever | ✅ Implemented |
| Diss Battle | ✅ Implemented |
| Stone Paper Scissors | ✅ Implemented |
| Photo Booth | ✅ Implemented |
| Photo capture & saving | ✅ Implemented |
| Future Reading | ✅ Implemented |
| Invisible Mode | ✅ Implemented |
| Harry Potter colour effect | 🧪 Experimental |

---

<p align="center">
  <b>🪞 Magic Mirror</b><br>
  <i>Sheesha bolta hai. And sometimes, it roasts back.</i><br><br>
  ✨ Smarty &nbsp;·&nbsp; 🎀 Sweety &nbsp;·&nbsp; 🎮 Game Zone &nbsp;·&nbsp; 📸 Photo Booth &nbsp;·&nbsp; 🔮 Future Reading
</p>
>>>>>>> origin/main
