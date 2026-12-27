import json
from datetime import date, datetime, time
from unittest import mock

from django.core.cache import cache
from django.test import RequestFactory, TestCase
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


XMAS_FEED = [
    {"video_id": "XMAS0730aaa", "published": "2026-12-24T12:55:00+00:00",
     "title": "LIVE: CHRISTMAS WORSHIP SERVICE | క్రిస్మస్ ఆరాధన | 25.12.2026 | 07:30 AM | JGM || PGC |"},
    {"video_id": "XMAS1030aaa", "published": "2026-12-24T12:54:00+00:00",
     "title": "LIVE: CHRISTMAS WORSHIP SERVICE | క్రిస్మస్ ఆరాధన | 25.12.2026 | 10:30AM | JGM || PGC |"},
    {"video_id": "MESSAGEupld", "published": "2026-12-24T11:30:00+00:00",
     "title": "The Saviour రక్షకుడు|Christmas Message| By man of God Joshua Gummalla|JGM"},
    {"video_id": "PRAY25aaaaa", "published": "2026-12-24T09:55:00+00:00",
     "title": "LIVE: Prayer Warfare ప్రార్ధన పోరాటం | Man of God. Joshua Gummalla | 25.12.2026 | 5AM | PGC JGM."},
    {"video_id": "PRAY24aaaaa", "published": "2026-12-23T23:30:00+00:00",
     "title": "LIVE: Prayer Warfare ప్రార్ధన పోరాటం | Man of God. Joshua Gummalla | 24.12.2026 | 5AM | PGC JGM."},
]


