import speech_recognition as sr
import webbrowser
import os
import datetime
import random
import tempfile
import asyncio 
import edge_tts
import playsound
import time
import requests
from deep_translator import GoogleTranslator
import pyautogui
import wikipediaapi
import threading
import sys

WAKE_WORDS = ["hello", "hi gemini","vanakkam", "namaskaram", "namaste"]
IDLE_TIMEOUT = 25
WEATHER_API_KEY = "aa01b9ac8b188c13c32deef79957bdf2"

VOICE_MAP = {
    "en": "en-IN-NeerjaNeural",
    "hi": "hi-IN-SwaraNeural",
    "ta": "ta-IN-PallaviNeural",
    "ml": "ml-IN-SobhanaNeural"
}

wiki = wikipediaapi.Wikipedia(user_agent="RealTimeVoiceAssistant/1.0 (contact: arunima@example.com)", language="en")

def is_online(timeout=0.3):
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(timeout)
        s.sendto(b"", ("8.8.8.8", 53))
        s.close()
        return True
    except:
        return False

def translate_text(text, target_lang):
    if not text or target_lang == "en" or not is_online():
        return text
    try:
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except:
        return text

def _synthesize_and_play_blocking(text, voice_name):
    tmp = None
    try:
        async def synth_to_file(t, voice, path):
            comm = edge_tts.Communicate(t, voice=voice)
            await comm.save(path)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
            tmp = f.name
        asyncio.run(synth_to_file(text, voice_name, tmp))
        playsound.playsound(tmp, block=True)
    except Exception as e:
        print("TTS error:", e)
        print("Text:", text)
    finally:
        if tmp and os.path.exists(tmp):
            try:
                os.remove(tmp)
            except:
                pass

_speaking_lock = threading.Lock()
_is_speaking = False

def speak_blocking(text, lang="en"):
    global _is_speaking
    out = translate_text(text, lang)
    print(f"[{lang}] {out}")
    voice = VOICE_MAP.get(lang, VOICE_MAP["en"])
    with _speaking_lock:
        _is_speaking = True
    try:
        _synthesize_and_play_blocking(out, voice)
    finally:
        time.sleep(0.25)
        with _speaking_lock:
            _is_speaking = False

speak = speak_blocking

recognizer = sr.Recognizer()

def listen_once(timeout=4, phrase_time_limit=5):
    wait_start = time.time()
    while True:
        with _speaking_lock:
            busy = _is_speaking
        if not busy:
            break
        if time.time() - wait_start > 20:
            break
        time.sleep(0.05)

    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.2)
            recognizer.pause_threshold = 1.0
            print("🎤 Listening...")
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
    except Exception:
        return ""

    try:
        text = recognizer.recognize_google(audio, language="en-IN")
        print("✅ Recognized:", text)
        return text.lower()
    except:
        return ""

def detect_language(text):
    if not text:
        return "en"
    t = text.lower()
    if any(w in t for w in ["vanakkam", "epdi", "pannu", "enna", "sollu","neram"]):
        return "ta"
    if any(w in t for w in ["namaskaram", "entha","samayam", "cheyy", "thurakku", "para", "parayu", "thurakku", "thurakkunnu"]):
        return "ml"
    if any(w in t for w in ["namaste", "kya", "kaise", "batao", "kholo", "samay", "khabar","bholo"]):
        return "hi"
    return "en"

