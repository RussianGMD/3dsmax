import os
import tempfile
import threading
import time
import customtkinter as ctk
import pygame
import yt_dlp

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")
pygame.mixer.init()


class YTLooperApp(ctk.CTk):

  def __init__(self):
    super().__init__()

    self.title("3dsmax")
    self.geometry("400x380")
    self.resizable(False, False)

    self.temp_dir = tempfile.gettempdir()
    self.audio_base_path = os.path.join(self.temp_dir, "3dsmax_temp_song")
    self.audio_path = f"{self.audio_base_path}.mp3"

    self.is_playing = False
    self.is_paused = False

    self.start_time = 0.0
    self.pause_time = 0.0
    self.song_duration = 0.0

    self.setup_ui()

    self.protocol("WM_DELETE_WINDOW", self.on_closing)

  def setup_ui(self):
    
    self.url_entry = ctk.CTkEntry(
        self, placeholder_text="Paste YouTube link...", width=320
    )
    self.url_entry.pack(pady=(20, 10))

    self.download_btn = ctk.CTkButton(
        self, text="Download & Listen", command=self.start_download_thread
    )
    self.download_btn.pack(pady=5)

    self.status_label = ctk.CTkLabel(
        self, text="Paste a link to start", text_color="gray"
    )
    self.status_label.pack(pady=5)

    self.timer_label = ctk.CTkLabel(
        self, text="0:00", font=("Arial", 28, "bold")
    )
    self.timer_label.pack(pady=(15, 5))

    self.loop_switch = ctk.CTkSwitch(
        self, text="Loop Song", command=self.toggle_loop
    )
    self.loop_switch.pack(pady=10)
    self.loop_switch.select()

    controls_frame = ctk.CTkFrame(self, fg_color="transparent")
    controls_frame.pack(pady=10)

    self.rewind_btn = ctk.CTkButton(
        controls_frame, text="<10s", width=60, command=lambda: self.seek(-10)
    )
    self.rewind_btn.grid(row=0, column=0, padx=5)

    self.play_pause_btn = ctk.CTkButton(
        controls_frame,
        text="Play",
        width=100,
        command=self.toggle_play_pause,
    )
    self.play_pause_btn.grid(row=0, column=1, padx=5)

    self.forward_btn = ctk.CTkButton(
        controls_frame, text=">10s", width=60, command=lambda: self.seek(10)
    )
    self.forward_btn.grid(row=0, column=2, padx=5)

    self.end_btn = ctk.CTkButton(
        self,
        text="End",
        fg_color="#D32F2F",
        hover_color="#9A0007",
        width=100,
        command=self.stop_song,
    )
    self.end_btn.pack(pady=10)

  def start_download_thread(self):
    url = self.url_entry.get().strip()
    if not url:
      self.status_label.configure(
          text="Error: Please enter a link!", text_color="red"
      )
      return

    self.stop_song()

    self.status_label.configure(
        text="⏳ Downloading audio...", text_color="yellow"
    )
    self.download_btn.configure(state="disabled")

    threading.Thread(
        target=self.download_audio, args=(url,), daemon=True
    ).start()

  def download_audio(self, url):
    ydl_opts = {
        "format": "bestaudio/best",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "outtmpl": self.audio_base_path,
        "overwrites": True,
        "continuedl": False,
        "nopart": True,
        "quiet": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android_vr", "tv_embedded", "android"]
            }
        },
    }

    try:
      with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

      try:
        sound = pygame.mixer.Sound(self.audio_path)
        self.song_duration = sound.get_length()
      except Exception:
        self.song_duration = 0.0

      self.status_label.configure(
          text="Done! Track loaded.", text_color="green"
      )
      self.download_btn.configure(state="normal")
      self.play_song(start_pos=0.0)
    except Exception as e:
      self.status_label.configure(
          text=f"Error: {str(e)}", text_color="red"
      )
      self.download_btn.configure(state="normal")

  def play_song(self, start_pos=0.0):
    if not os.path.exists(self.audio_path):
      return

    loops = -1 if self.loop_switch.get() == 1 else 0
    pygame.mixer.music.load(self.audio_path)
    pygame.mixer.music.play(loops=loops, start=start_pos)

    self.start_time = time.time() - start_pos
    self.is_playing = True
    self.is_paused = False
    self.play_pause_btn.configure(text="Pause")
    self.after(300, self.update_timer_loop)

  def get_current_time(self):
    if not self.is_playing:
      return 0.0
    if self.is_paused:
      return self.pause_time - self.start_time
    return time.time() - self.start_time

  def seek(self, seconds):
    if not self.is_playing and not os.path.exists(self.audio_path):
      return

    current_pos = self.get_current_time() if self.is_playing else 0.0
    new_pos = current_pos + seconds

    if self.song_duration > 0:
      if new_pos >= self.song_duration:
        if self.loop_switch.get() == 1:
          new_pos = new_pos % self.song_duration
        else:
          self.stop_song()
          return

    new_pos = max(0.0, new_pos)
    self.play_song(start_pos=new_pos)

  def toggle_play_pause(self):
    if not self.is_playing:
      if os.path.exists(self.audio_path):
        self.play_song(start_pos=0.0)
      else:
        self.status_label.configure(
            text="Please paste a link and download a song first!",
            text_color="red",
        )
      return

    if self.is_paused:
      pygame.mixer.music.unpause()
      self.start_time += time.time() - self.pause_time
      self.is_paused = False
      self.play_pause_btn.configure(text="Pause")
    else:
      pygame.mixer.music.pause()
      self.pause_time = time.time()
      self.is_paused = True
      self.play_pause_btn.configure(text="Play")

  def stop_song(self):
    pygame.mixer.music.stop()
    pygame.mixer.music.unload()
    self.is_playing = False
    self.is_paused = False
    self.play_pause_btn.configure(text="Play")
    self.timer_label.configure(text="0:00")

  def toggle_loop(self):
    if self.is_playing:
      current_pos = self.get_current_time()
      self.play_song(start_pos=current_pos)

  def update_timer_loop(self):
    if self.is_playing and not self.is_paused:
      if not pygame.mixer.music.get_busy():
        self.stop_song()
        return

      current_sec = self.get_current_time()

      if self.song_duration > 0 and self.loop_switch.get() == 1:
        current_sec = current_sec % self.song_duration

      total_sec = int(current_sec)
      mins = total_sec // 60
      secs = total_sec % 60
      self.timer_label.configure(text=f"{mins}:{secs:02d}")
      self.after(200, self.update_timer_loop)

  def on_closing(self):
    """Safely stop music, unload mixer, and delete temp song file."""
    self.stop_song()
    pygame.mixer.quit()
    if os.path.exists(self.audio_path):
      try:
        os.remove(self.audio_path)
      except Exception:
        pass
    self.destroy()


if __name__ == "__main__":
  app = YTLooperApp()
  app.mainloop()