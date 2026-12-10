"""Workshop search: request parameters, parsing Steam's answer, error messages."""
import io
import json
import unittest
import urllib.error
import urllib.parse
from unittest import mock

from plasma_wallpicker import workshop

ANSWER = {"response": {"total": 2, "next_cursor": "AoJ4abc", "publishedfiledetails": [
    {"result": 1, "publishedfileid": "123", "title": "Misty Mountains",
     "preview_url": "https://example.invalid/p.gif", "file_size": "52428800",
     "subscriptions": 15300, "tags": [{"tag": "Video"}, {"tag": "Nature"}, {"tag": "Everyone"}],
     "vote_data": {"score": 0.93}},
    {"result": 1, "publishedfileid": "456", "title": "Banned", "banned": True, "tags": []},
    {"result": 9, "publishedfileid": "789"},
]}}


class QueryTest(unittest.TestCase):
    def test_text_search_and_filters(self):
        p = dict(workshop.query_params("KEY", text=" rain ", sort="popular", type_="Video"))
        self.assertEqual(p["appid"], "431960")
        self.assertEqual(p["query_type"], "12")          # text search wins over the sort
        self.assertEqual(p["search_text"], "rain")
        self.assertEqual(p["requiredtags[0]"], "Video")
        self.assertIn("Mature", p.values())
        self.assertIn("Application", p.values())
        self.assertNotIn("days", p)

    def test_trending_without_text(self):
        p = dict(workshop.query_params("KEY", sort="trend"))
        self.assertEqual((p["query_type"], p["days"]), ("3", "7"))
        self.assertNotIn("requiredtags[0]", p)


class ParseTest(unittest.TestCase):
    def test_skips_banned_and_failed_items(self):
        page = workshop.parse_page(ANSWER)
        self.assertEqual([i.id for i in page.items], ["123"])
        item = page.items[0]
        self.assertEqual((item.type, item.subscriptions, item.file_size), ("Video", 15300, 52428800))
        self.assertEqual(page.next_cursor, "AoJ4abc")

    def test_last_page_has_no_cursor(self):
        page = workshop.parse_page({"response": {"total": 0, "next_cursor": "x",
                                                 "publishedfiledetails": []}})
        self.assertIsNone(page.next_cursor)
        self.assertEqual(workshop.parse_page({}).items, [])


class SearchTest(unittest.TestCase):
    def test_search_calls_the_api(self):
        body = io.BytesIO(json.dumps(ANSWER).encode())
        with mock.patch("urllib.request.urlopen", return_value=body) as op:
            page = workshop.search("KEY", text="rain")
        url = op.call_args[0][0].full_url
        self.assertTrue(url.startswith(workshop.API_URL))
        self.assertEqual(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["key"], ["KEY"])
        self.assertEqual(len(page.items), 1)

    def test_errors_are_readable(self):
        with self.assertRaisesRegex(workshop.WorkshopError, "No Steam Web API key"):
            workshop.search("  ")
        err = urllib.error.HTTPError(workshop.API_URL, 403, "Forbidden", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaisesRegex(workshop.WorkshopError, "rejected the API key"):
                workshop.search("BAD")
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("down")):
            with self.assertRaisesRegex(workshop.WorkshopError, "cannot be reached"):
                workshop.search("KEY")

    def test_links(self):
        self.assertEqual(workshop.item_page("5", steam=True), "steam://url/CommunityFilePage/5")
        self.assertIn("filedetails/?id=5", workshop.item_page("5", steam=False))
        self.assertTrue(workshop.browse_page("rain city", steam=True).startswith("steam://openurl/https://"))
        self.assertIn("searchtext=rain+city", workshop.browse_page("rain city", steam=False))
        self.assertEqual(workshop.human_count(15300), "15k")


if __name__ == "__main__":
    unittest.main()
