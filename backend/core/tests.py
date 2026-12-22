import json
from datetime import date, datetime, time
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from . import youtube
from .models import ServiceSchedule, StreamSettings

FEED = [
    {"video_id": "SHGwOXofFpA", "published": "2026-12-14T04:31:00+00:00",
     "title": "LIVE: SUNDAY WORSHIP SERVICE ఆదివారం ఆరాధన| 13.12.2026| 6PM| By Ps. Joshua Deeven| JGM|PGC"},
    {"video_id": "YqvHooGN9hs", "published": "2026-12-14T09:18:00+00:00",
     "title": "LIVE: SUNDAY WORSHIP SERVICE ఆదివారం ఆరాధన| 13.12.2026| 6PM| By Ps. Joshua Deeven| JGM|PGC"},
    {"video_id": "4awi34tcMp4", "published": "2026-12-13T19:39:00+00:00",
     "title": "రక్షకుని పని | The Mission of the Saviour | ఆదివారం ఆరాధన| 13.12.2026| 8AM| JGM | PGC"},
    {"video_id": "wx1LM8MfKoQ", "published": "2026-12-13T23:30:00+00:00",
     "title": "LIVE: Prayer Warfare | Man of God. Joshua Gummalla | 14.12.2026 | 5AM | PGC JGM."},
    {"video_id": "AAAAAAAAAAA", "published": "2026-12-18T10:00:00+00:00",
     "title": "Sunday Worship | 20.12.2026 | 8 AM | JGM"},
]


LIVE = youtube.video_details({"video_id": "LIVEvideo01", "title": "Grand Christmas Celebration | JGM"})

def _player_page(**player):
    import json
    return "<script>var ytInitialPlayerResponse = " + json.dumps(player) + ";var meta = 1;</script>"


LIVE_PAGE = _player_page(
    videoDetails={"videoId": "LIVEvideo01", "title": "Grand Christmas Celebration &amp; Worship", "isLive": True},
    playabilityStatus={"status": "OK"},
)

TITLED_FEED = [
    {"video_id": "OLDrestart1", "published": "2026-12-20T11:52:00+00:00",
     "title": "LIVE:GRAND CHRISTMAS CELEBRATIONS 20.12.2026 |4PM JOSHUA GUMMALLA MINISTRIES"},
    {"video_id": "NEWrestart1", "published": "2026-12-20T12:08:00+00:00",
     "title": "LIVE:GRAND CHRISTMAS CELEBRATIONS 20.12.2026 |4PM JOSHUA GUMMALLA MINISTRIES"},
    {"video_id": "PRAYER00001", "published": "2026-12-22T11:56:00+00:00",
     "title": "LIVE: Prayer Warfare | Man of God. Joshua Gummalla | 23.12.2026 | 5AM | PGC JGM."},
    {"video_id": "SERMONupld1", "published": "2026-12-22T14:03:00+00:00",
     "title": "The Ministry of the Saviour | ఆదివారం ఆరాధన| 23.12.2026| 5AM|JGM|PGC"},
]


def _ist(*args):
    return datetime(*args, tzinfo=youtube.IST)