def handle_time_date(lang):
    now = datetime.datetime.now()
    hour = now.hour
    minute = now.minute
    day = now.strftime("%A")
    date = now.day
    month = now.strftime("%B")
    year = now.year

    # Localized day and month names
    days = {
        "ta": {"Sunday": "ஞாயிறு", "Monday": "திங்கள்", "Tuesday": "செவ்வாய்", "Wednesday": "புதன்", "Thursday": "வியாழன்", "Friday": "வெள்ளி", "Saturday": "சனி"},
        "ml": {"Sunday": "ഞായർ", "Monday": "തിങ്കൾ", "Tuesday": "ചൊവ്വ", "Wednesday": "ബുധൻ", "Thursday": "വ്യാഴം", "Friday": "വെള്ളി", "Saturday": "ശനി"},
        "hi": {"Sunday": "रविवार", "Monday": "सोमवार", "Tuesday": "मंगलवार", "Wednesday": "बुधवार", "Thursday": "गुरुवार", "Friday": "शुक्रवार", "Saturday": "शनिवार"},
        "en": {}
    }

    months = {
        "ta": {"January": "ஜனவரி", "February": "பிப்ரவரி", "March": "மார்ச்", "April": "ஏப்ரல்", "May": "மே", "June": "ஜூன்", "July": "ஜூலை", "August": "ஆகஸ்ட்", "September": "செப்டம்பர்", "October": "அக்டோபர்", "November": "நவம்பர்", "December": "டிசம்பர்"},
        "ml": {"January": "ജനുവരി", "February": "ഫെബ്രുവരി", "March": "മാർച്ച്", "April": "ഏപ്രിൽ", "May": "മേയ്", "June": "ജൂൺ", "July": "ജൂലൈ", "August": "ആഗസ്റ്റ്", "September": "സെപ്റ്റംബർ", "October": "ഒക്ടോബർ", "November": "നവംബർ", "December": "ഡിസംബർ"},
        "hi": {"January": "जनवरी", "February": "फ़रवरी", "March": "मार्च", "April": "अप्रैल", "May": "मई", "June": "जून", "July": "जुलाई", "August": "अगस्त", "September": "सितंबर", "October": "अक्टूबर", "November": "नवंबर", "December": "दिसंबर"},
        "en": {}
    }

    # Period (AM/PM)
    if hour < 12:
        period = {"ta": "காலை", "ml": "രാവിലെ", "hi": "सुबह", "en": "AM"}
    elif 12 <= hour < 17:
        period = {"ta": "மதியம்", "ml": "ഉച്ചയ്ക്ക്", "hi": "दोपहर", "en": "PM"}
    elif 17 <= hour < 20:
        period = {"ta": "மாலை", "ml": "വൈകുന്നേരം", "hi": "शाम", "en": "PM"}
    else:

        period = {"ta": "இரவு", "ml": "രാത്രി", "hi": "रात", "en": "PM"}

    # Localized replacements
    day_local = days.get(lang, {}).get(day, day)
    month_local = months.get(lang, {}).get(month, month)

    # Format hour/minute
    time_str = f"{hour}:{minute:02d}"

    # Construct full message
    if lang == "ta":
        msg = f"இன்று {day_local}, {month_local} மாதம் {date}ம் தேதி, நேரம் {time_str} {period[lang]}."
    elif lang == "ml":
        msg = f"ഇന്ന് {day_local}, {month_local} മാസം {date}-ാം തീയതി, സമയം {time_str} {period[lang]}."
    elif lang == "hi":
        msg = f"आज {day_local}, {date} {month_local} {year}, समय {time_str} {period[lang]} है."
    else:
        msg = f"Today is {day}, {date} {month} {year}, and the time is {time_str} {period['en']}."

    speak(msg, lang)

def handle_joke(lang):
    jokes = {
        "en": ["Why did the computer go to the doctor? Because it had a virus!",
               "Why was the math book sad? Because it had too many problems!"],
        "ta": ["ஏன் கணினி டாக்டரிடம் போனது? அதற்கு வைரஸ் இருந்தது!",
               "கணித புத்தகம் சோகமாக இருந்தது ஏன்? அதில் பல பிரச்சனைகள் இருந்தன!"],
        "ml": ["കമ്പ്യൂട്ടർ ഡോക്ടറിന് പോയത് എന്തിന്? കാരണം അതിന് വൈറസ് ഉണ്ടായിരുന്നു!",
               "ഗണിത പുസ്തകം ദുഃഖിതമായി എന്തിന്? അതിന് പ്രശ്നങ്ങൾ കൂടുതലായിരുന്നു!"],
        "hi": ["कंप्यूटर डॉक्टर के पास क्यों गया? क्योंकि उसे वायरस हो गया!",
               "गणित की किताब दुखी क्यों थी? उसमें बहुत सारी समस्याएँ थीं!"]
    }
    speak(random.choice(jokes.get(lang, jokes["en"])), lang)