class LiveDetectionTests(TestCase):
    def test_title_start(self):
        self.assertEqual(youtube.title_start("LIVE: X 20.12.2026 |4PM JGM"), _ist(2026, 12, 20, 16, 0))
        self.assertEqual(youtube.title_start("X | 13.12.26 | 10:30 am"), _ist(2026, 12, 13, 10, 30))
        self.assertEqual(youtube.title_start("X | 25.12.2026 | 07:30 AM"), _ist(2026, 12, 25, 7, 30))
        self.assertIsNone(youtube.title_start("No time here 13.12.2026"))

    def test_short_title(self):
        self.assertEqual(youtube.short_title(XMAS_FEED[0]["title"]), "Christmas Worship Service")
        self.assertEqual(youtube.short_title(TITLED_FEED[0]["title"]), "Grand Christmas Celebrations")
        self.assertEqual(youtube.short_title(XMAS_FEED[3]["title"]), "Prayer Warfare ప్రార్ధన పోరాటం")

    def test_scheduled_streams_are_upcoming_in_order(self):
        r = youtube.broadcasts_from_titles(XMAS_FEED, _ist(2026, 12, 24, 18, 0))
        self.assertIsNone(r["live"])
        self.assertEqual([u["video_id"] for u in r["upcoming"]], ["PRAY25aaaaa", "XMAS0730aaa", "XMAS1030aaa"])
        self.assertEqual(r["upcoming"][1]["starts_at"], "2026-12-25T07:30:00+05:30")
        self.assertEqual(r["last"]["video_id"], "PRAY24aaaaa")

    def test_live_during_the_service(self):
        r = youtube.broadcasts_from_titles(XMAS_FEED, _ist(2026, 12, 25, 7, 45))
        self.assertEqual(r["live"]["video_id"], "XMAS0730aaa")
        self.assertIn("autoplay=1", r["live"]["embed_url"])
        self.assertEqual([u["video_id"] for u in r["upcoming"]], ["XMAS1030aaa"])
        self.assertEqual(r["last"]["video_id"], "PRAY25aaaaa")

    def test_newest_restart_and_window(self):
        self.assertEqual(youtube.broadcasts_from_titles(TITLED_FEED, _ist(2026, 12, 20, 16, 30))["live"]["video_id"],
                         "NEWrestart1")
        self.assertIsNotNone(youtube.broadcasts_from_titles(TITLED_FEED, _ist(2026, 12, 20, 15, 50))["live"])
        self.assertIsNone(youtube.broadcasts_from_titles(TITLED_FEED, _ist(2026, 12, 20, 19, 30))["live"])

    def test_live_title_beats_upload_with_same_time(self):
        r = youtube.broadcasts_from_titles(TITLED_FEED, _ist(2026, 12, 23, 5, 20))
        self.assertEqual(r["live"]["video_id"], "PRAYER00001")

    def _api(self, items, now):
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = json.dumps({"items": items}).encode()
        with mock.patch("core.youtube.urlopen", return_value=resp):
            return youtube.broadcasts_from_api(XMAS_FEED, "key", now)

    def test_api_live_upcoming_and_last(self):
        r = self._api([
            {"id": "XMAS0730aaa", "snippet": {"liveBroadcastContent": "live", "title": XMAS_FEED[0]["title"]},
             "liveStreamingDetails": {"actualStartTime": "2026-12-25T02:01:00Z"}},
            {"id": "XMAS1030aaa", "snippet": {"liveBroadcastContent": "upcoming", "title": XMAS_FEED[1]["title"]},
             "liveStreamingDetails": {"scheduledStartTime": "2026-12-25T05:00:00Z"}},
            {"id": "OLDplacehld", "snippet": {"liveBroadcastContent": "upcoming", "title": "JGM is live"},
             "liveStreamingDetails": {"scheduledStartTime": "2026-08-02T02:39:45Z"}},
            {"id": "PRAY25aaaaa", "snippet": {"liveBroadcastContent": "none", "title": XMAS_FEED[3]["title"]},
             "liveStreamingDetails": {"actualStartTime": "2026-12-24T23:30:00Z",
                                      "actualEndTime": "2026-12-25T01:00:00Z"}},
        ], _ist(2026, 12, 25, 7, 45))
        self.assertEqual(r["live"]["video_id"], "XMAS0730aaa")
        self.assertEqual([u["video_id"] for u in r["upcoming"]], ["XMAS1030aaa"])  # stale placeholder dropped
        self.assertEqual(r["upcoming"][0]["starts_at"], "2026-12-25T10:30:00+05:30")
        self.assertEqual(r["last"]["video_id"], "PRAY25aaaaa")

    def test_api_failure_falls_back_to_titles(self):
        cache.clear()
        with mock.patch("core.youtube.channel_feed", return_value=XMAS_FEED), \
             mock.patch("core.youtube.urlopen", side_effect=OSError("down")), \
             mock.patch.dict("os.environ", {"YOUTUBE_API_KEY": "key"}):
            r = youtube.channel_broadcasts("UC3Luqv5blbhS7QtIDxNDSaA", now=_ist(2026, 12, 24, 18, 0))
        self.assertEqual(len(r["upcoming"]), 3)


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
             mock.patch("core.youtube.channel_feed", return_value=[]), \
             mock.patch.dict("os.environ", {"YOUTUBE_API_KEY": ""}):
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

    def get(self, when):
        cache.clear()
        aware = timezone.make_aware(when, timezone.get_current_timezone())
        found = youtube.broadcasts_from_titles(XMAS_FEED, aware)
        with mock.patch("core.youtube.channel_broadcasts", return_value=found), \
             mock.patch("django.utils.timezone.now", return_value=aware):
            return self.client.get("/api/live-tracker/").json()

    def test_scheduled_stream_is_next_with_countdown_time(self):
        d = self.get(datetime(2026, 12, 24, 18, 0))
        self.assertEqual(d["status"], "upcoming")
        self.assertEqual(d["next_service"]["name"], "Prayer Warfare ప్రార్ధన పోరాటం")
        self.assertEqual(d["next_service"]["starts_at"], "2026-12-25T05:00:00+05:30")
        self.assertEqual(d["next_service"]["stream_url"], "https://www.youtube.com/watch?v=PRAY25aaaaa")
        self.assertEqual(len(d["upcoming"]), 3)
        self.assertEqual(d["last_service_video"]["video_id"], "PRAY24aaaaa")

    def test_live_plays_the_broadcast(self):
        d = self.get(datetime(2026, 12, 25, 7, 45))
        self.assertEqual(d["status"], "live")
        self.assertEqual(d["current_service"]["name"], "Christmas Worship Service")
        self.assertIn("/embed/XMAS0730aaa", d["current_service"]["embed_url"])
        self.assertEqual([u["video_id"] for u in d["upcoming"]], ["XMAS1030aaa"])

    def test_nothing_scheduled_is_offline(self):
        d = self.get(datetime(2027, 1, 10, 12, 0))
        self.assertEqual(d["status"], "offline")
        self.assertIsNone(d["next_service"])
        self.assertEqual(d["last_service_video"]["video_id"], "XMAS1030aaa")

    def test_sunday_without_youtube_schedule_is_not_live(self):
        d = self.get(datetime(2027, 1, 3, 8, 30))  # a Sunday, nothing on YouTube
        self.assertEqual(d["status"], "offline")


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


class FeedOutageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_uploads_from_api(self):
        body = {"items": [
            {"snippet": {"title": XMAS_FEED[0]["title"], "publishedAt": "2026-12-24T12:55:00Z"},
             "contentDetails": {"videoId": "XMAS0730aaa"}},
            {"snippet": {"title": "bad"}, "contentDetails": {"videoId": "nope"}},
        ]}
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = json.dumps(body).encode()
        with mock.patch("core.youtube.urlopen", return_value=resp) as opened:
            entries = youtube.uploads_from_api("UC3Luqv5blbhS7QtIDxNDSaA", "key")
        self.assertEqual([e["video_id"] for e in entries], ["XMAS0730aaa"])
        self.assertIn("playlistId=UU3Luqv5blbhS7QtIDxNDSaA", opened.call_args[0][0].full_url)

    def test_feed_outage_keeps_last_good_copy(self):
        xml = b"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015">
        <entry><yt:videoId>4awi34tcMp4</yt:videoId><title>x | 13.12.2026 | 8AM</title>
        <published>2026-12-13T19:39:00+00:00</published></entry></feed>"""
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = xml
        with mock.patch("core.youtube.urlopen", return_value=resp):
            self.assertEqual(len(youtube.channel_feed("UC3Luqv5blbhS7QtIDxNDSaA")), 1)
        cache.delete(f"{youtube.FEED_CACHE_KEY}:UC3Luqv5blbhS7QtIDxNDSaA")  # 3 minutes later
        with mock.patch("core.youtube.urlopen", side_effect=OSError("503")):
            self.assertEqual(len(youtube.channel_feed("UC3Luqv5blbhS7QtIDxNDSaA")), 1)

    def test_key_uses_uploads_list_when_feed_is_down(self):
        api = {"live": None, "upcoming": [], "last": None}
        with mock.patch("core.youtube.uploads_from_api", return_value=XMAS_FEED) as uploads, \
             mock.patch("core.youtube.channel_feed", return_value=[]) as feed, \
             mock.patch("core.youtube.broadcasts_from_api", return_value=api) as lookup, \
             mock.patch.dict("os.environ", {"YOUTUBE_API_KEY": "key"}):
            youtube.channel_broadcasts("UC3Luqv5blbhS7QtIDxNDSaA")
        uploads.assert_called_once()
        feed.assert_not_called()
        self.assertEqual(lookup.call_args[0][0], XMAS_FEED)


class ConcurrentLiveTests(TestCase):
    def _api(self, items):
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = json.dumps({"items": items}).encode()
        with mock.patch("core.youtube.urlopen", return_value=resp) as opened:
            result = youtube.broadcasts_from_api(XMAS_FEED, "key", _ist(2026, 12, 25, 8, 30))
        self.assertIn("player", opened.call_args[0][0].full_url)
        return result

    def _live(self, vid, started, width, height):
        return {"id": vid, "snippet": {"liveBroadcastContent": "live", "title": XMAS_FEED[0]["title"]},
                "liveStreamingDetails": {"actualStartTime": started},
                "player": {"embedWidth": str(width), "embedHeight": str(height)}}

    def test_widescreen_beats_vertical_even_if_vertical_started_first(self):
        r = self._api([self._live("VERTICAL001", "2026-12-25T01:55:00Z", 405, 720),
                       self._live("WIDESCREEN1", "2026-12-25T02:00:00Z", 1280, 720)])
        self.assertEqual(r["live"]["video_id"], "WIDESCREEN1")

    def test_same_shape_takes_the_one_that_started_first(self):
        r = self._api([self._live("LATERstream", "2026-12-25T02:20:00Z", 1280, 720),
                       self._live("MAINstream1", "2026-12-25T02:00:00Z", 1280, 720)])
        self.assertEqual(r["live"]["video_id"], "MAINstream1")

    def test_unknown_shape_takes_the_one_that_started_first(self):
        a = self._live("LATERstream", "2026-12-25T02:20:00Z", 0, 0)
        b = self._live("MAINstream1", "2026-12-25T02:00:00Z", 0, 0)
        a.pop("player"), b.pop("player")
        self.assertEqual(self._api([a, b])["live"]["video_id"], "MAINstream1")


class StartupTests(TestCase):
    def test_nothing_pending_after_test_migrations(self):
        from config.startup import needs_migrate, pending_migrations
        self.assertEqual(pending_migrations(), [])
        self.assertFalse(needs_migrate())

    def test_quick_check_spots_a_missing_migration(self):
        from config import startup
        extra = startup.migrations_on_disk() | {("core", "9999_future")}
        with mock.patch.object(startup, "migrations_on_disk", return_value=extra):
            self.assertTrue(startup.needs_migrate())

    def test_prepare_database_migrates_only_when_needed(self):
        from config import startup
        env = {"DJANGO_SUPERUSER_USERNAME": "a", "DJANGO_SUPERUSER_PASSWORD": "b"}
        with mock.patch.object(startup, "needs_migrate", return_value=True), \
             mock.patch.dict("os.environ", env), \
             mock.patch("django.core.management.call_command") as call:
            startup.prepare_database()
        self.assertEqual([c.args[0] for c in call.call_args_list], ["migrate", "ensure_admin"])
        with mock.patch.object(startup, "needs_migrate", return_value=False), \
             mock.patch("django.core.management.call_command") as call:
            startup.prepare_database()
        self.assertEqual(call.call_args_list, [])  # no admin settings: nothing to do

    def test_prepare_database_never_raises(self):
        from config import startup
        with mock.patch.object(startup, "needs_migrate", side_effect=RuntimeError("db down")):
            startup.prepare_database()  # logged, not raised

    def test_middleware_runs_once_and_skips_health_checks(self):
        from config import startup
        startup._prepared = False
        with mock.patch.dict("os.environ", {"VERCEL": "1"}), \
             mock.patch.object(startup, "prepare_database") as prep:
            mw = startup.StartupMiddleware(lambda r: "ok")
            rf = RequestFactory()
            mw(rf.get("/api/health/"))
            prep.assert_not_called()
            mw(rf.get("/api/events/"))
            mw(rf.get("/api/live-tracker/"))
            prep.assert_called_once()
        startup._prepared = False


class HealthTests(TestCase):
    def test_health_does_not_touch_the_database(self):
        with self.assertNumQueries(0):
            r = self.client.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_health_db_check(self):
        r = self.client.get("/api/health/?db=1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["database"], "ok")


class CacheTableTests(TestCase):
    def test_database_cache_works_with_the_migrated_table(self):
        from django.core.cache import caches
        from django.core.management import call_command
        conf = {"default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache",
                            "LOCATION": "jgm_cache"}}
        with self.settings(CACHES=conf):
            call_command("createcachetable")  # what migration 0009 runs on Vercel
            c = caches.create_connection("default")
            c.set("k", "v", 30)
            self.assertEqual(c.get("k"), "v")


class ChannelSeedTests(TestCase):
    def test_fresh_database_has_the_jgm_channel(self):
        from core.models import StreamSettings
        s = StreamSettings.load()
        self.assertEqual(s.youtube_channel_id, "UC3Luqv5blbhS7QtIDxNDSaA")
        self.assertEqual(s.youtube_channel_url, "https://www.youtube.com/@jgmpgc")


class EnsureAdminTests(TestCase):
    env = {"DJANGO_SUPERUSER_USERNAME": "admin1", "DJANGO_SUPERUSER_PASSWORD": "new-pass-123"}

    def setUp(self):
        from django.contrib.auth import get_user_model
        self.User = get_user_model()
        self.User.objects.create_superuser("admin1", "", "old-pass-123")

    def run_cmd(self, **extra):
        from django.core.management import call_command
        with mock.patch.dict("os.environ", {**self.env, **extra}):
            call_command("ensure_admin", stdout=mock.MagicMock())
        return self.User.objects.get(username="admin1")

    def test_existing_password_kept_by_default(self):
        self.assertTrue(self.run_cmd().check_password("old-pass-123"))

    def test_reset_switch_sets_the_new_password(self):
        user = self.run_cmd(DJANGO_SUPERUSER_RESET_PASSWORD="1")
        self.assertTrue(user.check_password("new-pass-123"))
        self.assertTrue(user.is_superuser and user.is_staff and user.is_active)
