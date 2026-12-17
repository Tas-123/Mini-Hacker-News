from datetime import datetime, timezone
import socket
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import hash_password, login_rate_limiter
from app.main import app
from app.models.category import Category
from app.models.user import User
from app.services.rss_fetcher import (
    FeedFetchError,
    FetchedFeed,
    ParsedFeedEntry,
    SSRFValidationError,
    SafeRedirectHandler,
    parse_feed_xml,
    validate_public_http_url,
)
from tests.test_auth_api import call_asgi, extract_cookie_value

RSS2_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Security Feed</title>
    <item>
      <guid>guid-101</guid>
      <title>Zero-Day Patch Released</title>
      <link>https://example.org/advisories/101</link>
      <description>&lt;p&gt;Vendors issued an &lt;b&gt;urgent&lt;/b&gt; security patch.&lt;/p&gt;</description>
      <pubDate>Thu, 17 Dec 2026 10:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Fallback Link Dedup Story</title>
      <link>https://example.org/advisories/102</link>
      <description>Short summary without GUID.</description>
    </item>
  </channel>
</rss>
"""

ATOM_SAMPLE = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Research Atom</title>
  <entry>
    <id>urn:uuid:atom-201</id>
    <title>New Kernel Mitigation</title>
    <link rel="alternate" href="https://example.org/atom/201" />
    <summary>Overview of kernel mitigation.</summary>
    <published>2026-12-17T09:30:00Z</published>
  </entry>
</feed>
"""


class RSSAPITestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.TestingSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=cls.engine,
        )
        Base.metadata.create_all(bind=cls.engine)

        def override_get_db():
            db = cls.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls._seed_users_and_categories()

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    @classmethod
    def _seed_users_and_categories(cls) -> None:
        db = cls.TestingSessionLocal()
        try:
            admin = User(
                email="admin@example.com",
                username="adminuser",
                hashed_password=hash_password("AdminPass123!"),
                role="admin",
                is_active=True,
            )
            member = User(
                email="member@example.com",
                username="memberuser",
                hashed_password=hash_password("MemberPass123!"),
                role="user",
                is_active=True,
            )
            cat = Category(name="Vulnerabilities", slug="vulnerabilities")
            db.add_all([admin, member, cat])
            db.commit()
        finally:
            db.close()

    def setUp(self) -> None:
        login_rate_limiter.reset("127.0.0.1")

    def _login_headers(self, email: str, password: str) -> list[tuple[bytes, bytes]]:
        _, _, headers = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": email, "password": password},
        )
        token = extract_cookie_value(headers, settings.AUTH_COOKIE_NAME)
        return [
            (b"cookie", f"{settings.AUTH_COOKIE_NAME}={token}".encode("utf-8")),
            (b"origin", b"http://localhost:5173"),
        ]

    def test_ssrf_url_and_redirect_validation(self) -> None:
        for bad in [
            "file:///etc/passwd",
            "http://localhost:8001/feed.xml",
            "http://127.0.0.1/feed.xml",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.5/rss.xml",
        ]:
            with self.assertRaises(SSRFValidationError):
                validate_public_http_url(bad)

        # DNS resolving to private IP must be rejected
        with patch("app.services.rss_fetcher.socket.getaddrinfo") as mock_dns:
            mock_dns.return_value = [
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.168.1.10", 443))
            ]
            with self.assertRaises(SSRFValidationError):
                validate_public_http_url("https://internal.example.com/feed.xml")

        # Redirect to loopback must be blocked by SafeRedirectHandler
        handler = SafeRedirectHandler()
        with self.assertRaises(SSRFValidationError):
            handler.redirect_request(None, None, 302, "Found", {}, "http://127.0.0.1/secret")

    def test_rss2_and_atom_parsing(self) -> None:
        rss_entries = parse_feed_xml(RSS2_SAMPLE)
        self.assertEqual(len(rss_entries), 2)
        self.assertEqual(rss_entries[0].guid, "guid-101")
        self.assertEqual(rss_entries[0].summary, "Vendors issued an urgent security patch.")
        self.assertEqual(rss_entries[1].guid, "https://example.org/advisories/102")

        atom_entries = parse_feed_xml(ATOM_SAMPLE)
        self.assertEqual(len(atom_entries), 1)
        self.assertEqual(atom_entries[0].guid, "urn:uuid:atom-201")
        self.assertEqual(atom_entries[0].link, "https://example.org/atom/201")

        with self.assertRaises(FeedFetchError):
            parse_feed_xml(b"<not-valid-xml")

    def test_rss_endpoints_require_admin_and_csrf(self) -> None:
        unauth, _, _ = call_asgi("GET", "/api/v1/admin/rss-sources")
        self.assertEqual(unauth, 401)

        member_headers = self._login_headers("member@example.com", "MemberPass123!")
        forbidden, _, _ = call_asgi("GET", "/api/v1/admin/rss-sources", headers=member_headers)
        self.assertEqual(forbidden, 403)

        admin_headers = self._login_headers("admin@example.com", "AdminPass123!")
        csrf_fail, _, _ = call_asgi(
            "POST",
            "/api/v1/admin/rss-sources/fetch-all",
            headers=[admin_headers[0]],
        )
        self.assertEqual(csrf_fail, 403)

    def test_rss_source_ingest_dedup_partial_failure_and_draft_conversion(self) -> None:
        admin_headers = self._login_headers("admin@example.com", "AdminPass123!")

        with patch("app.api.v1.admin_rss.validate_public_http_url", side_effect=lambda u: u.strip()):
            s1, src1, _ = call_asgi(
                "POST",
                "/api/v1/admin/rss-sources",
                {
                    "name": "Example Security",
                    "feed_url": "https://feeds.example.org/security.xml",
                    "category_id": 1,
                },
                headers=admin_headers,
            )
            self.assertEqual(s1, 201)

            s2, src2, _ = call_asgi(
                "POST",
                "/api/v1/admin/rss-sources",
                {
                    "name": "Broken Feed",
                    "feed_url": "https://feeds.example.org/broken.xml",
                    "category_id": 1,
                },
                headers=admin_headers,
            )
            self.assertEqual(s2, 201)

        # Fetch all: src1 succeeds, src2 errors -> fetch-all still completes both
        def fake_fetch(url: str, etag=None, last_modified=None):
            if "broken" in url:
                raise FeedFetchError("Feed server returned HTTP 503.")
            if etag == '"v1"':
                return FetchedFeed(not_modified=True, entries=[], etag='"v1"', last_modified=None)
            return FetchedFeed(
                not_modified=False,
                entries=[
                    ParsedFeedEntry(
                        guid="g-1",
                        title="Advisory One",
                        link="https://feeds.example.org/1",
                        summary="Short plain summary.",
                        published_at=datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc),
                    ),
                    ParsedFeedEntry(
                        guid="g-1",
                        title="Advisory One Duplicate",
                        link="https://feeds.example.org/1",
                        summary="Duplicate in same feed.",
                        published_at=None,
                    ),
                ],
                etag='"v1"',
                last_modified=None,
            )

        with patch("app.api.v1.admin_rss.fetch_and_parse_feed", side_effect=fake_fetch):
            f_status, f_data, _ = call_asgi(
                "POST", "/api/v1/admin/rss-sources/fetch-all", headers=admin_headers
            )
            self.assertEqual(f_status, 200)
            self.assertEqual(f_data["total_sources"], 2)
            self.assertEqual(f_data["total_created"], 1)
            statuses = {r["source_id"]: r["status"] for r in f_data["results"]}
            self.assertEqual(statuses[src1["id"]], "fetched")
            self.assertEqual(statuses[src2["id"]], "error")

            # Conditional 304 on repeat fetch
            f2_status, f2_data, _ = call_asgi(
                "POST", f"/api/v1/admin/rss-sources/{src1['id']}/fetch", headers=admin_headers
            )
            self.assertEqual(f2_status, 200)
            self.assertEqual(f2_data["status"], "not_modified")

        # Review queue lists pending item
        q_status, q_data, _ = call_asgi(
            "GET", "/api/v1/admin/rss-items", headers=admin_headers
        )
        self.assertEqual(q_status, 200)
        self.assertEqual(q_data["pending_count"], 1)
        rss_item_id = q_data["items"][0]["id"]

        # Convert to draft article (must NOT auto-publish)
        c_status, conv, _ = call_asgi(
            "POST",
            f"/api/v1/admin/rss-items/{rss_item_id}/convert",
            {},
            headers=admin_headers,
        )
        self.assertEqual(c_status, 201)
        self.assertEqual(conv["article"]["status"], "draft")
        self.assertIsNone(conv["article"]["published_at"])

        # Public API must NOT expose the draft
        _, pub_articles, _ = call_asgi("GET", "/api/v1/articles")
        self.assertEqual(pub_articles["total"], 0)

        # Converting same item again -> 409
        c2_status, _, _ = call_asgi(
            "POST",
            f"/api/v1/admin/rss-items/{rss_item_id}/convert",
            {},
            headers=admin_headers,
        )
        self.assertEqual(c2_status, 409)


if __name__ == "__main__":
    unittest.main()