def handle_weather(lang):
    speak(translate_text("Which city's weather do you want to know?", lang), lang)
    city = listen_once()
    if not city:
        speak(translate_text("I couldn't hear the city name.", lang), lang)
        return
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    try:
        res = requests.get(url, timeout=8)
        data = res.json()
        if data.get("cod") != 200:
            speak(translate_text("City not found.", lang), lang)
            return
        weather = data["weather"][0]["description"]
        temp = data["main"]["temp"]
        msg = f"The temperature in {city} is {temp}°C with {weather}."
        speak(msg, lang)
    except:
        speak(translate_text("Unable to fetch weather details right now.", lang), lang)

def handle_wikipedia(lang):
    if not is_online():
        speak("Wikipedia requires internet. I'm offline right now.", lang)
        return
    speak(translate_text("Which topic should I search on Wikipedia?", lang), lang)
    topic = listen_once()
    if not topic:
        speak(translate_text("I couldn't hear the topic.", lang), lang)
        return
    page = wiki.page(topic)
    if page.exists():
        summary = page.summary.split(".")[:3]
        out = translate_text(". ".join(summary), lang)
        speak(out, lang)
    else:
        speak(translate_text("Topic not found on Wikipedia.", lang), lang)

def handle_open_apps(cmd, lang):
    c = cmd.lower()
    if "google" in c:
        speak(translate_text("Opening Google.", lang), lang); time.sleep(0.35); webbrowser.open("https://www.google.com"); return
    if "youtube" in c:
        speak(translate_text("Opening YouTube.", lang), lang); time.sleep(0.35); webbrowser.open("https://www.youtube.com"); return
    if "gmail" in c:
        speak(translate_text("Opening Gmail.", lang), lang); time.sleep(0.35); webbrowser.open("https://mail.google.com"); return
    try:
        if "notepad" in c:
            speak(translate_text("Opening Notepad.", lang), lang); os.startfile("notepad.exe"); return
        if "paint" in c:
            speak(translate_text("Opening Paint.", lang), lang); os.startfile("mspaint.exe"); return
        if "calculator" in c or "calc" in c:
            speak(translate_text("Opening Calculator.", lang), lang); os.startfile("calc.exe"); return
        if "powerpoint" in c:
            speak(translate_text("Opening PowerPoint.", lang), lang)
            try: os.startfile("POWERPNT.EXE")
            except: pass
            return
    except Exception as e:
        print("open error:", e)
        speak(translate_text("Failed to open the application.", lang), lang)

def handle_navigation(cmd, lang):
    c = cmd.lower()
    if any(k in c for k in ["scroll down", "scrolldown", "thazhe", "keezha", "neeche", "down"]):
        pyautogui.scroll(-800); speak(translate_text("Scrolled down.", lang), lang); return True
    if any(k in c for k in ["scroll up", "scrollup", "mele", "mugatthu", "upar", "up"]):
        pyautogui.scroll(800); speak(translate_text("Scrolled up.", lang), lang); return True
    if any(k in c for k in ["screenshot", "screen shot", "capture", "take screenshot", "screen eduthu"]):
        fname = f"screenshot_{int(time.time())}.png"
        pyautogui.screenshot(fname)
        speak(translate_text(f"Screenshot saved as {fname}.", lang), lang); return True
    if any(k in c for k in ["volume up", "increase volume", "sound up"]):
        for _ in range(6): pyautogui.press("volumeup")
        speak(translate_text("Volume increased.", lang), lang); return True
    if any(k in c for k in ["volume down", "decrease volume", "sound down"]):
        for _ in range(6): pyautogui.press("volumedown")
        speak(translate_text("Volume decreased.", lang), lang); return True
    if "mute" in c:
        pyautogui.press("volumemute"); speak(translate_text("Toggled mute.", lang), lang); return True
    if any(k in c for k in ["close window", "close app", "close this window", "exit window", "close"]):
        pyautogui.hotkey("alt", "f4"); speak(translate_text("Closing the current window.", lang), lang); return True
    if any(k in c for k in ["minimize", "minimise", "minimize window"]):
        pyautogui.hotkey("win", "down"); speak(translate_text("Minimizing the window.", lang), lang); return True
    if any(k in c for k in ["maximize", "maximize window"]):
        pyautogui.hotkey("win", "up"); speak(translate_text("Maximizing the window.", lang), lang); return True
    if any(k in c for k in ["switch window", "alt tab", "switch app", "change window"]):
        pyautogui.hotkey("alt", "tab"); speak(translate_text("Switching window.", lang), lang); return True
    return False

