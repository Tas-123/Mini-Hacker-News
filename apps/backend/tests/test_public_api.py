from datetime import datetime, timedelta, timezone
import json
import unittest
from urllib.parse import urlencode

import anyio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.article import Article
from app.models.category import Category


def call_asgi(method: str, path: str, query: dict[str, str | int] | None = None) -> tuple[int, dict]:
    """Invoke the FastAPI ASGI app in-process without external HTTP test deps."""
    query_string = urlencode(query or {}).encode("utf-8")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": query_string,
        "headers": [(b"host", b"testserver")],
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }

    async def _run() -> tuple[int, dict]:
        status_code = 500
        body_chunks: list[bytes] = []

        async def receive() -> dict:
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message: dict) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            elif message["type"] == "http.response.body":
                body_chunks.append(message.get("body", b""))

        await app(scope, receive, send)
        raw_body = b"".join(body_chunks).decode("utf-8")
        return status_code, json.loads(raw_body) if raw_body else {}

    return anyio.run(_run)


class PublicAPITestCase(unittest.TestCase):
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
        cls._seed_test_data()

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    @classmethod
    def _seed_test_data(cls) -> None:
        db = cls.TestingSessionLocal()
        try:
            now = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)
            vuln = Category(name="Vulnerabilities", slug="vulnerabilities")
            malware = Category(name="Malware", slug="malware")
            empty_cat = Category(name="Research", slug="research")
            db.add_all([vuln, malware, empty_cat])
            db.flush()

            articles = [
                Article(
                    title="Newest Critical Flaw",
                    slug="newest-critical-flaw",
                    excerpt="Remote code execution in enterprise gateway.",
                    content="Full technical advisory.",
                    category_id=vuln.id,
                    source="Security Desk",
                    author="Editorial",
                    read_time="5 min read",
                    icon="⚠",
                    theme="purple",
                    is_featured=True,
                    status="published",
                    published_at=now - timedelta(minutes=10),
                ),
                Article(
                    title="Banking Trojan Campaign",
                    slug="banking-trojan-campaign",
                    excerpt="Phishing lure delivers new loader.",
                    category_id=malware.id,
                    source="Threat Intel",
                    author="Desk",
                    read_time="4 min read",
                    icon="⌘",
                    theme="orange",
                    is_featured=False,
                    status="published",
                    published_at=now - timedelta(minutes=30),
                ),
                Article(
                    title="Cloud IAM Misconfiguration",
                    slug="cloud-iam-misconfiguration",
                    excerpt="Over-privileged roles expose storage.",
                    category_id=vuln.id,
                    source="Cloud Desk",
                    author="Editorial",
                    read_time="6 min read",
                    icon="☁",
                    theme="blue",
                    is_featured=False,
                    status="published",
                    published_at=now - timedelta(minutes=60),
                ),
                Article(
                    title="Unpublished Draft Story",
                    slug="unpublished-draft-story",
                    excerpt="Draft phishing analysis not ready for release.",
                    category_id=malware.id,
                    source="Internal",
                    author="Draft Author",
                    read_time="3 min read",
                    icon="◈",
                    theme="green",
                    is_featured=False,
                    status="draft",
                    published_at=None,
                ),
            ]
            db.add_all(articles)
            db.commit()
        finally:
            db.close()

    def test_article_listing_orders_newest_first_and_excludes_drafts(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["page_size"], 4)
        self.assertEqual(data["total_pages"], 1)
        self.assertEqual(
            [item["slug"] for item in data["items"]],
            ["newest-critical-flaw", "banking-trojan-campaign", "cloud-iam-misconfiguration"],
        )
        self.assertIsNotNone(data["featured"])
        self.assertEqual(data["featured"]["slug"], "newest-critical-flaw")

    def test_article_pagination(self) -> None:
        status, page1 = call_asgi("GET", "/api/v1/articles", {"page": 1, "page_size": 2})
        self.assertEqual(status, 200)
        self.assertEqual(page1["total"], 3)
        self.assertEqual(page1["total_pages"], 2)
        self.assertEqual(len(page1["items"]), 2)

        status, page2 = call_asgi("GET", "/api/v1/articles", {"page": 2, "page_size": 2})
        self.assertEqual(status, 200)
        self.assertEqual(len(page2["items"]), 1)
        self.assertEqual(page2["items"][0]["slug"], "cloud-iam-misconfiguration")
        self.assertIsNone(page2["featured"])

    def test_article_category_filtering(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles", {"category": "vulnerabilities"})
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 2)
        self.assertTrue(all(item["category"]["slug"] == "vulnerabilities" for item in data["items"]))

    def test_article_search_title_and_excerpt_and_excludes_drafts(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles", {"q": "phishing"})
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["slug"], "banking-trojan-campaign")

        status, title_match = call_asgi("GET", "/api/v1/articles", {"q": "Trojan"})
        self.assertEqual(status, 200)
        self.assertEqual(title_match["total"], 1)

    def test_article_detail_and_draft_exclusion(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles/newest-critical-flaw")
        self.assertEqual(status, 200)
        self.assertEqual(data["title"], "Newest Critical Flaw")
        self.assertEqual(data["content"], "Full technical advisory.")
        self.assertEqual(data["category"]["slug"], "vulnerabilities")

        draft_status, _ = call_asgi("GET", "/api/v1/articles/unpublished-draft-story")
        self.assertEqual(draft_status, 404)

    def test_article_detail_nullable_content_and_nested_category(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles/banking-trojan-campaign")
        self.assertEqual(status, 200)
        self.assertIsNone(data["content"])
        self.assertEqual(data["excerpt"], "Phishing lure delivers new loader.")
        self.assertEqual(data["category"]["name"], "Malware")
        self.assertEqual(data["category"]["slug"], "malware")

    def test_article_search_empty_results(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles", {"q": "zzzz-no-such-term"})
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["items"], [])
        self.assertEqual(data["total_pages"], 1)

    def test_article_search_whitespace_query_ignored(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles", {"q": "   "})
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)

    def test_unknown_article_returns_404(self) -> None:
        status, data = call_asgi("GET", "/api/v1/articles/does-not-exist")
        self.assertEqual(status, 404)
        self.assertEqual(data["detail"], "Article not found")

    def test_category_listing_counts_published_only(self) -> None:
        status, data = call_asgi("GET", "/api/v1/categories")
        self.assertEqual(status, 200)
        self.assertEqual(data["total"], 3)
        counts = {item["slug"]: item["article_count"] for item in data["items"]}
        self.assertEqual(counts, {"vulnerabilities": 2, "malware": 1, "research": 0})

    def test_category_detail_and_unknown_category(self) -> None:
        status, data = call_asgi("GET", "/api/v1/categories/malware")
        self.assertEqual(status, 200)
        self.assertEqual(data["article_count"], 1)
        self.assertEqual([a["slug"] for a in data["articles"]], ["banking-trojan-campaign"])

        missing_status, missing = call_asgi("GET", "/api/v1/categories/unknown-slug")
        self.assertEqual(missing_status, 404)
        self.assertEqual(missing["detail"], "Category not found")


if __name__ == "__main__":
    unittest.main()

