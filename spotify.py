import sys
import os
import pygame
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class SpotifyClone(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Sportify App")
        self.setGeometry(200, 100, 1000, 600)

        # ----------------------------------------
        # Initialize pygame audio
        # ----------------------------------------
        pygame.mixer.init()

        # Path to your songs folder
        self.song_folder = "songs"
        self.songs = [f for f in os.listdir(self.song_folder) if f.endswith((".mp3", ".wav"))]

        # Main UI Layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout()
        main_widget.setLayout(main_layout)

        # ------------------------------
        # LEFT SIDEBAR
        # ------------------------------
        sidebar = QVBoxLayout()
        sidebar.setSpacing(20)

        title = QLabel("SPORTIFY")
        title.setFont(QFont("Arial", 22, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)

        home_btn = QPushButton("Home")
        search_btn = QPushButton("Search")
        library_btn = QPushButton("Your Library")
        playlist_btn = QPushButton("Create Playlist")

        for btn in (home_btn, search_btn, library_btn, playlist_btn):
            btn.setFixedHeight(40)

        sidebar.addWidget(title)
        sidebar.addWidget(home_btn)
        sidebar.addWidget(search_btn)
        sidebar.addWidget(library_btn)
        sidebar.addWidget(playlist_btn)
        sidebar.addStretch()

        # ------------------------------
        # CENTER - SONG LIST
        # ------------------------------
        center_layout = QVBoxLayout()

        heading = QLabel("Music Library")
        heading.setFont(QFont("Arial", 18))

        self.song_list = QListWidget()
        self.song_list.addItems(self.songs)

        # Connect double-click to play_song()
        self.song_list.itemDoubleClicked.connect(self.play_selected_song)

        center_layout.addWidget(heading)
        center_layout.addWidget(self.song_list)

        # ------------------------------
        # BOTTOM PLAYER BAR
        # ------------------------------
        player_layout = QHBoxLayout()

        self.play_btn = QPushButton("▶")
        self.pause_btn = QPushButton("⏸")
        self.stop_btn = QPushButton("⏹")

        self.play_btn.clicked.connect(self.resume_song)
        self.pause_btn.clicked.connect(self.pause_song)
        self.stop_btn.clicked.connect(self.stop_song)

        for btn in (self.play_btn, self.pause_btn, self.stop_btn):
            btn.setFixedSize(60, 40)

        player_layout.addWidget(self.play_btn)
        player_layout.addWidget(self.pause_btn)
        player_layout.addWidget(self.stop_btn)

        # ------------------------------
        # COMBINE LAYOUTS
        # ------------------------------
        full_layout = QVBoxLayout()
        main_layout.addLayout(sidebar, 20)
        full_layout.addLayout(center_layout, 80)
        full_layout.addLayout(player_layout, 10)
        main_layout.addLayout(full_layout)

        self.show()

    # ----------------------------------------
    # PLAY A SONG
    # ----------------------------------------
    def play_selected_song(self):
        selected = self.song_list.currentItem().text()
        song_path = os.path.join(self.song_folder, selected)

        pygame.mixer.music.load(song_path)
        pygame.mixer.music.play()

    def pause_song(self):
        pygame.mixer.music.pause()

    def resume_song(self):
        pygame.mixer.music.unpause()

    def stop_song(self):
        pygame.mixer.music.stop()


# Run App
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SpotifyClone()
    sys.exit(app.exec_())