class LiveDetectionTests(TestCase):
    def test_title_start(self):
        self.assertEqual(youtube.title_start("LIVE: X 20.12.2026 |4PM JGM"), _ist(2026, 12, 20, 16, 0))
        self.assertEqual(youtube.title_start("X | 13.12.26 | 10:30 am"), _ist(2026, 12, 13, 10, 30))
        self.assertIsNone(youtube.title_start("No time here 13.12.2026"))

    def test_on_air_by_title_takes_newest_restart(self):
        v = youtube.live_from_titles(TITLED_FEED, _ist(2026, 12, 20, 16, 30))
        self.assertEqual(v["video_id"], "NEWrestart1")
        self.assertIn("autoplay=1", v["embed_url"])

    def test_live_title_beats_upload_with_same_time(self):
        v = youtube.live_from_titles(TITLED_FEED, _ist(2026, 12, 23, 5, 20))
        self.assertEqual(v["video_id"], "PRAYER00001")

    def test_window(self):
        self.assertIsNotNone(youtube.live_from_titles(TITLED_FEED, _ist(2026, 12, 20, 15, 50)))
        self.assertIsNone(youtube.live_from_titles(TITLED_FEED, _ist(2026, 12, 20, 15, 30)))
        self.assertIsNone(youtube.live_from_titles(TITLED_FEED, _ist(2026, 12, 20, 19, 30)))

    def test_api_reports_live_video(self):
        body = {"items": [
            {"id": "PRAYER00001", "snippet": {"liveBroadcastContent": "upcoming", "title": "Prayer"}},
            {"id": "NEWrestart1", "snippet": {"liveBroadcastContent": "live", "title": "Christmas"},
             "liveStreamingDetails": {"actualStartTime": "2026-12-20T10:30:00Z"}},
        ]}
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = json.dumps(body).encode()
        with mock.patch("core.youtube.urlopen", return_value=resp):
            v = youtube.live_from_api(TITLED_FEED, "key")
        self.assertEqual(v["video_id"], "NEWrestart1")

    def test_api_failure_falls_back(self):
        with mock.patch("core.youtube.urlopen", side_effect=OSError("down")):
            self.assertIs(youtube.live_from_api(TITLED_FEED, "key"), False)

    def test_channel_live_now_uses_titles_without_key(self):
        cache.clear()
        with mock.patch("core.youtube.channel_feed", return_value=TITLED_FEED), \
             mock.patch("core.youtube.live_from_page", return_value=None), \
             mock.patch.dict("os.environ", {"YOUTUBE_API_KEY": ""}):
            v = youtube.channel_live_now("UC3Luqv5blbhS7QtIDxNDSaA", now=_ist(2026, 12, 23, 5, 10))
        self.assertEqual(v["video_id"], "PRAYER00001")


class LivePageTests(TestCase):
    def test_live_broadcast(self):
        v = youtube.parse_live_page(LIVE_PAGE)
        self.assertEqual(v["video_id"], "LIVEvideo01")
        self.assertEqual(v["title"], "Grand Christmas Celebration & Worship")

    def test_upcoming_broadcast_is_not_live(self):
        page = _player_page(videoDetails={"videoId": "dZ3LAPxHMEY", "isUpcoming": True, "isLiveContent": True},
                            playabilityStatus={"status": "LIVE_STREAM_OFFLINE"})
        self.assertIsNone(youtube.parse_live_page(page))

    def test_blocked_page_is_not_live(self):
        self.assertIsNone(youtube.parse_live_page("<TITLE>302 Moved</TITLE> google.com/sorry"))

    def test_network_failure_is_not_live(self):
        cache.clear()
        with mock.patch("core.youtube.urlopen", side_effect=OSError("down")), \
             mock.patch("core.youtube.channel_feed", return_value=[]):
            self.assertIsNone(youtube.channel_live_now("UC3Luqv5blbhS7QtIDxNDSaA"))


