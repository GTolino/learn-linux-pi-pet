"""Where the song info on the screen comes from: MP3 tags -> MPD -> python-mpd2 -> screen.

Runs MpdPlayer (the real code) with the real python-mpd2 library against FakeMPD.
"""
import threading
import unittest

try:
    import mpd  # noqa: F401
except ImportError:
    mpd = None

from tests.fakes import FakeMPD


@unittest.skipIf(mpd is None, "pip install python-mpd2")
class MusicInfo(unittest.TestCase):
    def setUp(self):
        from pipet.ui.player import MpdPlayer
        self.server = FakeMPD()
        self.player = MpdPlayer("127.0.0.1", self.server.port)

    def tearDown(self):
        self.server.stop()

    def test_now_playing_comes_from_tags(self):
        self.player.play_everything()
        s = self.player.status()
        self.assertEqual(s.state, "play")
        self.assertEqual((s.track.title, s.track.artist, s.track.album),
                         ("One More Time", "Daft Punk", "Discovery"))
        self.assertAlmostEqual(s.track.duration, 320.4)
        self.assertAlmostEqual(s.track.elapsed, 12.3)
        self.assertEqual((s.position, s.queue_length, s.volume), (1, 5, 50))
        self.assertTrue(s.shuffle)

    def test_untagged_mp3_shows_file_name(self):
        self.player.play_everything()
        for _ in range(4):
            self.player.next()
        s = self.player.status()
        self.assertEqual(s.track.title, "track07.mp3")
        self.assertEqual(s.track.artist, "")

    def test_two_artist_tags_are_joined(self):
        self.player.play_everything()
        for _ in range(3):
            self.player.next()
        self.assertEqual(self.player.status().track.artist, "Queen, David Bowie")

    def test_library_browsing_with_quotes_in_names(self):
        self.assertIn('Guns "N" Roses', self.player.artists())
        self.assertEqual(self.player.albums('Guns "N" Roses'), ['Appetite "Live"'])
        self.player.play_album('Guns "N" Roses', 'Appetite "Live"')
        s = self.player.status()
        self.assertEqual((s.track.title, s.queue_length), ("Welcome to the Jungle", 1))
        # proves we never sent the old 'list album artist X' syntax
        self.assertFalse(any(c[0] == "list" and len(c) > 3 for c in self.server.commands))

    def test_songs_without_tags_are_in_the_library(self):
        """An untagged M4A or MP3 shows up as Unknown artist › Unknown album, last in the list."""
        from types import SimpleNamespace
        from pipet.ui.menu_tree import MenuTree
        tree = MenuTree(SimpleNamespace(player=self.player))
        artists = [item.text() for item in tree.library()]
        self.assertEqual(artists[-1], "Unknown artist")
        self.assertIn("Daft Punk", artists)
        albums = tree.albums("")
        self.assertEqual([item.text() for item in albums], ["All songs", "Unknown album"])
        albums[1].action()
        s = self.player.status()
        self.assertEqual((s.track.title, s.queue_length), ("track07.mp3", 1))

    def test_next_while_stopped_starts_the_music(self):
        """MPD refuses `next` when nothing plays; a double tap should start the music instead."""
        self.player.next()                               # empty queue: nothing to do, no error
        self.player.previous()
        self.player.play_everything()
        self.server.cmd_clear(); self.server.cmd_add("/")   # stopped, with songs queued
        self.player.next()
        self.assertEqual(self.player.status().state, "play")

    def test_controls(self):
        self.player.play_artist("Daft Punk")
        self.player.toggle()
        self.assertEqual(self.player.status().state, "pause")
        self.player.toggle()
        self.assertEqual(self.player.status().state, "play")
        self.player.next()
        self.assertEqual(self.player.status().track.title, "Aerodynamic")
        self.player.previous()
        self.assertEqual(self.player.status().track.title, "One More Time")
        self.player.set_volume(80)
        self.player.set_shuffle(True)
        self.player.set_repeat(True)
        s = self.player.status()
        self.assertEqual((s.volume, s.shuffle, s.repeat), (80, True, True))

    def test_playlists(self):
        self.assertEqual(self.player.playlists(), ["chill"])
        self.player.play_playlist("chill")
        self.assertEqual(self.player.status().queue_length, 2)

    def test_an_mpd_error_is_not_sent_twice(self):
        """Only a dropped connection is retried: `next` must never skip two songs."""
        with self.assertRaises(mpd.CommandError):
            self.player.play_playlist("no such playlist")
        self.assertEqual(sum(1 for c in self.server.commands if c[0] == "load"), 1)
        self.player.play_everything()                    # and the connection still works
        self.assertEqual(self.player.status().state, "play")

    def test_reconnects_after_mpd_restarts(self):
        self.player.status()
        self.player.client._sock.close()                 # the connection drops
        self.assertEqual(self.player.status().state, "stop")

    def test_screen_is_told_about_changes(self):
        """The screen redraws when MPD says something changed: no polling."""
        changed = threading.Event()
        self.player.watch(changed.set)
        threading.Timer(0.3, self.player.play_everything).start()
        self.assertTrue(changed.wait(3), "idle never reported the change")


if __name__ == "__main__":
    unittest.main()
