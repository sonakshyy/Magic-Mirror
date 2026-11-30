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
```

---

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