class FeedMatchingTests(TestCase):
    def test_matches_date_and_time(self):
        v = youtube.find_service_video(FEED, date(2026, 12, 13), time(8, 0))
        self.assertEqual(v["video_id"], "4awi34tcMp4")

    def test_newest_of_duplicates_wins(self):
        v = youtube.find_service_video(FEED, date(2026, 12, 13), time(18, 0))
        self.assertEqual(v["video_id"], "YqvHooGN9hs")

    def test_8am_does_not_match_18_or_other_dates(self):
        self.assertIsNone(youtube.find_service_video(FEED, date(2026, 12, 6), time(8, 0)))
        self.assertIsNone(youtube.find_service_video(FEED, date(2026, 12, 14), time(8, 0)))

    def test_spaced_time_and_details(self):
        v = youtube.video_details(youtube.find_service_video(FEED, date(2026, 12, 20), time(8, 0)))
        self.assertEqual(v["thumbnail_url"], "https://i.ytimg.com/vi/AAAAAAAAAAA/hqdefault.jpg")
        self.assertIn("/embed/AAAAAAAAAAA", v["embed_url"])

    def test_parse_feed(self):
        xml = b"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
        <entry><yt:videoId>4awi34tcMp4</yt:videoId><title>x | 13.12.2026 | 8AM</title>
        <published>2026-12-13T19:39:00+00:00</published></entry></feed>"""
        self.assertEqual(youtube._parse_feed(xml)[0]["video_id"], "4awi34tcMp4")


class TrackerTests(TestCase):
    def setUp(self):
        cache.clear()
        s = StreamSettings.load()
        s.youtube_channel_id = "UC3Luqv5blbhS7QtIDxNDSaA"
        s.youtube_channel_url = "https://www.youtube.com/@jgmpgc"
        s.save()

    def get(self, when, live=None):
        cache.clear()
        aware = timezone.make_aware(when, timezone.get_current_timezone())
        with mock.patch("core.youtube.channel_feed", return_value=FEED), \
             mock.patch("core.youtube.channel_live_now", return_value=live), \
             mock.patch("django.utils.timezone.now", return_value=aware):
            return self.client.get("/api/live-tracker/").json()

    def test_unscheduled_live_stream_is_shown(self):
        d = self.get(datetime(2026, 12, 20, 17, 28), live=LIVE)  # Christmas event before 6 PM
        self.assertEqual(d["status"], "live")
        self.assertEqual(d["current_service"]["name"], "Grand Christmas Celebration | JGM")
        self.assertIn("/embed/LIVEvideo01", d["current_service"]["embed_url"])
        self.assertTrue(d["current_service"]["is_special"])

    def test_weekday_live_stream_is_shown(self):
        d = self.get(datetime(2026, 12, 16, 12, 0), live=LIVE)
        self.assertEqual(d["status"], "live")
        self.assertEqual(d["current_service"]["stream_url"], "https://www.youtube.com/watch?v=LIVEvideo01")

    def test_scheduled_service_plays_the_live_broadcast(self):
        d = self.get(datetime(2026, 12, 13, 8, 30), live=LIVE)
        self.assertEqual(d["current_service"]["name"], "8 AM Live Service")
        self.assertIn("/embed/LIVEvideo01", d["current_service"]["embed_url"])

    def test_services_named_by_time(self):
        names = [s["name"] for s in self.get(datetime(2026, 12, 16, 12, 0))["schedule"]]
        self.assertEqual(names, ["6 AM Service", "8 AM Live Service", "10 AM Service", "6 PM Live Service"])

    def test_next_scheduled_stream_has_thumbnail(self):
        d = self.get(datetime(2026, 12, 16, 12, 0))  # Wednesday
        self.assertEqual(d["next_service"]["name"], "8 AM Live Service")
        self.assertIn("AAAAAAAAAAA", d["next_service"]["thumbnail_url"])
        self.assertEqual(d["next_service"]["stream_url"], "https://www.youtube.com/watch?v=AAAAAAAAAAA")
        self.assertEqual(d["last_service_video"]["video_id"], "YqvHooGN9hs")

    def test_after_8am_moves_to_6pm(self):
        d = self.get(datetime(2026, 12, 13, 10, 0))  # Sunday, 8 AM service over
        self.assertEqual(d["next_service"]["name"], "6 PM Live Service")
        self.assertIn("YqvHooGN9hs", d["next_service"]["thumbnail_url"])

    def test_live_uses_matched_video(self):
        d = self.get(datetime(2026, 12, 13, 8, 30))
        self.assertEqual(d["status"], "live")
        self.assertIn("/embed/4awi34tcMp4", d["current_service"]["embed_url"])

    def test_unscheduled_falls_back_to_channel(self):
        d = self.get(datetime(2026, 12, 20, 12, 0))  # 6 PM on 20th not in feed
        self.assertEqual(d["next_service"]["name"], "6 PM Live Service")
        self.assertEqual(d["next_service"]["thumbnail_url"], "")
        self.assertIn("live_stream?channel=", d["next_service"]["embed_url"])


class RecentServicesTests(TestCase):
    def setUp(self):
        s = StreamSettings.load()
        s.youtube_channel_id = "UC3Luqv5blbhS7QtIDxNDSaA"
        s.save()

    def get(self, when):
        aware = timezone.make_aware(when, timezone.get_current_timezone())
        with mock.patch("core.youtube.channel_feed", return_value=FEED), \
             mock.patch("django.utils.timezone.now", return_value=aware):
            return self.client.get("/api/recent-services/").json()["results"]

    def test_lists_last_sunday_newest_first(self):
        r = self.get(datetime(2026, 12, 16, 12, 0))
        self.assertEqual([(v["name"], v["video_id"]) for v in r],
                         [("6 PM Live Service", "YqvHooGN9hs"), ("8 AM Live Service", "4awi34tcMp4")])
        self.assertEqual(r[0]["date"], "2026-12-13")

    def test_skips_services_not_yet_held(self):
        r = self.get(datetime(2026, 12, 20, 7, 0))  # before 8 AM on the 20th
        self.assertEqual(r[0]["date"], "2026-12-13")

    def test_new_sunday_replaces_last_sunday(self):
        r = self.get(datetime(2026, 12, 20, 22, 0))  # 20th's services are over
        self.assertEqual([(v["date"], v["video_id"]) for v in r], [("2026-12-20", "AAAAAAAAAAA")])
