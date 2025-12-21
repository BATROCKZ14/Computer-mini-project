import sys
import os
import pygame
import wx
import wx.lib.newevent


class SpotifyClone(wx.Frame):
    def __init__(self, parent, title):
        super(SpotifyClone, self).__init__(parent, title=title, size=(1000, 600))

        # ----------------------------------------
        # Application State & Initialization
        # ----------------------------------------
        pygame.mixer.init()
        self.current_volume = 0.5
        pygame.mixer.music.set_volume(self.current_volume) 
        self.song_folder = "songs"
        
        if os.path.isdir(self.song_folder):
            self.all_songs = [f for f in os.listdir(self.song_folder) if f.endswith((".mp3", ".wav"))]
        else:
            self.all_songs = []
            wx.MessageBox(f"The song folder '{self.song_folder}' was not found. Please create it and add music files.", 
                          "Error", wx.OK | wx.ICON_ERROR)
            
        self.songs_to_display = list(self.all_songs) 
        
        self.current_playlist = []
        self.playlists = {"Favorites": []} 

        # Main Panel and Layouts
        panel = wx.Panel(self)
        main_layout = wx.BoxSizer(wx.HORIZONTAL)

        # ------------------------------
        # LEFT SIDEBAR
        # ------------------------------
        sidebar_panel = wx.Panel(panel, size=(200, -1))
        sidebar = wx.BoxSizer(wx.VERTICAL)
        sidebar.SetMinSize((200, -1))

        title = wx.StaticText(sidebar_panel, label="AURAFLOW")
        font = wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        title.SetFont(font)
        sidebar.Add(title, 0, wx.ALL | wx.ALIGN_CENTER, 20)
        
        self.views = {
            "Home": 0, 
            "Search": 1, 
            "Your Library": 2, 
            "Create Playlist": 3
        }
        
        home_btn = wx.Button(sidebar_panel, label="Home")
        search_btn = wx.Button(sidebar_panel, label="Search")
        library_btn = wx.Button(sidebar_panel, label="Your Library")
        playlist_btn = wx.Button(sidebar_panel, label="Create Playlist")
        
        for btn in (home_btn, search_btn, library_btn, playlist_btn):
            btn.Bind(wx.EVT_BUTTON, self.on_sidebar_button_click)
            sidebar.Add(btn, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
            
        sidebar.AddStretchSpacer(1) 

        sidebar_panel.SetSizer(sidebar)
        main_layout.Add(sidebar_panel, 0, wx.EXPAND)

        # ------------------------------
        # RIGHT SIDE - VIEW SWITCHER & PLAYER
        # ------------------------------
        right_panel = wx.Panel(panel)
        full_layout = wx.BoxSizer(wx.VERTICAL)

        self.view_switcher = wx.Simplebook(right_panel)
        
        # --- 1. Music Library View (Home) ---
        self.music_library_view = self.create_music_library_view(self.view_switcher)
        self.view_switcher.AddPage(self.music_library_view, "Home") 
        
        # --- 2. Search View ---
        self.search_view = self.create_search_view(self.view_switcher)
        self.view_switcher.AddPage(self.search_view, "Search") 
        
        # --- 3. Your Library View (Updated) ---
        self.library_view = self.create_library_view(self.view_switcher)
        self.view_switcher.AddPage(self.library_view, "Library") 
        
        # --- 4. Create Playlist View ---
        self.playlist_view = self.create_playlist_view(self.view_switcher)
        self.view_switcher.AddPage(self.playlist_view, "Playlist")

        full_layout.Add(self.view_switcher, 1, wx.EXPAND | wx.ALL, 10) 

        # BOTTOM PLAYER BAR 
        player_layout = wx.BoxSizer(wx.HORIZONTAL)
        self.play_btn = wx.Button(right_panel, label="▶")
        self.pause_btn = wx.Button(right_panel, label="⏸")
        self.stop_btn = wx.Button(right_panel, label="⏹")
        self.play_btn.Bind(wx.EVT_BUTTON, self.resume_song)
        self.pause_btn.Bind(wx.EVT_BUTTON, self.pause_song)
        self.stop_btn.Bind(wx.EVT_BUTTON, self.stop_song)

        volume_label = wx.StaticText(right_panel, label="Vol:")
        self.volume_slider = wx.Slider(right_panel, value=50, minValue=0, maxValue=100,
                                       style=wx.SL_HORIZONTAL | wx.SL_AUTOTICKS | wx.SL_LABELS)
        self.volume_slider.Bind(wx.EVT_SLIDER, self.change_volume)

        player_layout.Add(volume_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 10)
        player_layout.Add(self.volume_slider, 1, wx.EXPAND | wx.ALL, 5)
        player_layout.AddStretchSpacer(1)
        for btn in (self.play_btn, self.pause_btn, self.stop_btn):
            btn.SetMinSize((60, 40))
            player_layout.Add(btn, 0, wx.ALL, 5)
        player_layout.AddStretchSpacer(1)

        full_layout.Add(player_layout, 0, wx.EXPAND | wx.BOTTOM, 10)
        right_panel.SetSizer(full_layout)
        main_layout.Add(right_panel, 1, wx.EXPAND)
        panel.SetSizer(main_layout)
        self.Layout()
        self.Show()
    
    # ----------------------------------------
    # View Creation methods
    # ----------------------------------------
    
    def create_music_library_view(self, parent):
        panel = wx.Panel(parent)
        center_layout = wx.BoxSizer(wx.VERTICAL)

        heading = wx.StaticText(panel, label="Music Library")
        heading.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))

        # Reverted to single-selection style for simplicity. Use wx.LB_EXTENDED to allow multi-select.
        self.song_list = wx.ListBox(panel, choices=self.songs_to_display, style=wx.LB_SINGLE) 
        self.song_list.Bind(wx.EVT_LISTBOX_DCLICK, self.play_selected_song)

        center_layout.Add(heading, 0, wx.ALL, 0)
        center_layout.Add(self.song_list, 1, wx.EXPAND | wx.TOP, 10)
        
        panel.SetSizer(center_layout)
        return panel
    
    def create_search_view(self, parent):
        panel = wx.Panel(parent)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        heading = wx.StaticText(panel, label="Search Music")
        heading.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        
        search_input_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.search_text = wx.TextCtrl(panel)
        
        # FIX: Removed the wx.EVT_TEXT_ENTER binding to fix the recurring wx/core.py error. 
        # Search now relies only on the explicit "Filter" button click.
        
        search_btn = wx.Button(panel, label="Filter")
        search_btn.Bind(wx.EVT_BUTTON, self.filter_songs) 

        search_input_sizer.Add(self.search_text, 1, wx.EXPAND | wx.RIGHT, 10)
        search_input_sizer.Add(search_btn, 0, wx.EXPAND)
        
        main_sizer.Add(heading, 0, wx.ALL, 10)
        main_sizer.Add(search_input_sizer, 0, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(wx.StaticText(panel, label="Tip: Enter search text above and click 'Filter'."), 0, wx.LEFT, 10)
        
        panel.SetSizer(main_sizer)
        return panel

    def create_library_view(self, parent):
        panel = wx.Panel(parent)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        heading = wx.StaticText(panel, label="Your Library")
        heading.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        
        self.library_list = wx.ListBox(panel, choices=list(self.playlists.keys()), style=wx.LB_SINGLE)
        
        main_sizer.Add(heading, 0, wx.ALL, 10)
        main_sizer.Add(self.library_list, 1, wx.EXPAND | wx.ALL, 10)
        
        panel.SetSizer(main_sizer)
        return panel

    def create_playlist_view(self, parent):
        panel = wx.Panel(parent)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        heading = wx.StaticText(panel, label="Create New Playlist")
        heading.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))

        self.playlist_name_text = wx.TextCtrl(panel, value="Enter Playlist Name")

        self.playlist_preview_list = wx.ListBox(panel, choices=[], style=wx.LB_SINGLE)
        self.playlist_preview_list.SetMinSize((-1, 150))

        save_btn = wx.Button(panel, label="Save Playlist")
        save_btn.Bind(wx.EVT_BUTTON, self.save_current_playlist)
        
        main_sizer.Add(heading, 0, wx.ALL, 10)
        main_sizer.Add(wx.StaticText(panel, label="1. Select songs in Home view, then click here."), 0, wx.LEFT | wx.TOP, 10)
        main_sizer.Add(wx.StaticText(panel, label="2. Playlist Name:"), 0, wx.LEFT | wx.TOP, 10)
        main_sizer.Add(self.playlist_name_text, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        main_sizer.Add(wx.StaticText(panel, label="3. Songs to Save:"), 0, wx.LEFT, 10)
        main_sizer.Add(self.playlist_preview_list, 1, wx.EXPAND | wx.ALL, 10)
        main_sizer.Add(save_btn, 0, wx.ALL | wx.ALIGN_RIGHT, 10)
        
        panel.SetSizer(main_sizer)
        return panel

    # ----------------------------------------
    # Playlist Functionality
    # ----------------------------------------
    def save_current_playlist(self, event):
        name = self.playlist_name_text.GetValue().strip()
        
        if not name or name == "Enter Playlist Name" or name in self.playlists:
            wx.MessageBox("Please enter a unique name for your playlist.", "Error", wx.OK | wx.ICON_ERROR)
            return

        if not self.current_playlist:
            wx.MessageBox("No songs selected to create a playlist. Select songs in the Home view first.", "Error", wx.OK | wx.ICON_ERROR)
            return
            
        self.playlists[name] = list(self.current_playlist)
        self.current_playlist = []
        self.playlist_preview_list.Set([])
        self.playlist_name_text.SetValue("Enter Playlist Name")
        
        self.library_list.Set(list(self.playlists.keys()))
        
        wx.MessageBox(f"Playlist '{name}' saved successfully with {len(self.playlists[name])} songs.", 
                      "Success", wx.OK | wx.ICON_INFORMATION)

    # ----------------------------------------
    # Navigation & Filtering
    # ----------------------------------------
    def on_sidebar_button_click(self, event):
        button = event.GetEventObject()
        label = button.GetLabel()
        
        if label == "Create Playlist":
            # Read selection from the Home listbox
            selected_indices = self.song_list.GetSelections()
            if selected_indices:
                # wx.LB_SINGLE style returns the index, wx.LB_EXTENDED returns a tuple of indices
                if isinstance(selected_indices, tuple):
                    selected_songs = [self.songs_to_display[i] for i in selected_indices]
                else:
                    selected_songs = [self.songs_to_display[selected_indices]]

                self.current_playlist = selected_songs
                self.playlist_preview_list.Set(selected_songs)
            else:
                self.current_playlist = []
                self.playlist_preview_list.Set(["(Select songs in Home view first)"])
                
        if label in self.views:
            view_index = self.views[label]
            self.view_switcher.SetSelection(view_index)
            print(f"Switched view to: {label} (Index {view_index})")

    def filter_songs(self, event):
        query = self.search_text.GetValue().lower()
        
        if query:
            filtered_songs = [song for song in self.all_songs if query in song.lower()]
        else:
            filtered_songs = list(self.all_songs)

        self.songs_to_display = filtered_songs
        self.song_list.Set(self.songs_to_display)
        
        print(f"Filtered results for '{query}': {len(filtered_songs)} songs found.")
        self.view_switcher.SetSelection(self.views["Home"])


    # ----------------------------------------
    # PLAYBACK & VOLUME METHODS (Unchanged)
    # ----------------------------------------
    def play_selected_song(self, event):
        selected_index = self.song_list.GetSelection()
        if selected_index == wx.NOT_FOUND:
            return

        # Ensure we use the currently displayed list
        if isinstance(selected_index, tuple):
            # This is for LB_EXTENDED style, which is currently not set, but safe to check
            selected = self.songs_to_display[selected_index[0]]
        else:
            selected = self.songs_to_display[selected_index]
            
        song_path = os.path.join(self.song_folder, selected)

        try:
            pygame.mixer.music.load(song_path)
            pygame.mixer.music.play()
            pygame.mixer.music.set_volume(self.current_volume) 
            print(f"Playing: {selected}")
        except pygame.error as e:
            wx.MessageBox(f"Could not load or play song: {e}", "Playback Error", wx.OK | wx.ICON_ERROR)

    def pause_song(self, event):
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            print("Paused")

    def resume_song(self, event):
        if pygame.mixer.music.get_busy() or pygame.mixer.music.get_pos() > -1:
             pygame.mixer.music.unpause()
             print("Resumed")

    def stop_song(self, event):
        pygame.mixer.music.stop()
        print("Stopped")
        
    def change_volume(self, event):
        volume_level_100 = self.volume_slider.GetValue()
        self.current_volume = volume_level_100 / 100.0
        pygame.mixer.music.set_volume(self.current_volume)
        print(f"Volume set to: {volume_level_100}% ({self.current_volume:.2f})")


# Run App
if __name__ == "__main__":
    app = wx.App(False)
    window = SpotifyClone(None, "AURAFLOW APP (wxPython)")
    app.MainLoop()