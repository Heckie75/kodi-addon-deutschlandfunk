import os
import sys
import time
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from urllib.parse import urlparse


ADDON_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                         "plugin.audio.deutschlandfunk")
sys.path.insert(0, ADDON_DIR)
for name in ("xbmc", "xbmcaddon", "xbmcgui", "xbmcplugin", "xbmcvfs"):
    sys.modules[name] = Mock()

from resources.lib.deutschlandfunk import deutschlandfunkaddon as module
from resources.lib.rssaddon import abstract_rss_addon
from resources.lib.rssaddon.http_status_error import HttpStatusError


class CurrentTests(unittest.TestCase):
    def setUp(self):
        self.addon = module.DeutschlandfunkAddon.__new__(module.DeutschlandfunkAddon)
        self.addon.addon = Mock()
        self.addon.addon.getLocalizedString.side_effect = lambda value: str(value)
        self.addon.addon_handle = 1
        self.addon.addon_dir = "/addon"
        self.addon.add_list_item = Mock()
        sys.modules["xbmcvfs"].translatePath.return_value = "/addon"
        module.xbmc.reset_mock()
        module.xbmcgui.reset_mock()
        module.xbmcplugin.reset_mock()

    def parse(self, html, nova=False):
        with patch.object(module, "http_request", return_value=(html, None)):
            self.addon._parse_current("/station/aktuelles", "https://example.org/", nova)
        return [call.args[0] for call in self.addon.add_list_item.call_args_list]

    def test_disclaimer_acceptance_is_saved(self):
        self.addon.addon.getSetting.return_value = "0"
        module.xbmcgui.Dialog().yesno.return_value = True

        self.assertTrue(self.addon.check_disclaimer())
        self.addon.addon.setSetting.assert_called_once_with("agreement", "1")

        self.addon.addon.getSetting.return_value = "1"
        module.xbmcgui.Dialog().yesno.reset_mock()
        self.assertTrue(self.addon.check_disclaimer())
        module.xbmcgui.Dialog().yesno.assert_not_called()

    def test_declining_disclaimer_stops_plugin_request(self):
        self.addon.addon.getSetting.return_value = "0"
        module.xbmcgui.Dialog().yesno.return_value = False
        self.addon.route = Mock()

        self.addon.handle(["plugin://plugin.audio.deutschlandfunk/", "1", ""])

        module.xbmcplugin.endOfDirectory.assert_called_once_with(
            handle=self.addon.addon_handle, succeeded=False)
        self.addon.route.assert_not_called()

    def test_handle_routes_root_and_station_after_accepting_disclaimer(self):
        self.addon.addon.getSetting.return_value = "1"
        for path, expected in (("/", ["dlf", "dkultur", "nova"]),
                               ("/dlf", ["stream", "aktuelles", "themen", "podcasts"])):
            with self.subTest(path=path):
                self.addon.add_list_item.reset_mock()
                self.addon.handle(["plugin://plugin.audio.deutschlandfunk" + path, "1", ""])
                self.assertEqual(
                    [call.args[0]["path"] for call in self.addon.add_list_item.call_args_list],
                    expected)

    def test_base_disclaimer_fallback_remains_compatible(self):
        with patch.object(self.addon, "check_disclaimer", side_effect=[True, False]):
            self.addon.handle(["plugin://plugin.audio.deutschlandfunk/dlf", "1", ""])
        self.assertEqual(
            [call.args[0]["path"] for call in self.addon.add_list_item.call_args_list],
            ["dlf", "dkultur", "nova"])

    def test_handle_dispatches_encoded_rss_parameters(self):
        self.addon.addon.getSetting.return_value = "1"
        with patch.object(self.addon, "render_rss") as render:
            self.addon.handle([
                "plugin://plugin.audio.deutschlandfunk/dlf/podcasts", "1",
                "?rss=aHR0cHM6Ly9leGFtcGxlLm9yZy9mZWVk&limit=2&offset=1"])
        render.assert_called_once_with(
            "/dlf/podcasts", "https://example.org/feed", limit=2, offset=1)

    def test_rss_publication_date_is_parsed(self):
        xml = """<rss><channel><title>Feed</title><item>
            <title>Episode</title>
            <pubDate>Sat, 05 Dec 2026 20:00:00 +0100</pubDate>
            <enclosure url="https://example.org/audio.mp3" type="audio/mpeg"/>
            </item></channel></rss>"""
        with patch.object(abstract_rss_addon, "http_request", return_value=(xml, None)):
            _, _, _, items = self.addon._load_rss("https://example.org/feed")
        self.assertEqual(items[0]["date"], datetime(2026, 12, 5, 20, 0))

    def test_dlf_play_buttons_are_playable_and_deduplicated(self):
        entries = self.parse("""
            <main>
              <button class="js-audio" data-islive="1" data-audio-src="/live"
                      data-audio-title="Live"></button>
              <article class="b-article-teaser">
                <h2>Homepage title</h2><img src="/image.jpg">
                <noscript><a class="js-audio" data-audio-src="/one.mp3"></a></noscript>
                <button class="js-audio" data-audio-src="/one.mp3"
                        data-audio-title="Audio title" data-audio-duration="42"></button>
              </article>
              <button class="js-audio" data-audio-src="/one.mp3"
                      data-audio-title="Duplicate"></button>
              <button class="js-audio" data-audio-src="javascript:bad"
                      data-audio-title="Invalid"></button>
              <article><h2>Text without audio</h2></article>
            </main>""")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["name"], "Homepage title")
        self.assertEqual(entries[0]["stream_url"], "https://example.org/one.mp3")
        self.assertEqual(entries[0]["icon"], "https://example.org/image.jpg")
        self.assertEqual(entries[0]["duration"], 42)
        self.assertEqual(entries[0]["type"], "music")
        self.assertNotIn("node", entries[0])

    def test_news_button_does_not_inherit_unrelated_teaser_heading(self):
        entries = self.parse("""
            <main><div class="b-teaser-news-comment">
              <article class="b-article-teaser"><h2>Different story</h2></article>
              <section class="b-news-list"><h2>Die Nachrichten</h2>
                <button class="js-audio" data-audio-src="/news.mp3"
                        data-audio-title="Die Nachrichten um 16 Uhr"></button>
              </section>
            </div></main>""")
        self.assertEqual(entries[0]["name"], "Die Nachrichten um 16 Uhr")

    def test_nova_uses_teaser_heading_not_audio_title(self):
        entries = self.parse("""
            <main><div class="teaser">
              <figure><button class="button jp-option-play" data-mp3="/audio.mp3"
                 data-title="Different audio title" data-cover="/cover.jpg"></button>
                 <img src="/teaser.jpg"></figure>
              <h3>Gutes tun tut gut</h3>
            </div><div class="teaser"><h3>No audio</h3></div></main>""", nova=True)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["name"], "Gutes tun tut gut")
        self.assertEqual(entries[0]["icon"], "https://example.org/teaser.jpg")
        self.assertEqual(entries[0]["stream_url"], "https://example.org/audio.mp3")

    def test_current_items_are_sorted_newest_first_by_homepage_date(self):
        entries = self.parse("""
            <main>
              <article class="b-article-teaser">
                <h2>Older</h2>
                <script class="js-client-queries" data-json='{"value":{"__typename":"Audio","title":"Older","audioUrl":"https://example.org/older.mp3","broadcastDateTime":"2026-12-03T10:10:00.000+01:00"}}'></script>
                <button class="js-audio" data-audio-src="/older.mp3"
                        data-audio-title="Older"></button>
              </article>
              <article class="b-article-teaser">
                <h2>Newest</h2>
                <script class="js-client-queries" data-json='{"value":{"__typename":"Audio","title":"Newest","audioUrl":"https://example.org/new.mp3","broadcastDateTime":"2026-12-05T20:00:00.000+01:00"}}'></script>
                <button class="js-audio" data-audio-src="/new.mp3"
                        data-audio-title="Newest"></button>
              </article>
            </main>""")
        self.assertEqual([entry["name"] for entry in entries], ["Newest", "Older"])
        self.assertEqual(entries[0]["date"], datetime(2026, 12, 5, 20, 0))
        module.xbmcplugin.addSortMethod.assert_any_call(
            1, module.xbmcplugin.SORT_METHOD_DATE)

    def test_current_items_fall_back_to_date_in_audio_url(self):
        entries = self.parse("""
            <main>
              <button class="js-audio" data-audio-src="/2026/12/01/older.mp3"
                      data-audio-title="Older"></button>
              <button class="js-audio"
                      data-audio-src="/2026/12/05/show_20261205_2000_hash.mp3"
                      data-audio-title="Newest"></button>
            </main>""")
        self.assertEqual([entry["name"] for entry in entries], ["Newest", "Older"])
        self.assertEqual(entries[0]["date"], datetime(2026, 12, 5, 20, 0))

    def test_audio_is_added_as_direct_playable_item(self):
        del self.addon.add_list_item
        with patch.object(module, "http_request", return_value=(
                '<main><button class="js-audio" data-audio-src="/audio.mp3" '
                'data-audio-title="Audio"></button></main>', None)):
            self.addon._parse_current("/dlf/aktuelles", "https://example.org/")
        call = module.xbmcplugin.addDirectoryItem.call_args.kwargs
        self.assertEqual(call["url"], "https://example.org/audio.mp3")
        self.assertFalse(call["isFolder"])
        call["listitem"].setProperty.assert_any_call("IsPlayable", "true")

    def test_missing_main_and_http_failure_are_reported(self):
        self.parse("<html></html>")
        module.xbmcplugin.endOfDirectory.assert_called_with(1, succeeded=False)
        module.xbmcgui.Dialog().notification.assert_called()
        module.xbmcplugin.reset_mock()
        with patch.object(module, "http_request", side_effect=HttpStatusError("error")):
            self.addon._parse_current("/dlf/aktuelles", "https://example.org/")
        module.xbmcplugin.endOfDirectory.assert_called_with(1, succeeded=False)

    def test_station_menus_and_routes(self):
        for station, url in (("dlf", self.addon.URL_HOME_DLF),
                             ("dkultur", self.addon.URL_HOME_DFK),
                             ("nova", self.addon.URL_HOME_NOVA)):
            with self.subTest(station=station):
                self.addon.add_list_item.reset_mock()
                self.addon._make_station_menu(station)
                entries = [call.args[0] for call in self.addon.add_list_item.call_args_list]
                extra = {"dlf": ["themen"], "dkultur": ["themen"],
                         "nova": ["themen"]}[station]
                self.assertEqual([entry["path"] for entry in entries],
                                 ["stream", "aktuelles"] + extra + ["podcasts"])
                icon_station = {"dlf": "dlf", "dkultur": "drk", "nova": "nova"}[station]
                for entry, suffix in zip(entries[1:3], ("current", "topics")):
                    icon = "icon_%s_%s.png" % (icon_station, suffix)
                    self.assertEqual(entry["icon"],
                                     os.path.join("/addon", "resources", "assets", icon))
                    self.assertTrue(os.path.isfile(
                        os.path.join(ADDON_DIR, "resources", "assets", icon)))
                with patch.object(self.addon, "_parse_current") as parse:
                    self.addon.route("/" + station + "/aktuelles", {})
                    parse.assert_called_once_with("/" + station + "/aktuelles", url,
                                                  nova=station == "nova")

    def test_live_station_homepages(self):
        self.addon.add_list_item = Mock(
            wraps=module.DeutschlandfunkAddon.add_list_item.__get__(self.addon))
        for station in ("dlf", "dkultur", "nova"):
            with self.subTest(station=station):
                self.addon.add_list_item.reset_mock()
                module.xbmcgui.reset_mock()
                module.xbmcplugin.reset_mock()
                start = time.monotonic()
                self.addon.route("/" + station + "/aktuelles", {})
                elapsed = time.monotonic() - start

                entries = [call.args[0]
                           for call in self.addon.add_list_item.call_args_list]
                print("\n%s live current menu: %.2fs, %d items" %
                      (station, elapsed, len(entries)))
                self.assertTrue(entries, "No playable entries found on live homepage")
                urls = []
                for entry in entries:
                    self.assertTrue(entry["name"].strip())
                    self.assertEqual(entry["type"], "music")
                    self.assertNotIn("node", entry)
                    url = urlparse(entry["stream_url"])
                    self.assertIn(url.scheme, ("http", "https"))
                    self.assertTrue(url.netloc)
                    urls.append(entry["stream_url"])
                self.assertEqual(len(urls), len(set(urls)))
                self.assertEqual(
                    [entry.get("date", datetime.min) for entry in entries],
                    sorted((entry.get("date", datetime.min) for entry in entries),
                           reverse=True))
                self.assertEqual(
                    [call.kwargs["url"] for call in
                     module.xbmcplugin.addDirectoryItem.call_args_list], urls)
                self.assertTrue(all(
                    not call.kwargs["isFolder"] for call in
                    module.xbmcplugin.addDirectoryItem.call_args_list))
                module.xbmcgui.Dialog().notification.assert_not_called()
                module.xbmcplugin.endOfDirectory.assert_called_once_with(
                    self.addon.addon_handle, updateListing=False)


if __name__ == "__main__":
    unittest.main()
