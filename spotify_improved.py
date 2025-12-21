# auraflow_simple.py
import os
import json
import random
import wx
import pygame

# Optional: mutagen for track length detection
try:
    from mutagen import File as MutagenFile
    MUTAGEN = True
except Exception:
    MUTAGEN = False

# Initialize pygame mixer once
try:
    pygame.mixer.init()
except Exception as e:
    print("Warning: pygame.mixer.init() failed:", e)

# Constants
SONG_DIR = "songs"
PLAYLISTS_FILE = "playlists.json"
SUPPORTED_EXT = (".mp3", ".wav", ".ogg", ".flac", ".m4a")


def get_track_length(path):
    """Return length in seconds using mutagen if available, else None."""
    if not MUTAGEN:
        return None
    try:
        f = MutagenFile(path)
        if f is None or not hasattr(f, "info") or not hasattr(f.info, "length"):
            return None
        return int(f.info.length)
    except Exception:
        return None


class AuraFlowSimple(wx.Frame):
    def __init__(self):
        super().__init__(None, title="AURAFLOW (Simple)", size=(980, 600))
        self.Center()

        # State
        self.volume = 0.6
        self.song_folder = SONG_DIR
        self.all_songs = self.scan_songs()
        self.display_songs = list(self.all_songs)
        self.playlists = self.load_playlists()
        self.play_queue = []
        self.current_index = -1
        self.shuffle = False
        self.repeat = False
        self.track_len = None
        self.last_pos = 0
        self.seek_supported = {}

        # Build UI
        self.build_ui()

        # Timer for updating seek/time
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.timer.Start(700)

        self.Show()

    # ---------- scan & playlists ----------
    def scan_songs(self):
        if not os.path.isdir(self.song_folder):
            os.makedirs(self.song_folder, exist_ok=True)
            wx.MessageBox(f"Created '{self.song_folder}' folder. Put audio files there.", "Info", wx.OK | wx.ICON_INFORMATION)
            return []
        return [f for f in os.listdir(self.song_folder) if f.lower().endswith(SUPPORTED_EXT)]

    def load_playlists(self):
        if os.path.exists(PLAYLISTS_FILE):
            try:
                with open(PLAYLISTS_FILE, "r", encoding="utf-8") as fh:
                    return json.load(fh)
            except Exception:
                return {}
        return {}

    def save_playlists(self):
        try:
            with open(PLAYLISTS_FILE, "w", encoding="utf-8") as fh:
                json.dump(self.playlists, fh, indent=2)
        except Exception as e:
            wx.MessageBox(f"Could not save playlists: {e}", "Error", wx.OK | wx.ICON_ERROR)

    # ---------- UI ----------
    def build_ui(self):
        panel = wx.Panel(self)
        hbox = wx.BoxSizer(wx.HORIZONTAL)

        # Left sidebar
        left = wx.BoxSizer(wx.VERTICAL)
        brand = wx.StaticText(panel, label="AURAFLOW")
        brand.SetFont(wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        left.Add(brand, 0, wx.ALL | wx.ALIGN_CENTER, 20)

        for name in ("Home", "Search", "Your Library", "Create Playlist"):
            btn = wx.Button(panel, label=name)
            btn.Bind(wx.EVT_BUTTON, self.on_nav)
            left.Add(btn, 0, wx.EXPAND | wx.ALL, 6)

        left.AddStretchSpacer()
        hbox.Add(left, 0, wx.EXPAND)

        # Right area (views + player)
        right_v = wx.BoxSizer(wx.VERTICAL)

        self.book = wx.Simplebook(panel)
        # Home view
        self.home_panel = wx.Panel(self.book)
        home_sizer = wx.BoxSizer(wx.VERTICAL)
        lbl = wx.StaticText(self.home_panel, label="Music Library")
        lbl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        home_sizer.Add(lbl, 0, wx.ALL, 8)
        self.song_list = wx.ListBox(self.home_panel, choices=self.display_songs, style=wx.LB_SINGLE)
        self.song_list.Bind(wx.EVT_LISTBOX_DCLICK, self.on_play_selected)
        self.song_list.Bind(wx.EVT_CONTEXT_MENU, self.on_song_context)
        home_sizer.Add(self.song_list, 1, wx.EXPAND | wx.ALL, 6)
        self.home_panel.SetSizer(home_sizer)
        self.book.AddPage(self.home_panel, "Home")

        # Search view
        self.search_panel = wx.Panel(self.book)
        s_sizer = wx.BoxSizer(wx.VERTICAL)
        s_lbl = wx.StaticText(self.search_panel, label="Search")
        s_lbl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        s_sizer.Add(s_lbl, 0, wx.ALL, 8)
        ss = wx.BoxSizer(wx.HORIZONTAL)
        self.search_box = wx.TextCtrl(self.search_panel)
        self.search_box.Bind(wx.EVT_TEXT, self.on_search)
        clear = wx.Button(self.search_panel, label="Clear")
        clear.Bind(wx.EVT_BUTTON, lambda e: self.search_box.SetValue(""))
        ss.Add(self.search_box, 1, wx.EXPAND | wx.RIGHT, 6)
        ss.Add(clear, 0)
        s_sizer.Add(ss, 0, wx.EXPAND | wx.ALL, 6)
        self.search_panel.SetSizer(s_sizer)
        self.book.AddPage(self.search_panel, "Search")

        # Library view (playlists)
        self.library_panel = wx.Panel(self.book)
        lib_sizer = wx.BoxSizer(wx.HORIZONTAL)
        left_lib = wx.BoxSizer(wx.VERTICAL)
        lib_lbl = wx.StaticText(self.library_panel, label="Your Library")
        lib_lbl.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        left_lib.Add(lib_lbl, 0, wx.ALL, 8)
        self.playlist_list = wx.ListBox(self.library_panel, choices=list(self.playlists.keys()))
        self.playlist_list.Bind(wx.EVT_LISTBOX, self.on_playlist_select)
        left_lib.Add(self.playlist_list, 1, wx.EXPAND | wx.ALL, 6)
        del_btn = wx.Button(self.library_panel, label="Delete Playlist")
        del_btn.Bind(wx.EVT_BUTTON, self.on_delete_playlist)
        left_lib.Add(del_btn, 0, wx.ALL | wx.ALIGN_RIGHT, 6)
        lib_sizer.Add(left_lib, 1, wx.EXPAND)

        right_lib = wx.BoxSizer(wx.VERTICAL)
        right_lib.Add(wx.StaticText(self.library_panel, label="Playlist Songs"), 0, wx.ALL, 8)
        self.playlist_songs = wx.ListBox(self.library_panel, choices=[])
        self.playlist_songs.Bind(wx.EVT_LISTBOX_DCLICK, self.on_play_selected_from_playlist)
        right_lib.Add(self.playlist_songs, 1, wx.EXPAND | wx.ALL, 6)
        lib_sizer.Add(right_lib, 2, wx.EXPAND)
        self.library_panel.SetSizer(lib_sizer)
        self.book.AddPage(self.library_panel, "Library")

        # Create playlist view
        self.create_panel = wx.Panel(self.book)
        cp_sizer = wx.BoxSizer(wx.VERTICAL)
        cp_sizer.Add(wx.StaticText(self.create_panel, label="Create / Save Playlist"), 0, wx.ALL, 8)
        cp_sizer.Add(wx.StaticText(self.create_panel, label="Select songs in Home (right-click) and add to preview."), 0, wx.ALL, 4)
        self.playlist_name = wx.TextCtrl(self.create_panel, value="Enter Playlist Name")
        cp_sizer.Add(self.playlist_name, 0, wx.EXPAND | wx.ALL, 6)
        self.preview_list = wx.ListBox(self.create_panel, choices=[])
        cp_sizer.Add(self.preview_list, 1, wx.EXPAND | wx.ALL, 6)
        row = wx.BoxSizer(wx.HORIZONTAL)
        save_btn = wx.Button(self.create_panel, label="Save Playlist")
        save_btn.Bind(wx.EVT_BUTTON, self.on_save_playlist)
        clear_btn = wx.Button(self.create_panel, label="Clear Preview")
        clear_btn.Bind(wx.EVT_BUTTON, lambda e: self.preview_list.Set([]))
        row.Add(save_btn, 0, wx.ALL, 6)
        row.Add(clear_btn, 0, wx.ALL, 6)
        cp_sizer.Add(row, 0, wx.ALIGN_RIGHT)
        self.create_panel.SetSizer(cp_sizer)
        self.book.AddPage(self.create_panel, "Create Playlist")

        # Add book to right_v
        right_v.Add(self.book, 1, wx.EXPAND | wx.ALL, 8)

        # --- Now Playing row (separate so it doesn't overlap)
        now_row = wx.BoxSizer(wx.HORIZONTAL)
        self.now_label = wx.StaticText(panel, label="Now Playing: None")
        now_row.Add(self.now_label, 1, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 8)
        right_v.Add(now_row, 0, wx.EXPAND | wx.BOTTOM, 4)

        # Seekbar with times
        seek_row = wx.BoxSizer(wx.HORIZONTAL)
        self.cur_time = wx.StaticText(panel, label="00:00")
        self.seek = wx.Slider(panel, value=0, minValue=0, maxValue=1000, style=wx.SL_HORIZONTAL)
        self.seek.Bind(wx.EVT_SLIDER, self.on_seek)
        self.total_time = wx.StaticText(panel, label="--:--")
        seek_row.Add(self.cur_time, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 8)
        seek_row.Add(self.seek, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        seek_row.Add(self.total_time, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        right_v.Add(seek_row, 0, wx.EXPAND | wx.BOTTOM, 6)

        # Controls row
        ctrl_row = wx.BoxSizer(wx.HORIZONTAL)
        self.prev_btn = wx.Button(panel, label="⏮")
        self.play_btn = wx.Button(panel, label="▶")
        self.pause_btn = wx.Button(panel, label="⏸")
        self.stop_btn = wx.Button(panel, label="⏹")
        self.next_btn = wx.Button(panel, label="⏭")

        for b, fn in ((self.prev_btn, self.on_prev), (self.play_btn, self.on_play_btn),
                      (self.pause_btn, self.on_pause), (self.stop_btn, self.on_stop),
                      (self.next_btn, self.on_next)):
            b.Bind(wx.EVT_BUTTON, fn)
            b.SetMinSize((60, 36))
            ctrl_row.Add(b, 0, wx.ALL, 4)

        # Shuffle & Repeat
        self.shuffle_btn = wx.ToggleButton(panel, label="Shuffle")
        self.repeat_btn = wx.ToggleButton(panel, label="Repeat")
        self.shuffle_btn.Bind(wx.EVT_TOGGLEBUTTON, lambda e: self.set_shuffle(self.shuffle_btn.GetValue()))
        self.repeat_btn.Bind(wx.EVT_TOGGLEBUTTON, lambda e: self.set_repeat(self.repeat_btn.GetValue()))
        ctrl_row.Add(self.shuffle_btn, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)
        ctrl_row.Add(self.repeat_btn, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)

        # Spacer
        ctrl_row.AddStretchSpacer()

        # Volume
        ctrl_row.Add(wx.StaticText(panel, label="Vol:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.vol_slider = wx.Slider(panel, value=int(self.volume * 100), minValue=0, maxValue=100, style=wx.SL_HORIZONTAL)
        self.vol_slider.SetMinSize((140, -1))
        self.vol_slider.Bind(wx.EVT_SLIDER, self.on_vol)
        ctrl_row.Add(self.vol_slider, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)

        right_v.Add(ctrl_row, 0, wx.EXPAND)
        hbox.Add(right_v, 1, wx.EXPAND)

        panel.SetSizer(hbox)

    # ---------- navigation ----------
    def on_nav(self, evt):
        label = evt.GetEventObject().GetLabel()
        self.book.SetSelection({"Home": 0, "Search": 1, "Your Library": 2, "Create Playlist": 3}[label])
        # update lists when navigating
        if label == "Home":
            self.refresh_song_list()
        if label == "Your Library":
            self.playlist_list.Set(list(self.playlists.keys()))

    # ---------- search ----------
    def on_search(self, evt):
        q = self.search_box.GetValue().lower()
        if q:
            self.display_songs = [s for s in self.all_songs if q in s.lower()]
        else:
            self.display_songs = list(self.all_songs)
        self.song_list.Set(self.display_songs)
        self.book.SetSelection(0)

    def refresh_song_list(self):
        self.all_songs = self.scan_songs()
        self.display_songs = list(self.all_songs)
        self.song_list.Set(self.display_songs)

    # ---------- context menu (add to playlist/preview) ----------
    def on_song_context(self, evt):
        pos = evt.GetPosition()
        pos = self.song_list.ScreenToClient(pos)
        idx = self.song_list.HitTest(pos)
        if idx == wx.NOT_FOUND:
            return
        song = self.display_songs[idx]
        menu = wx.Menu()
        add_sub = wx.Menu()
        for pname in list(self.playlists.keys()):
            item = add_sub.Append(wx.ID_ANY, pname)
            self.Bind(wx.EVT_MENU, lambda ev, p=pname, s=song: self.add_to_playlist(p, s), item)
        menu.AppendSubMenu(add_sub, "Add to Playlist")
        item2 = menu.Append(wx.ID_ANY, "Add to Preview (Create Playlist)")
        self.Bind(wx.EVT_MENU, lambda ev, s=song: self.add_to_preview(s), item2)
        self.PopupMenu(menu)
        menu.Destroy()

    def add_to_playlist(self, pname, song):
        if pname not in self.playlists:
            self.playlists[pname] = []
        if song not in self.playlists[pname]:
            self.playlists[pname].append(song)
            self.save_playlists()
            wx.MessageBox(f"Added '{song}' to '{pname}'", "Info", wx.OK | wx.ICON_INFORMATION)
            # refresh playlist view
            self.playlist_list.Set(list(self.playlists.keys()))

    def add_to_preview(self, song):
        items = list(self.preview_list.GetItems())
        items.append(song)
        self.preview_list.Set(items)
        wx.MessageBox("Added to preview. Go to Create Playlist to save.", "Info", wx.OK | wx.ICON_INFORMATION)

    # ---------- create/save playlist ----------
    def on_save_playlist(self, evt):
        name = self.playlist_name.GetValue().strip()
        if not name or name == "Enter Playlist Name":
            wx.MessageBox("Enter a valid playlist name.", "Error", wx.OK | wx.ICON_ERROR)
            return
        songs = list(self.preview_list.GetItems())
        if not songs:
            wx.MessageBox("No songs in preview.", "Error", wx.OK | wx.ICON_ERROR)
            return
        self.playlists[name] = songs
        self.save_playlists()
        self.playlist_list.Set(list(self.playlists.keys()))
        self.preview_list.Set([])
        self.playlist_name.SetValue("Enter Playlist Name")
        wx.MessageBox(f"Saved playlist '{name}'.", "Success", wx.OK | wx.ICON_INFORMATION)

    def on_playlist_select(self, evt):
        sel = evt.GetSelection()
        if sel == wx.NOT_FOUND:
            return
        name = self.playlist_list.GetString(sel)
        songs = self.playlists.get(name, [])
        songs = [s for s in songs if s in self.all_songs]
        self.playlist_songs.Set(songs)

    def on_delete_playlist(self, evt):
        sel = self.playlist_list.GetSelection()
        if sel == wx.NOT_FOUND:
            wx.MessageBox("Select a playlist first.", "Info", wx.OK | wx.ICON_INFORMATION)
            return
        name = self.playlist_list.GetString(sel)
        dlg = wx.MessageDialog(self, f"Delete '{name}'?", "Confirm", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION)
        if dlg.ShowModal() == wx.ID_YES:
            self.playlists.pop(name, None)
            self.save_playlists()
            self.playlist_list.Set(list(self.playlists.keys()))
            self.playlist_songs.Set([])

    # ---------- playback actions ----------
    def on_play_selected(self, evt):
        sel = self.song_list.GetSelection()
        if sel == wx.NOT_FOUND:
            return
        song = self.display_songs[sel]
        # queue all displayed songs so Next/Prev works
        self.play_queue = list(self.display_songs)
        try:
            self.current_index = self.play_queue.index(song)
        except ValueError:
            self.current_index = 0
        self.start_playback()

    def on_play_selected_from_playlist(self, evt):
        sel = self.playlist_songs.GetSelection()
        if sel == wx.NOT_FOUND:
            return
        song = self.playlist_songs.GetString(sel)
        self.play_queue = [song]
        self.current_index = 0
        self.start_playback()

    def start_playback(self):
        if not self.play_queue or self.current_index < 0 or self.current_index >= len(self.play_queue):
            return
        song = self.play_queue[self.current_index]
        path = os.path.join(self.song_folder, song)
        if not os.path.exists(path):
            wx.MessageBox(f"File missing: {path}", "Error", wx.OK | wx.ICON_ERROR)
            return
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(0)
            pygame.mixer.music.set_volume(self.volume)
        except Exception as e:
            wx.MessageBox(f"Playback failed: {e}", "Error", wx.OK | wx.ICON_ERROR)
            return

        # update UI
        self.now_label.SetLabel(f"Now Playing: {song}")
        self.track_len = get_track_length(path)
        if self.track_len:
            self.total_time.SetLabel(self.format_time(self.track_len))
            try:
                self.seek.SetRange(0, self.track_len)
            except Exception:
                self.seek.SetRange(0, 1000)
        else:
            self.total_time.SetLabel("--:--")
            self.seek.SetRange(0, 1000)

        # warm seek support for this file
        if song not in self.seek_supported:
            supported = True
            try:
                pygame.mixer.music.set_pos(0)
            except Exception:
                supported = False
            self.seek_supported[song] = supported

        self.last_pos = 0

    def on_play_btn(self, evt):
        # If nothing loaded, start first queued song
        if self.current_index == -1 and self.play_queue:
            self.current_index = 0
            self.start_playback()
            return
        try:
            pygame.mixer.music.unpause()
        except Exception:
            pass

    def on_pause(self, evt):
        try:
            pygame.mixer.music.pause()
        except Exception:
            pass

    def on_stop(self, evt):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def on_next(self, evt):
        if not self.play_queue:
            return
        if self.shuffle:
            self.current_index = random.randrange(len(self.play_queue))
        else:
            self.current_index += 1
            if self.current_index >= len(self.play_queue):
                if self.repeat:
                    self.current_index = 0
                else:
                    pygame.mixer.music.stop()
                    return
        self.start_playback()

    def on_prev(self, evt):
        if not self.play_queue:
            return
        if self.shuffle:
            self.current_index = random.randrange(len(self.play_queue))
        else:
            self.current_index -= 1
            if self.current_index < 0:
                if self.repeat:
                    self.current_index = len(self.play_queue) - 1
                else:
                    self.current_index = 0
        self.start_playback()

    def set_shuffle(self, v):
        self.shuffle = bool(v)

    def set_repeat(self, v):
        self.repeat = bool(v)

    def on_vol(self, evt):
        self.volume = self.vol_slider.GetValue() / 100.0
        try:
            pygame.mixer.music.set_volume(self.volume)
        except Exception:
            pass

    # ---------- seeking ----------
    def on_seek(self, evt):
        # Guard against programmatic updates
        if not pygame.mixer.get_init():
            return
        if self.track_len is None:
            return
        if not self.play_queue or self.current_index < 0:
            return
        song = self.play_queue[self.current_index]
        supported = self.seek_supported.get(song, None)
        if supported is False:
            # show single message
            if not getattr(self, "_seek_warn_shown", False):
                wx.MessageBox("Seeking unsupported for this file on your system.", "Info", wx.OK | wx.ICON_INFORMATION)
                self._seek_warn_shown = True
            return
        pos = self.seek.GetValue()
        try:
            pygame.mixer.music.set_pos(pos)
        except Exception:
            self.seek_supported[song] = False
            if not getattr(self, "_seek_warn_shown", False):
                wx.MessageBox("Seeking unsupported for this file on your system.", "Info", wx.OK | wx.ICON_INFORMATION)
                self._seek_warn_shown = True

    # ---------- timer update ----------
    def on_timer(self, evt):
        if not pygame.mixer.get_init():
            return
        try:
            pos_ms = pygame.mixer.music.get_pos()
            busy = pygame.mixer.music.get_busy()
            if pos_ms != -1:
                pos = int(pos_ms / 1000)
            else:
                pos = self.last_pos
            self.last_pos = pos

            # update seek/time if we have length
            if self.track_len:
                if pos < 0:
                    pos = 0
                if pos > self.track_len:
                    pos = self.track_len
                try:
                    self.seek.SetValue(pos)
                except Exception:
                    pass
                self.cur_time.SetLabel(self.format_time(pos))
                # detect end
                if pos >= max(0, self.track_len - 1) and not busy:
                    wx.CallAfter(self.on_track_end)
            else:
                if pos_ms != -1:
                    self.cur_time.SetLabel(self.format_time(pos))
        except Exception:
            pass

    def on_track_end(self):
        if self.repeat:
            self.start_playback()
            return
        if self.shuffle:
            if self.play_queue:
                new = random.randrange(len(self.play_queue))
                self.current_index = new
                self.start_playback()
                return
        # normal next
        if self.play_queue and (self.current_index + 1) < len(self.play_queue):
            self.current_index += 1
            self.start_playback()
        else:
            pygame.mixer.music.stop()

    # ---------- utilities ----------
    @staticmethod
    def format_time(sec):
        if sec is None:
            return "--:--"
        try:
            m = int(sec // 60)
            s = int(sec % 60)
            return f"{m:02d}:{s:02d}"
        except Exception:
            return "--:--"


if __name__ == "__main__":
    app = wx.App(False)
    wnd = AuraFlowSimple()
    app.MainLoop()


