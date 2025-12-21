import wx
import wx.media
import os

AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg")


class MusicPlayer(wx.Frame):
    def _init_(self):
        super()._init_(None, title="Simple Music Player", size=(500, 400))

        panel = wx.Panel(self)

        self.media = wx.media.MediaCtrl(panel, style=wx.SIMPLE_BORDER)
        self.playlist = []
        self.current_index = -1

        # --- Widgets ---
        self.playlist_box = wx.ListBox(panel)
        self.playlist_box.Bind(wx.EVT_LISTBOX_DCLICK, self.play_selected)

        self.now_label = wx.StaticText(panel, label="Now Playing: None")

        self.btn_add = wx.Button(panel, label="Add Songs")
        self.btn_add.Bind(wx.EVT_BUTTON, self.add_songs)

        self.btn_play = wx.Button(panel, label="Play / Pause")
        self.btn_play.Bind(wx.EVT_BUTTON, self.play_pause)

        self.btn_stop = wx.Button(panel, label="Stop")
        self.btn_stop.Bind(wx.EVT_BUTTON, self.stop_song)

        # --- Layout ---
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.playlist_box, 1, wx.EXPAND | wx.ALL, 10)
        vbox.Add(self.now_label, 0, wx.ALIGN_CENTER | wx.ALL, 5)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        hbox.Add(self.btn_add, 1, wx.ALL, 5)
        hbox.Add(self.btn_play, 1, wx.ALL, 5)
        hbox.Add(self.btn_stop, 1, wx.ALL, 5)

        vbox.Add(hbox, 0, wx.EXPAND)
        vbox.Add(self.media, 0)

        panel.SetSizer(vbox)
        self.Centre()
        self.Show()

    # ---------------- Playlist Feature ----------------
    def add_songs(self, event):
        dialog = wx.FileDialog(self, "Select Music Files", wildcard="Audio Files (.mp3;.wav;.ogg)|.mp3;.wav;.ogg",
                               style=wx.FD_OPEN | wx.FD_MULTIPLE)

        if dialog.ShowModal() == wx.ID_OK:
            paths = dialog.GetPaths()
            for path in paths:
                filename = os.path.basename(path)
                self.playlist.append(path)
                self.playlist_box.Append(filename)

        dialog.Destroy()

    # ---------------- Play Music ----------------
    def play_selected(self, event):
        selected = self.playlist_box.GetSelection()
        if selected == wx.NOT_FOUND:
            return

        self.current_index = selected
        self.play_song()

    def play_song(self):
        path = self.playlist[self.current_index]
        self.media.Load(path)
        self.media.Play()
        song_name = os.path.basename(path)
        self.now_label.SetLabel(f"Now Playing: {song_name}")

    def play_pause(self, event):
        if self.media.GetState() == wx.media.MEDIASTATE_PLAYING:
            self.media.Pause()
        else:
            if self.current_index == -1:
                wx.MessageBox("Select a song first!", "Info")
                return
            self.media.Play()

    def stop_song(self, event):
        self.media.Stop()
        self.now_label.SetLabel("Now Playing: None")


if __name__ == "_main_":
    app = wx.App(False)
    MusicPlayer()
    app.MainLoop()