import time
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from urllib.parse import urlparse

import test_current
from resources.lib.rssaddon.http_status_error import HttpStatusError

module = test_current.module

DLF_HOME = """
<header><nav class="b-navigation">
  <ul><li class="navigation-list-item">
    <a class="navigation-expand-button">Themen</a>
    <div><a class="navigation-sub-link" href="/politik.html">Politik</a>
      <a class="navigation-sub-link" href="/news.html">Die Nachrichten</a>
      <a class="navigation-sub-link" href="https://www.deutschlandfunkkultur.de/musik.html">Musik</a>
      <a class="navigation-sub-link" href="/politik.html">Duplicate</a>
      <a class="navigation-sub-link" href="javascript:bad">Invalid</a></div>
  </li>
  <li class="navigation-list-item"><a class="navigation-expand-button">Andere</a>
    <a class="navigation-sub-link" href="/other.html">Other</a></li></ul>
</nav></header>
"""

DLF_TOPIC = """
<main>
  <article class="b-article-teaser"><h2>Older</h2>
    <script data-json='{"value":{"__typename":"Audio","audioUrl":"https://www.deutschlandfunk.de/older.mp3","publicationDateTimeFormattedPodcast":"Tue, 01 Dec 2026 10:00:00 +0100"}}'></script>
    <button class="js-audio" data-audio-src="/older.mp3" data-audio-title="Older"></button>
  </article>
  <article class="b-article-teaser"><h2>Newer</h2>
    <script data-json='{"value":{"__typename":"Audio","audioUrl":"https://www.deutschlandfunk.de/newer.mp3","publicationDateTimeFormattedPodcast":"Sat, 05 Dec 2026 10:00:00 +0100"}}'></script>
    <button class="js-audio" data-audio-src="/newer.mp3" data-audio-title="Newer"></button>
  </article>
  <article><h2>Text without audio</h2></article>
</main>
"""

NOVA_HOME = """
<nav><ul><li class="nav-topics"><a href="/thema">Themen</a>
  <ul class="nav--sub">
    <li><a href="/wissen">Wissen</a></li><li><a href="/leben">Leben</a></li>
    <li><a href="/thema">alle Themen</a></li>
  </ul>
</li></ul></nav>
"""

NOVA_TOPIC = """
<main>
  <ul>
    <li class="teaser"><div class="teaser__title"><h3><a href="/beitrag/old">Older</a></h3></div>
      <button class="jp-option-play" data-mp3="/2026/12/04/old.mp3" data-title="Older"></button>
    </li>
    <li class="teaser"><div class="teaser__title"><h3><a href="/beitrag/new">Newer</a></h3></div>
      <button class="jp-option-play" data-mp3="/2026/07/01/new.mp3" data-title="Newer"></button>
    </li>
  </ul>
</main>
"""

KULTUR_PAGE = """
<main>
  <section class="b-section-carousel-teaser-medium-and-large">
    <div class="section-carousel-teaser-medium-and-large-heading">
      <a class="section-heading-label">Bücher</a>
    </div>
    <article class="b-article-teaser"><h3>A book</h3>
      <button class="js-audio" data-audio-src="/book.mp3"
              data-audio-title="Book audio"></button>
    </article>
  </section>
  <section class="b-section-carousel-teaser-medium-and-large">
    <div class="section-carousel-teaser-medium-and-large-heading">
      <a class="section-heading-label">Krimi</a>
    </div>
    <button class="js-audio" data-audio-src="/crime.mp3"
            data-audio-title="Crime audio"></button>
  </section>
</main>
"""