# ---------------- Main ----------------
def main():
    speak("Hello there!, I am your multilingual assistant. Say gemini to activate me.", "en")
    print("Waiting for wake word...")

    while True:
        wake = listen_once()
        if not wake:
            continue
        if any(w in wake for w in WAKE_WORDS):
            lang = detect_language(wake)
            greet = {
                "en": "Hello, I'm ready to help you!",
                "ta": "வணக்கம்! நான் உதவி செய்ய தயாராக இருக்கிறேன்!",
                "ml": "ഹലോ! ഞാൻ സഹായിക്കാൻ തയ്യാറാണ്!",
                "hi": "नमस्ते! मैं आपकी मदद के लिए तैयार हूँ!"
            }
            speak(greet.get(lang, greet["en"]), lang)

            last = time.time()
            while True:
                cmd = listen_once()
                if not cmd:
                    if time.time() - last > IDLE_TIMEOUT:
                        speak(translate_text("Going to sleep. Say Hello to wake me.", lang), lang)
                        break
                    else:
                        continue
                last = time.time()
                cmd_lang = detect_language(cmd)
                print("Command:", cmd)

                # What's your name?
                if any(k in cmd for k in ["your name", "who are you", "what's your name", "ungal peyar", "ninte peru", "tumhara naam"]):
                    reply = {
                        "en": "I am Mini, your real-time voice assistant.",
                        "ta": "நான் மினி, உங்கள் நேரடி குரல் உதவியாளர்.",
                        "ml": "ഞാൻ മിനി, നിങ്ങളുടെ റിയൽ ടൈം വോയ്‌സ് അസിസ്റ്റന്റാണ്.",
                        "hi": "मैं मिनी हूँ, आपकी रियल-टाइम वॉयस असिस्टेंट।"
                    }
                    speak(reply.get(cmd_lang, reply["en"]), cmd_lang)
                    continue

                if any(k in cmd for k in ["time", "date", "samayam", "neram", "samay"]):
                    handle_time_date(cmd_lang); continue
                if any(k in cmd for k in ["joke", "punchline", "sollu", "para","bholo"]):
                    handle_joke(cmd_lang); continue
                if any(k in cmd for k in ["weather", "climate", "kaalavastha", "vannilai", "mosam"]):
                    handle_weather(cmd_lang); continue
                if "wikipedia" in cmd or "wiki" in cmd:
                    handle_wikipedia(cmd_lang); continue
                if any(k in cmd for k in ["open", "thurakku", "pannu", "kholo", "google", "youtube", "notepad", "paint", "calculator", "powerpoint"]):
                    handle_open_apps(cmd, cmd_lang); continue
                if handle_navigation(cmd, cmd_lang):
                    continue
                if any(k in cmd for k in ["exit", "bye", "stop", "quit", "thank you", "thanks"]):
                    speak(translate_text("Goodbye! See you soon.", cmd_lang), cmd_lang)
                    break
                speak(translate_text("Sorry, I didn't understand that.", cmd_lang), cmd_lang)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Exiting...")
        sys.exit(0)