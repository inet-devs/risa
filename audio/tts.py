import io
import time

from gtts import gTTS
import pygame

pygame.mixer.init()

def speak(text):
    tts = gTTS(text=text, lang="en", slow=False)
    mp3_fp = io.BytesIO()
    tts.write_to_fp(mp3_fp)
    mp3_fp.seek(0)
    pygame.mixer.music.load(mp3_fp, "mp3")
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.1)
if __name__ == "__main__":
    speak("Hello! The audio is now streaming directly from memory without saving to disk.")