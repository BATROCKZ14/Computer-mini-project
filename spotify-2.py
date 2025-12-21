import sys
import os
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QPushButton, QListWidget, QLabel, 
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, QSize
from pygame import mixer

class SpotifyPyQtApp(QMainWindow):
    """A basic music player GUI using PySide6 and Pygame Mixer."""
    def __init__(self):
        super().__init__()
        
        # --- 1. Window Setup ---
        self.setWindowTitle("Basic Music Player (PySide6)")
        self.setGeometry(100, 100, 600, 400) # x, y, width, height
        
        # Initialize central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        
        # --- 2. Pygame Mixer Initialization ---
        try:
            mixer.init() 
        except Exception as e:
            QMessageBox.critical(self, "Audio Error", f"Could not initialize audio mixer: {e}")
            return

        self.current_song_path = ""
        self.is_paused = False
        self.playlist_files = [] # Stores full file paths

        # --- 3. Build GUI Components ---
        self._create_widgets()
        self._setup_layout()

    # --- Widget Creation ---
    def _create_widgets(self):
        # Playlist List
        self.playlist_list = QListWidget()
        self.playlist_list.setSelectionMode(QListWidget.SingleSelection)
        
        # Current Song Label
        self.song_label = QLabel("No Song Loaded")
        self.song_label.setAlignment(Qt.AlignCenter)
        self.song_label.setStyleSheet("font-size: 14pt; padding: 5px; background-color: #333; color: white;")
        
        # Control Buttons
        self.add_button = QPushButton("➕ Add Song")
        self.play_button = QPushButton("▶️ Play")
        self.pause_button = QPushButton("⏸️ Pause")
        self.stop_button = QPushButton("⏹️ Stop")
        
        # Connect signals (events) to slots (methods)
        self.add_button.clicked.connect(self.add_song)
        self.play_button.clicked.connect(self.play_selected_song)
        self.pause_button.clicked.connect(self.pause_unpause)
        self.stop_button.clicked.connect(self.stop_song)

    # --- Layout Setup ---
    def _setup_layout(self):
        # 1. Song Label
        self.main_layout.addWidget(self.song_label)

        # 2. Playlist List (Takes up most space)
        self.main_layout.addWidget(self.playlist_list)
        
        # 3. Control Button Frame
        self.control_layout = QHBoxLayout()
        self.control_layout.addWidget(self.add_button)
        self.control_layout.addWidget(self.play_button)
        self.control_layout.addWidget(self.pause_button)
        self.control_layout.addWidget(self.stop_button)
        
        self.main_layout.addLayout(self.control_layout)

    # ------------------------------------------------------------------
    # --- Methods (Slots) ---
    # ------------------------------------------------------------------

    def add_song(self):
        """Opens a file dialog to select a song and adds it to the list."""
        file_dialog = QFileDialog(self)
        # Get path(s) selected by the user
        song_paths, _ = file_dialog.getOpenFileNames(
            self, 
            "Choose Song(s)", 
            os.path.expanduser("~"), # Start directory
            "MP3 Files (*.mp3);;All Files (*.*)"
        )
        
        if song_paths:
            for song_path in song_paths:
                self.playlist_files.append(song_path)
                song_title = os.path.basename(song_path)
                self.playlist_list.addItem(song_title)
            print(f"Added {len(song_paths)} song(s).")


    def play_selected_song(self):
        """Plays the song currently selected in the playlist list."""
        selected_items = self.playlist_list.selectedItems()
        
        if not selected_items:
            self.song_label.setText("Please select a song to play.")
            return

        # Get the index of the first selected item
        selected_index = self.playlist_list.row(selected_items[0])
        song_to_play_path = self.playlist_files[selected_index]
        
        try:
            # Stop any currently playing music
            mixer.music.stop()
            
            # Load and play the new song
            mixer.music.load(song_to_play_path)
            mixer.music.play()
            
            self.current_song_path = song_to_play_path
            song_title = os.path.basename(song_to_play_path)
            self.song_label.setText(f"▶️ Now Playing: {song_title}")
            self.is_paused = False
            self.pause_button.setText("⏸️ Pause")

        except Exception as e:
            self.song_label.setText(f"Error playing song: {os.path.basename(song_to_play_path)}")
            QMessageBox.critical(self, "Playback Error", f"Failed to play {os.path.basename(song_to_play_path)}: {e}")
            
            
    def pause_unpause(self):
        """Pauses the current song or unpauses it."""
        if not self.current_song_path:
            return

        if self.is_paused:
            mixer.music.unpause()
            self.pause_button.setText("⏸️ Pause")
            song_title = os.path.basename(self.current_song_path)
            self.song_label.setText(f"▶️ Now Playing: {song_title}")
            self.is_paused = False
        else:
            mixer.music.pause()
            self.pause_button.setText("▶️ Resume")
            song_title = os.path.basename(self.current_song_path)
            self.song_label.setText(f"⏸️ Paused: {song_title}")
            self.is_paused = True

    def stop_song(self):
        """Stops the current song."""
        mixer.music.stop()
        self.current_song_path = ""
        self.is_paused = False
        self.pause_button.setText("⏸️ Pause")
        self.song_label.setText("⏹️ Playback Stopped.")


# --- Run the App ---
if __name__ == "__main__":
    # Ensure the Pygame mixer is cleaned up when the app closes
    def cleanup():
        if mixer.get_init():
            mixer.quit()

    app = QApplication(sys.argv)
    app.aboutToQuit.connect(cleanup) # Connect cleanup function to app exit
    
    window = SpotifyPyQtApp()
    window.show()
    
    sys.exit(app.exec())