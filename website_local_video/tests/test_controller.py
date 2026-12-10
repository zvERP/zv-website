from lxml import etree

from odoo import http
from odoo.tests import HttpCase, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestLocalVideoAccess(HttpCase):
    def setUp(self):
        super().setUp()
        self.website = self.env.ref("website.default_website")
        self.video = (
            self.env["ir.attachment"]
            .sudo()
            .create(
                {
                    "name": "public-page-video.mp4",
                    "raw": b"not-a-real-video-but-enough-for-streaming",
                    "mimetype": "video/mp4",
                    "public": False,
                    "res_model": "website",
                    "res_id": self.website.id,
                }
            )
        )
        self.token = self.video.generate_access_token()[0]

    def _video_url(self, attachment=None, token=None):
        attachment = attachment or self.video
        token = token or self.token
        return (
            f"/website_local_video/content/{attachment.id}"
            f"?access_token={token}"
        )

    def test_valid_token_streams_video(self):
        response = self.url_open(self._video_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "video/mp4")

    def test_missing_or_wrong_token_is_not_found(self):
        without_token = self.url_open(
            f"/website_local_video/content/{self.video.id}"
        )
        wrong_token = self.url_open(self._video_url(token="not-the-token"))
        self.assertEqual(without_token.status_code, 404)
        self.assertEqual(wrong_token.status_code, 404)

    def test_token_cannot_be_reused_with_another_id(self):
        other = (
            self.env["ir.attachment"]
            .sudo()
            .create(
                {
                    "name": "internal.pdf",
                    "raw": b"internal",
                    "mimetype": "application/pdf",
                    "public": False,
                    "res_model": "website",
                    "res_id": self.website.id,
                }
            )
        )
        response = self.url_open(self._video_url(attachment=other))
        self.assertEqual(response.status_code, 404)

    def test_correct_token_does_not_expose_an_unrelated_attachment(self):
        internal = (
            self.env["ir.attachment"]
            .sudo()
            .create(
                {
                    "name": "internal.pdf",
                    "raw": b"internal",
                    "mimetype": "application/pdf",
                    "public": False,
                    "res_model": "website",
                    "res_id": self.website.id,
                }
            )
        )
        internal_token = internal.generate_access_token()[0]
        response = self.url_open(
            self._video_url(attachment=internal, token=internal_token)
        )
        self.assertEqual(response.status_code, 404)

    def test_generic_content_route_does_not_expose_video(self):
        response = self.url_open(f"/web/content/{self.video.id}")
        self.assertEqual(response.status_code, 404)


@tagged("post_install", "-at_install")
class TestLocalVideoUpload(HttpCase):
    def setUp(self):
        super().setUp()
        self.website = self.env.ref("website.default_website")

    def _upload(
        self, filename="holiday.mp4", content=b"fake-video", mimetype="video/mp4"
    ):
        return self.url_open(
            "/website_local_video/upload",
            data={"csrf_token": http.Request.csrf_token(self)},
            files={"ufile": (filename, content, mimetype)},
        )

    def test_editor_can_upload_a_video(self):
        self.authenticate("admin", "admin")
        response = self._upload()
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["access_token"])
        self.assertEqual(
            payload["url"],
            "/website_local_video/content/%s?access_token=%s"
            % (payload["id"], payload["access_token"]),
        )

        attachment = self.env["ir.attachment"].browse(payload["id"])
        self.assertEqual(attachment.name, "holiday.mp4")
        self.assertEqual(attachment.mimetype, "video/mp4")
        self.assertEqual(attachment.res_model, "website")
        self.assertEqual(attachment.res_id, self.website.id)
        self.assertFalse(attachment.public)

        streamed = self.url_open(payload["url"])
        self.assertEqual(streamed.status_code, 200)
        self.assertEqual(streamed.headers["Content-Type"], "video/mp4")

    def test_upload_rejects_unsupported_files(self):
        self.authenticate("admin", "admin")
        response = self._upload(
            filename="notes.pdf", content=b"pdf", mimetype="application/pdf"
        )
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.json()["error"])

    def test_upload_is_forbidden_for_non_editors(self):
        self.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "Portal Viewer",
                "login": "portal_video",
                "password": "portal_video",
                "groups_id": [(6, 0, [self.env.ref("base.group_portal").id])],
            }
        )
        self.authenticate("portal_video", "portal_video")
        response = self._upload()
        self.assertEqual(response.status_code, 403)
        self.assertTrue(response.json()["error"])


class TestLocalVideoSnippet(TransactionCase):
    def test_snippet_is_registered_in_the_builder_menu(self):
        arch = etree.fromstring(
            self.env.ref("website_local_video.snippets").get_combined_arch()
        )
        entry = arch.xpath(
            "//snippets[@id='snippet_structure']"
            "/t[@t-snippet='website_local_video.s_local_video']"
        )
        self.assertEqual(len(entry), 1)
        # A snippet without a group is not listed in any tab of the builder.
        self.assertEqual(entry[0].get("group"), "content")
