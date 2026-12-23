from unittest import mock

from django.test import TestCase, override_settings

from . import followup
from .models import PrayerRequest, Question

SHEET = dict(PRAYER_SHEET_WEBHOOK_URL="https://script.google.com/macros/s/x/exec",
             PRAYER_SHEET_TOKEN="t0ken")
BREVO = dict(BREVO_API_KEY="xkeysib-test", BREVO_SENDER_EMAIL="info@jgm.church",
             BREVO_SENDER_NAME="Joshua Gummalla Ministries",
             PRAYER_TEAM_EMAIL="team@example.org")


def ok_response(text='{"ok":true}'):
    return mock.Mock(ok=True, status_code=200, text=text)


class FollowupTests(TestCase):
    def make(self, **kw):
        data = dict(full_name="Ravi Kumar", email="ravi@example.org", phone="+91 98480 12345",
                    request_text="Please pray for my mother's health.", is_confidential=True)
        data.update(kw)
        return PrayerRequest.objects.create(**data)

    @override_settings(PRAYER_SHEET_WEBHOOK_URL="", PRAYER_SHEET_TOKEN="", BREVO_API_KEY="")
    def test_does_nothing_without_keys(self):
        with mock.patch("submissions.followup.requests.post") as post:
            followup.run(self.make())
        post.assert_not_called()

    @override_settings(**SHEET, BREVO_API_KEY="")
    def test_sends_row_to_sheet(self):
        with mock.patch("submissions.followup.requests.post", return_value=ok_response()) as post:
            p = self.make()
            followup.run(p)
        url = post.call_args.args[0]
        body = post.call_args.kwargs["json"]
        self.assertEqual(url, SHEET["PRAYER_SHEET_WEBHOOK_URL"])
        self.assertEqual(body["token"], "t0ken")
        self.assertEqual(body["request_id"], f"PR-{p.pk:05d}")
        self.assertEqual(body["mobile"], "+91 98480 12345")
        self.assertEqual(body["keep_private"], "Yes")

    @override_settings(PRAYER_SHEET_WEBHOOK_URL="", PRAYER_SHEET_TOKEN="", **BREVO)
    def test_brevo_confirmation_and_team_email(self):
        with mock.patch("submissions.followup.requests.post", return_value=ok_response()) as post:
            followup.run(self.make())
        self.assertEqual(post.call_count, 2)
        visitor, team = (c.kwargs["json"] for c in post.call_args_list)
        self.assertEqual(visitor["to"][0]["email"], "ravi@example.org")
        self.assertEqual(visitor["sender"]["email"], "info@jgm.church")
        self.assertNotIn("mother", visitor["htmlContent"])      # request text not repeated
        self.assertIn("Dear Ravi", visitor["htmlContent"])
        self.assertEqual(team["to"][0]["email"], "team@example.org")
        self.assertIn("mother", team["htmlContent"])
        self.assertEqual(team["replyTo"]["email"], "ravi@example.org")
        self.assertEqual(post.call_args.kwargs["headers"]["api-key"], "xkeysib-test")

    @override_settings(PRAYER_SHEET_WEBHOOK_URL="", PRAYER_SHEET_TOKEN="", **BREVO)
    def test_no_visitor_email_when_address_missing(self):
        with mock.patch("submissions.followup.requests.post", return_value=ok_response()) as post:
            followup.run(self.make(email=""))
        self.assertEqual([c.kwargs["json"]["to"][0]["email"] for c in post.call_args_list],
                         ["team@example.org"])

    @override_settings(**SHEET, **BREVO)
    def test_failures_never_raise(self):
        with mock.patch("submissions.followup.requests.post", side_effect=OSError("down")):
            followup.run(self.make())  # no exception

    @override_settings(**SHEET, BREVO_API_KEY="")
    def test_missed_requests_are_sent_later_and_only_once(self):
        old, new = self.make(), self.make(full_name="Second Person")
        with mock.patch("submissions.followup.requests.post",
                        side_effect=followup.requests.ConnectionError("down")):
            followup.run(old)
        self.assertEqual(PrayerRequest.objects.filter(in_sheet=False).count(), 2)
        with mock.patch("submissions.followup.requests.post", return_value=ok_response()) as post:
            followup.run()
            followup.run()
        self.assertEqual([c.kwargs["json"]["request_id"] for c in post.call_args_list],
                         [followup.request_id(old), followup.request_id(new)])
        self.assertFalse(PrayerRequest.objects.filter(in_sheet=False).exists())

    @override_settings(**SHEET, BREVO_API_KEY="")
    def test_refused_request_stays_waiting(self):
        self.make()
        with mock.patch("submissions.followup.requests.post",
                        return_value=ok_response('{"ok":false,"error":"unauthorised"}')):
            followup.run()
        self.assertTrue(PrayerRequest.objects.filter(in_sheet=False).exists())

    @override_settings(**SHEET, **BREVO)
    def test_catching_up_sends_no_emails(self):
        self.make()
        with mock.patch("submissions.followup.requests.post", return_value=ok_response()) as post:
            followup.run()
        self.assertEqual([c.args[0] for c in post.call_args_list], [SHEET["PRAYER_SHEET_WEBHOOK_URL"]])

    @override_settings(**SHEET, **BREVO)
    def test_questions_go_to_the_sheet_without_emails(self):
        q = Question.objects.create(name="Asha", email="asha@example.org",
                                    message="What time is the youth meeting?")
        with mock.patch("submissions.followup.requests.post", return_value=ok_response()) as post:
            followup.run()
            followup.run()
        post.assert_called_once()
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["request_id"], f"Q-{q.pk:05d}")
        self.assertEqual(body["request"], "[Question] What time is the youth meeting?")
        self.assertEqual(body["email"], "asha@example.org")
        q.refresh_from_db()
        self.assertTrue(q.in_sheet)

    def test_question_form_starts_the_copy(self):
        with mock.patch("submissions.followup.start") as start:
            r = self.client.post("/api/questions/", {
                "name": "Asha", "email": "asha@example.org",
                "message": "What time is the youth meeting?",
            }, content_type="application/json")
        self.assertEqual(r.status_code, 201, r.content)
        start.assert_called_once_with()

    def test_html_is_escaped(self):
        p = self.make(full_name="<b>Eve</b>", request_text="<script>x</script> please pray")
        self.assertNotIn("<script>", followup.team_html(p))
        self.assertNotIn("<b>Eve", followup.confirmation_html(p))

    def test_api_still_returns_201(self):
        with mock.patch("submissions.followup.start") as start:
            r = self.client.post("/api/prayer-requests/", {
                "full_name": "Ravi Kumar", "email": "ravi@example.org", "phone": "9848012345",
                "request_text": "Please pray for my family.", "is_confidential": True,
            }, content_type="application/json")
        self.assertEqual(r.status_code, 201, r.content)
        start.assert_called_once()