class CollectionTests(unittest.TestCase):
    def setUp(self):
        test_current.CurrentTests.setUp(self)

    def entries(self):
        return [call.args[0] for call in self.addon.add_list_item.call_args_list]

    def test_dlf_flyout_topics_and_playable_entries(self):
        with patch.object(module, "http_request",
                          side_effect=[(DLF_HOME, None), (DLF_HOME, None),
                                       (DLF_TOPIC, None)]) as request:
            path = "/dlf/themen"
            self.addon.route(path, {})
            folders = self.entries()
            self.assertEqual([entry["name"] for entry in folders],
                             ["Die Nachrichten", "Musik", "Politik"])
            self.assertTrue(all("node" in entry for entry in folders))
            module.xbmcplugin.addSortMethod.assert_called_once_with(
                1, module.xbmcplugin.SORT_METHOD_LABEL)
            self.addon.add_list_item.reset_mock()
            module.xbmcplugin.reset_mock()
            self.addon.route(path + "/" + folders[2]["path"], {})
            self.assertEqual(request.call_args.args[1],
                             "https://www.deutschlandfunk.de/politik.html")
        entries = self.entries()
        self.assertEqual([entry["name"] for entry in entries], ["Newer", "Older"])
        self.assertEqual([entry["date"] for entry in entries],
                         [datetime(2026, 12, 5, 10), datetime(2026, 12, 1, 10)])
        self.assertTrue(all("stream_url" in entry and "node" not in entry
                            for entry in entries))
        module.xbmcplugin.addSortMethod.assert_called_once_with(
            1, module.xbmcplugin.SORT_METHOD_DATE)

    def test_navigation_topic_folders_do_not_assign_artwork(self):
        del self.addon.add_list_item
        self.addon.addon.getAddonInfo.return_value = "plugin.audio.deutschlandfunk"
        for path, html, names in (
                ("/dlf/themen", DLF_HOME, ["Die Nachrichten", "Musik", "Politik"]),
                ("/nova/themen", NOVA_HOME, ["alle Themen", "Leben", "Wissen"])):
            with self.subTest(path=path), \
                    patch.object(module, "http_request", return_value=(html, None)), \
                    patch.object(module.xbmcgui, "ListItem", side_effect=lambda **kwargs: Mock()) as item:
                module.xbmcplugin.reset_mock()
                self.addon.route(path, {})
                self.assertEqual([call.kwargs["label"] for call in item.call_args_list], names)
                calls = module.xbmcplugin.addDirectoryItem.call_args_list
                self.assertEqual(len(calls), 3)
                for call in calls:
                    self.assertTrue(call.kwargs["isFolder"])
                    call.kwargs["listitem"].setArt.assert_not_called()
        other = self.addon._create_list_item({"name": "Other"})
        other.setArt.assert_called_once()

    def test_nova_topics_use_article_publication_dates(self):
        def response(_addon, url):
            pages = {
                self.addon.URL_HOME_NOVA: NOVA_HOME,
                "https://www.deutschlandfunknova.de/leben": NOVA_TOPIC,
                "https://www.deutschlandfunknova.de/beitrag/old":
                    '<script type="application/ld+json">{"@type":"Article","datePublished":"2026-11-20"}</script>',
                "https://www.deutschlandfunknova.de/beitrag/new":
                    '<script type="application/ld+json">{"@type":"Article","datePublished":"2026-12-05"}</script>',
            }
            return pages[url], None

        with patch.object(module, "http_request", side_effect=response):
            path = "/nova/themen"
            self.addon.route(path, {})
            folders = self.entries()
            self.assertEqual([entry["name"] for entry in folders],
                             ["alle Themen", "Leben", "Wissen"])
            self.assertTrue(all(entry["_no_icon"] and "node" in entry for entry in folders))
            module.xbmcplugin.addSortMethod.assert_called_once_with(
                1, module.xbmcplugin.SORT_METHOD_LABEL)
            self.addon.add_list_item.reset_mock()
            module.xbmcplugin.reset_mock()
            self.addon.route(path + "/" + folders[1]["path"], {})
        entries = self.entries()
        self.assertEqual([entry["name"] for entry in entries], ["Newer", "Older"])
        self.assertEqual([entry["date"] for entry in entries],
                         [datetime(2026, 12, 5), datetime(2026, 11, 20)])
        self.assertTrue(all("stream_url" in entry and "node" not in entry for entry in entries))
        module.xbmcplugin.addSortMethod.assert_called_once_with(
            1, module.xbmcplugin.SORT_METHOD_DATE)

    def test_nova_topic_fails_on_article_request_error(self):
        with patch.object(module, "http_request", side_effect=[
                (NOVA_HOME, None), (NOVA_HOME, None), (NOVA_TOPIC, None),
                HttpStatusError("offline")]):
            self.addon.route("/nova/themen", {})
            folder = self.entries()[1]
            self.addon.add_list_item.reset_mock()
            self.addon.route("/nova/themen/" + folder["path"], {})
        self.assertEqual(self.entries(), [])
        module.xbmcplugin.endOfDirectory.assert_called_with(1, succeeded=False)
        module.xbmcgui.Dialog().notification.assert_called()

    def test_nova_topic_missing_publication_date_is_logged_and_sorted_last(self):
        article = '<script type="application/ld+json">{"@type":"Article","datePublished":"2026-11-20"}</script>'
        with patch.object(module, "http_request", side_effect=[
                (NOVA_HOME, None), (NOVA_HOME, None), (NOVA_TOPIC, None),
                (article, None), ("<html></html>", None)]):
            self.addon.route("/nova/themen", {})
            folder = self.entries()[1]
            self.addon.add_list_item.reset_mock()
            self.addon.route("/nova/themen/" + folder["path"], {})
        entries = self.entries()
        self.assertEqual([entry["name"] for entry in entries], ["Older", "Newer"])
        self.assertNotIn("date", entries[1])
        module.xbmc.log.assert_any_call(
            "No publication date on Nova article: https://www.deutschlandfunknova.de/beitrag/new",
            module.xbmc.LOGWARNING)

    def test_live_nova_navigation_topic(self):
        path = "/nova/themen"
        self.addon.route(path, {})
        folders = self.entries()
        self.assertTrue(folders)
        self.assertEqual([entry["name"] for entry in folders],
                         sorted((entry["name"] for entry in folders), key=str.casefold))
        folder = next((entry for entry in folders if entry["name"] == "Körper und Geist"), None)
        self.assertIsNotNone(folder)
        self.addon.add_list_item.reset_mock()
        module.xbmcplugin.reset_mock()
        self.addon.route(path + "/" + folder["path"], {})
        entries = self.entries()
        self.assertTrue(entries)
        dates = [entry.get("date", datetime.min) for entry in entries]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertNotEqual(dates[0], datetime.min)
        self.assertTrue(all(urlparse(entry["stream_url"]).scheme in ("http", "https")
                            for entry in entries))
        module.xbmcplugin.endOfDirectory.assert_called_once_with(1, updateListing=False)

    def test_dlf_topics_handle_missing_navigation_and_stale_folder(self):
        for html, path in (("<html></html>", "/dlf/themen"),
                           (DLF_HOME, "/dlf/themen/missing")):
            with self.subTest(path=path), patch.object(
                    module, "http_request", return_value=(html, None)):
                self.addon.route(path, {})
                module.xbmcplugin.endOfDirectory.assert_called_with(1, succeeded=False)
                module.xbmcgui.Dialog().notification.assert_called()

    def test_live_dlf_navigation_topics(self):
        path = "/dlf/themen"
        self.addon.route(path, {})
        folders = self.entries()
        self.assertTrue(folders)
        self.assertEqual([entry["name"] for entry in folders],
                         sorted((entry["name"] for entry in folders), key=str.casefold))
        for name in ("Die Nachrichten", "Politik", "Musik"):
            with self.subTest(name=name):
                folder = next((entry for entry in folders if entry["name"] == name), None)
                self.assertIsNotNone(folder, "Topic missing from live navigation")
                self.addon.add_list_item.reset_mock()
                module.xbmcplugin.reset_mock()
                self.addon.route(path + "/" + folder["path"], {})
                entries = self.entries()
                self.assertTrue(entries)
                self.assertTrue(all(urlparse(entry["stream_url"]).scheme in
                                    ("http", "https") for entry in entries))
                dates = [entry.get("date", datetime.min) for entry in entries]
                self.assertEqual(dates, sorted(dates, reverse=True))
                self.assertNotEqual(dates[0], datetime.min)
                module.xbmcplugin.endOfDirectory.assert_called_once_with(
                    1, updateListing=False)

    def test_kultur_sections_only_include_the_selected_section(self):
        with patch.object(module, "http_request", return_value=(KULTUR_PAGE, None)):
            self.addon.route("/dkultur/themen", {})
            folders = self.entries()
            self.assertEqual([entry["name"] for entry in folders], ["Bücher", "Krimi"])
            self.addon.add_list_item.reset_mock()
            self.addon.route("/dkultur/themen/" + folders[1]["path"], {})
        self.assertEqual([entry["stream_url"] for entry in self.entries()],
                         ["https://www.deutschlandfunkkultur.de/crime.mp3"])
        self.assertNotIn("node", self.entries()[0])

    def test_collection_folders_are_sorted_by_title(self):
        html = """
              <main>
                <section class="b-section-carousel-teaser-medium-and-large">
                  <div class="section-carousel-teaser-medium-and-large-heading">
                    <a class="section-heading-label">Zebra</a></div>
                </section>
                <section class="b-section-carousel-teaser-medium-and-large">
                  <div class="section-carousel-teaser-medium-and-large-heading">
                    <a class="section-heading-label">alpha</a></div>
                </section>
              </main>"""
        with patch.object(module, "http_request", return_value=(html, None)):
            self.addon.route("/dkultur/themen", {})
        self.assertEqual([entry["name"] for entry in self.entries()], ["alpha", "Zebra"])
        module.xbmcplugin.addSortMethod.assert_called_once_with(
            1, module.xbmcplugin.SORT_METHOD_LABEL)

    def test_entries_keep_homepage_order(self):
        path = "/dkultur/themen"
        html = """
              <main><section class="b-section-carousel-teaser-medium-and-large">
                <div class="section-carousel-teaser-medium-and-large-heading">
                  <a class="section-heading-label">Topic</a></div>
                <button class="js-audio" data-audio-src="/2026/01/01/old.mp3"
                        data-audio-title="Older"></button>
                <button class="js-audio" data-audio-src="/2026/12/01/new.mp3"
                        data-audio-title="Newer"></button>
              </section></main>"""
        with patch.object(module, "http_request", return_value=(html, None)):
            self.addon.route(path, {})
            folder = self.entries()[0]
            self.addon.add_list_item.reset_mock()
            module.xbmcplugin.reset_mock()
            self.addon.route(path + "/" + folder["path"], {})
        self.assertEqual([entry["name"] for entry in self.entries()], ["Older", "Newer"])
        module.xbmcplugin.addSortMethod.assert_called_once_with(
            1, module.xbmcplugin.SORT_METHOD_NONE)

    def test_page_parsing_scales_with_item_count(self):
        def measure(item_count):
            html = "<main>" + "".join(
                '<article class="b-article-teaser"><h2>Item %d</h2>'
                '<button class="js-audio" data-audio-src="/2026/12/01/%d.mp3" '
                'data-audio-title="Item %d"></button></article>' %
                (index, index, index)
                for index in range(item_count)) + "</main>"
            samples = []
            for _ in range(3):
                self.addon.add_list_item.reset_mock()
                start = time.perf_counter()
                with patch.object(module, "http_request",
                                  return_value=(html, None)):
                    self.addon._parse_current(
                        "/dlf/aktuelles", "https://example.org/")
                samples.append(time.perf_counter() - start)
            return sum(samples) / len(samples)

        small = measure(100)
        large = measure(400)
        print("\nsynthetic page parsing: 100 items %.3fs, 400 items %.3fs" %
              (small, large))
        self.assertLess(large, 2.0)
        self.assertLess(large, small * 8,
                        "Large-page parsing cost should remain approximately linear")

    def test_nova_reuses_article_request_for_duplicate_links(self):
        html = """
            <main>
              <li class="teaser"><div class="teaser__title"><h3>
                <a href="/beitrag/shared">Shared</a></h3></div>
                <button class="jp-option-play" data-mp3="/one.mp3"
                        data-title="One"></button>
              </li>
              <li class="teaser"><div class="teaser__title"><h3>
                <a href="/beitrag/shared">Shared</a></h3></div>
                <button class="jp-option-play" data-mp3="/two.mp3"
                        data-title="Two"></button>
              </li>
            </main>"""
        article = '<script type="application/ld+json">{"@type":"Article","datePublished":"2026-12-05"}</script>'

        with patch.object(module, "http_request",
                          side_effect=[(html, None),
                                       (article, None)]) as request:
            self.addon._parse_current(
                "/nova/themen/shared", "https://www.deutschlandfunknova.de/",
                nova=True, nova_topic=True)

        article_calls = [
            call for call in request.call_args_list
            if call.args[1].endswith("/beitrag/shared")]
        self.assertEqual(len(article_calls), 1)

    def test_missing_section_and_request_failure_finish_with_error(self):
        with patch.object(module, "http_request", return_value=(KULTUR_PAGE, None)):
            self.addon.route("/dkultur/themen/missing", {})
        module.xbmcplugin.endOfDirectory.assert_called_with(1, succeeded=False)
        with patch.object(module, "http_request", side_effect=HttpStatusError("offline")):
            self.addon.route("/dkultur/themen", {})
        module.xbmcplugin.endOfDirectory.assert_called_with(1, succeeded=False)
        module.xbmcgui.Dialog().notification.assert_called()

    def test_live_homepage_topics(self):
        path = "/dkultur/themen"
        self.addon.route(path, {})
        folders = self.entries()
        self.assertTrue(folders)
        self.assertTrue(all(entry["name"] and "node" in entry for entry in folders))
        folder = next((entry for entry in folders if entry["name"] == "Krimi"), folders[0])
        self.addon.add_list_item.reset_mock()
        self.addon.route(path + "/" + folder["path"], {})
        entries = self.entries()
        self.assertTrue(entries)
        self.assertTrue(all(urlparse(entry["stream_url"]).scheme in
                            ("http", "https") for entry in entries))


if __name__ == "__main__":
    unittest.main()
