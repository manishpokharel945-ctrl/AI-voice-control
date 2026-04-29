import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
from scipy.io.wavfile import write
import pyttsx3
import requests
import time
import os
import json
import webbrowser
import pyautogui

# "tiny" = faster, "base" = more accurate
model = WhisperModel("tiny", device="cpu", compute_type="int8")

MEMORY_FILE = "memory.json"

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as file:
            return json.load(file)
    return {}

def save_memory(memory):
    with open(MEMORY_FILE, "w") as file:
        json.dump(memory, file, indent=4)

memory = load_memory()

def speak(text):
    print("🤖 Mario:", text)
    engine = pyttsx3.init()
    engine.setProperty("rate", 175)
    engine.say(text)
    engine.runAndWait()
    engine.stop()
    time.sleep(0.3)

def record_audio(duration=2, fs=16000):
    print("🎤 Listening...")
    audio = sd.rec(int(duration * fs), samplerate=fs, channels=1)
    sd.wait()
    return np.squeeze(audio)

def ask_ai(question):
    try:
        memory_text = f"Remember these facts about user: {memory}. " if memory else ""

        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2:1b",
                "prompt": memory_text + "Answer shortly in 1 or 2 sentences: " + question,
                "stream": False
            }
        )
        return response.json()["response"]
    except:
        return "AI brain is not connected. Make sure Ollama is running."

def memory_command(command):
    if "remember my name is" in command:
        name = command.replace("remember my name is", "").strip()
        memory["name"] = name
        save_memory(memory)
        return f"Okay, I will remember your name is {name}"

    if "what is my name" in command:
        if "name" in memory:
            return f"Your name is {memory['name']}"
        return "I don't know your name yet."

    return None

def system_command(command):
    if "open chrome" in command:
        os.system("start chrome")
        return "Opening Chrome"

    if "open notepad" in command:
        os.system("start notepad")
        return "Opening Notepad"

    if "open vscode" in command or "open vs code" in command or "open code" in command:
        os.system("code")
        return "Opening Visual Studio Code"

    if "open whatsapp" in command:
        os.system("start whatsapp:")
        return "Opening WhatsApp"

    if "open word" in command or "open microsoft word" in command:
        os.system("start winword")
        return "Opening Microsoft Word"

    if "open excel" in command or "open microsoft excel" in command:
        os.system("start excel")
        return "Opening Microsoft Excel"

    if "open powerpoint" in command or "open power point" in command:
        os.system("start powerpnt")
        return "Opening PowerPoint"

    if "open youtube" in command:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube"

    if "search google for" in command:
        query = command.replace("search google for", "").strip()
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching Google for {query}"

    if "search youtube for" in command:
        query = command.replace("search youtube for", "").strip()
        webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
        return f"Searching YouTube for {query}"

    if "volume up" in command:
        pyautogui.press("volumeup", presses=5)
        return "Volume increased"

    if "volume down" in command:
        pyautogui.press("volumedown", presses=5)
        return "Volume decreased"

    if "mute" in command:
        pyautogui.press("volumemute")
        return "Volume muted"

    if "shutdown" in command:
        return "For safety, say confirm shutdown."

    if "confirm shutdown" in command:
        speak("Shutting down your computer")
        os.system("shutdown /s /t 5")
        return "Shutdown started"

    if "restart" in command:
        return "For safety, say confirm restart."

    if "confirm restart" in command:
        speak("Restarting your computer")
        os.system("shutdown /r /t 5")
        return "Restart started"

    return None

active = False
last_active_time = 0
active_seconds = 10
wake_word = "hello"

while True:
    audio = record_audio()
    write("audio.wav", 16000, audio)

    segments, _ = model.transcribe("audio.wav")

    text = ""
    for segment in segments:
        text += segment.text

    text = text.strip().lower()
    print("🧠 You said:", text)

    if text == "":
        continue

    if wake_word in text:
        active = True
        last_active_time = time.time()
        speak("Yes Manish, I'm listening")

        command = text.replace(wake_word, "").strip()

        if command == "":
            continue

    elif active and (time.time() - last_active_time < active_seconds):
        command = text

    else:
        active = False
        print("😴 Waiting for 'hello'...")
        continue

    if "stop" in command:
        speak("Goodbye Manish")
        break

    memory_reply = memory_command(command)
    if memory_reply:
        speak(memory_reply)
        last_active_time = time.time()
        continue

    system_reply = system_command(command)
    if system_reply:
        speak(system_reply)
        last_active_time = time.time()
        continue

    reply = ask_ai(command)
    speak(reply)
    last_active_time = time.time()