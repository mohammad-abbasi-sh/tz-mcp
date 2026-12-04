"""Offline tests — parse the recorded tz.de fixtures only,
no network.

Run:  pytest tests/test_domain.py -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from tz_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestParseRss(unittest.TestCase):
    def setUp(self):
        self.feed = dom.parse_rss(_read("feed.xml"))
        self.items = self.feed["items"]

    def test_feed_shape(self):
        # 40 items in the XML; the channel <link> is not an item.
        self.assertEqual(self.feed["count"], 40)
        self.assertEqual(len(self.items), 40)
        self.assertEqual(self.feed["feed_title"], "tz - tz")

    def test_first_item_fields(self):
        first = self.items[0]
        self.assertEqual(
            first["title"],
            "30 Prozent weniger Sterberisiko: So einfach lässt sich "
            "das laut Studie mit Gehen erreichen",
        )
        self.assertEqual(
            first["link"],
            "https://www.tz.de/wissen/schritte-pro-tag-"
            "wie-gehtempo-und-sterberisiko-zusammenhaengen-"
            "zr-94622700.html",
        )
        self.assertEqual(
            first["description"],
            "Schrittzahl und Gehtempo hängen mit dem Sterberisiko "
            "zusammen. Schon kleine Änderungen könnten zählen – "
            "entscheidend ist, was dauerhaft passt.",
        )
        self.assertEqual(first["published"], "2026-12-04T10:37:49+00:00")
        self.assertEqual(first["section"], "wissen")
        # The feed omits dc:creator on this item even though the
        # article page carries a "Von ..." byline.
        self.assertEqual(first["author"], "")
        self.assertEqual(
            first["image_url"],
            "https://www.tz.de/assets/images/33/171/"
            "33171891-kinderloses-paar-beim-spaziergang-2xmMFlbctDef.jpg",
        )

    def test_authors_and_images(self):
        # 13 of 40 items carry a dc:creator; all 40 carry a
        # media:thumbnail image.
        self.assertEqual(
            sum(1 for i in self.items if i["author"]), 13
        )
        self.assertEqual(
            sum(1 for i in self.items if i["image_url"]), 40
        )

    def test_descriptions_never_empty(self):
        self.assertTrue(all(i["description"] for i in self.items))

    def test_section_from_link_path(self):
        counts = {}
        for i in self.items:
            counts[i["section"]] = counts.get(i["section"], 0) + 1
        self.assertEqual(counts.get("stars"), 9)
        self.assertEqual(counts.get("welt"), 5)
        self.assertEqual(counts.get("politik"), 5)
        self.assertEqual(counts.get("muenchen"), 5)
        self.assertEqual(counts.get("verbraucher"), 4)
        self.assertEqual(counts.get("wissen"), 3)
        self.assertEqual(counts.get("wirtschaft"), 3)
        self.assertEqual(counts.get("sport"), 3)
        self.assertEqual(counts.get("auto"), 2)
        self.assertEqual(counts.get("bayern"), 1)

    def test_no_offsite_links(self):
        self.assertTrue(all(
            i["link"].startswith("https://www.tz.de/")
            for i in self.items
        ))

    def test_no_query_params_in_links(self):
        self.assertTrue(all("?" not in i["link"] for i in self.items))

    def test_dedupe_sort_newest_first(self):
        merged = dom.dedupe_sort(self.items * 2)
        self.assertEqual(len(merged), 40)
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_invalid_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<not xml")


class TestSectionFeeds(unittest.TestCase):
    def test_politik_feed(self):
        feed = dom.parse_rss(_read("feed-politik.xml"))
        self.assertEqual(feed["count"], 40)
        self.assertEqual(feed["feed_title"], "tz - Politik")
        self.assertTrue(all(i["section"] == "politik" for i in feed["items"]))


class TestValidation(unittest.TestCase):
    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(10), 10)
        self.assertEqual(dom.validate_limit(40), 40)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(41)

    def test_validate_section(self):
        self.assertEqual(dom.validate_section("Politik"), "politik")
        self.assertEqual(dom.validate_section("MÜNCHEN"), "muenchen")
        self.assertEqual(dom.validate_section("reise"), "reise")
        with self.assertRaises(ValueError):
            dom.validate_section("hamburg")
        # wetter is NOT a section: its feed returns HTTP 200
        # but carries 0 items (verified live 2026-12-04).
        with self.assertRaises(ValueError):
            dom.validate_section("wetter")


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_search_title(self):
        found = dom.search_items(self.items, "Sterberisiko")
        self.assertEqual(len(found), 1)
        self.assertTrue(all(
            "sterberisiko" in (i["title"] + i["description"]).casefold()
            for i in found
        ))

    def test_search_section(self):
        # 5 items are IN the politik section; 2 more mention
        # "Politik" in the title/description (search matches
        # title + description + section + author).
        found = dom.search_items(self.items, "politik")
        self.assertEqual(len(found), 7)

    def test_search_author(self):
        # "München" matches titles/descriptions/sections.
        found = dom.search_items(self.items, "München")
        self.assertGreaterEqual(len(found), 1)

    def test_search_empty_query(self):
        with self.assertRaises(ValueError):
            dom.search_items(self.items, "  ")


class TestFilterByAuthor(unittest.TestCase):
    def setUp(self):
        self.items = dom.parse_rss(_read("feed.xml"))["items"]

    def test_by_author(self):
        authors = [i["author"] for i in self.items if i["author"]]
        self.assertTrue(authors)
        first = authors[0]
        found = dom.filter_by_author(self.items, first)
        self.assertGreaterEqual(len(found), 1)
        self.assertTrue(all(
            first.casefold() in i["author"].casefold() for i in found
        ))

    def test_by_author_case_insensitive(self):
        authors = [i["author"] for i in self.items if i["author"]]
        found = dom.filter_by_author(self.items, authors[0].lower())
        self.assertGreaterEqual(len(found), 1)

    def test_by_author_no_match(self):
        self.assertEqual(dom.filter_by_author(self.items, "Niemand"), [])

    def test_by_author_empty(self):
        with self.assertRaises(ValueError):
            dom.filter_by_author(self.items, "  ")


class TestSectionsDirectory(unittest.TestCase):
    def test_directory(self):
        entries = dom.sections_directory()
        self.assertEqual(len(entries), 16)
        slugs = [e["slug"] for e in entries]
        self.assertEqual(
            slugs,
            ["politik", "sport", "muenchen", "bayern",
             "deutschland", "welt", "wirtschaft", "stars",
             "tv", "digital", "gesundheit", "reise", "geld",
             "meinung", "verbraucher", "auto"],
        )
        self.assertTrue(all(
            e["feed"].startswith("https://www.tz.de/")
            and e["feed"].endswith("/rssfeed.rdf")
            for e in entries
        ))


class TestParseArticle(unittest.TestCase):
    def test_wissen_long_piece(self):
        # A long piece: 31 body paragraphs / 936 words. The
        # share-widget blob (merged into the first <p> with
        # the caption and the lede), the Qualitäts-Ticket
        # promo paragraph and the trailing "Von ..." byline
        # are filtered out; the teaser comes from the meta
        # description.
        art = dom.parse_article(
            _read("article-wissen.html"),
            "https://www.tz.de/wissen/schritte-pro-tag-"
            "wie-gehtempo-und-sterberisiko-zusammenhaengen-"
            "zr-94622700.html",
        )
        self.assertEqual(
            art["title"],
            "30 Prozent weniger Sterberisiko: So einfach lässt sich "
            "das laut Studie mit Gehen erreichen",
        )
        self.assertEqual(art["word_count"], 936)
        self.assertEqual(art["body"].count("\n\n") + 1, 31)
        self.assertTrue(art["body"].startswith(
            "Welche Art von Spaziergängen ist am besten für ein "
            "langes Leben? Kurze? Lange? Schnelle? Langsame?"
        ))
        self.assertNotIn("KommentareDruckenTeilen", art["body"])
        self.assertNotIn("function(a,b)", art["body"])
        self.assertNotIn("Qualitäts-Ticket", art["body"])
        self.assertNotIn("Von Gretchen", art["body"])
        self.assertIn("British Journal of Sports Medicine", art["body"])
        self.assertIn("Kooperation", art["body"])
        self.assertEqual(
            art["description"],
            "Schrittzahl und Gehtempo hängen mit dem Sterberisiko "
            "zusammen. Schon kleine Änderungen könnten zählen – "
            "entscheidend ist, was dauerhaft passt.",
        )
        self.assertEqual(art["author"], "Gretchen Reynolds")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-04T10:37:49+00:00")
        self.assertEqual(art["section"], "wissen")

    def test_stars_with_byline(self):
        # The "Von: ..." byline at the top and the
        # share-widget blob paragraph (with the lede) are
        # filtered out; the cooperation credit is kept.
        art = dom.parse_article(
            _read("article-stars.html"),
            "https://www.tz.de/stars/star-koch-johann-lafer-"
            "lehnte-chemotherapie-zunaechst-ab-zr-94622694.html",
        )
        self.assertEqual(
            art["title"],
            "Johann Lafer machte Krebs-Diagnose öffentlich: Erst "
            "lehnte TV-Koch Chemotherapie ab",
        )
        self.assertEqual(art["word_count"], 362)
        self.assertEqual(art["body"].count("\n\n") + 1, 10)
        self.assertTrue(art["body"].startswith(
            "Star-Koch Johann Lafer (69) hat vor einiger Zeit "
            "öffentlich gemacht, dass er seit 2024 an "
            "Lymphdrüsenkrebs erkrankt ist."
        ))
        self.assertNotIn("KommentareDruckenTeilen", art["body"])
        self.assertNotIn("Von: Timo", art["body"])
        self.assertIn("promipool.de", art["body"])
        self.assertEqual(art["author"], "Timo Keck")
        self.assertEqual(art["kind"], "article")
        self.assertFalse(art["teaser_only"])
        self.assertFalse(art["paywalled"])
        self.assertEqual(art["published"], "2026-12-04T10:34:31+00:00")
        self.assertEqual(art["section"], "stars")

    def test_paywalled_synthetic(self):
        # Defensive branch: a paywall marker + empty body ->
        # paywalled, teaser from the meta description, never
        # fabricated text.
        html = (
            "<html><head><title>Test | tz.de</title>"
            '<meta name="description" content="Teaser text here.">'
            "</head><body>"
            "<script>dataLayer.push("
            '[{"de.ippen-digital.story.isPaywallContent":true}]);'
            "</script>"
            "<article>"
            '<time datetime="2026-12-04T10:00:00Z"></time>'
            "</article></body></html>"
        )
        art = dom.parse_article(html, "https://www.tz.de/welt/x.html")
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], "")
        self.assertEqual(art["description"], "Teaser text here.")
        self.assertEqual(art["word_count"], 0)

    def test_no_body_no_marker_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article("<html><body>nothing here</body></html>")


if __name__ == "__main__":
    unittest.main()
