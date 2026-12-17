import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import hash_password, login_rate_limiter
from app.main import app
from app.models.category import Category
from app.models.user import User
from tests.test_auth_api import call_asgi, extract_cookie_value


class AdminAPITestCase(unittest.TestCase):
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

    def test_admin_endpoints_require_admin_and_csrf_origin(self) -> None:
        unauth_status, _, _ = call_asgi("GET", "/api/v1/admin/articles")
        self.assertEqual(unauth_status, 401)

        member_headers = self._login_headers("member@example.com", "MemberPass123!")
        forbidden_status, _, _ = call_asgi("GET", "/api/v1/admin/articles", headers=member_headers)
        self.assertEqual(forbidden_status, 403)

        admin_headers = self._login_headers("admin@example.com", "AdminPass123!")
        # Cookie without trusted Origin must fail CSRF check on POST
        csrf_fail, _, _ = call_asgi(
            "POST",
            "/api/v1/admin/categories",
            {"name": "Blocked Category"},
            headers=[admin_headers[0]],
        )
        self.assertEqual(csrf_fail, 403)

    def test_article_crud_draft_publish_and_featured_exclusivity(self) -> None:
        admin_headers = self._login_headers("admin@example.com", "AdminPass123!")

        # Create draft article -> hidden from public API
        s1, a1, _ = call_asgi(
            "POST",
            "/api/v1/admin/articles",
            {
                "title": "First Security Advisory",
                "excerpt": "Detailed summary of the first security advisory.",
                "content": "Full body content.",
                "category_id": 1,
                "status": "draft",
                "is_featured": True,
            },
            headers=admin_headers,
        )
        self.assertEqual(s1, 201)
        self.assertEqual(a1["status"], "draft")
        self.assertIsNone(a1["published_at"])

        pub_status, pub_list, _ = call_asgi("GET", "/api/v1/articles")
        self.assertEqual(pub_status, 200)
        self.assertEqual(pub_list["total"], 0)

        # Publish first article -> visible on public API
        s_pub, a1_pub, _ = call_asgi(
            "PATCH",
            f"/api/v1/admin/articles/{a1['id']}",
            {"status": "published"},
            headers=admin_headers,
        )
        self.assertEqual(s_pub, 200)
        self.assertIsNotNone(a1_pub["published_at"])

        _, pub_list2, _ = call_asgi("GET", "/api/v1/articles")
        self.assertEqual(pub_list2["total"], 1)

        # Duplicate slug rejected with 409
        dup_status, _, _ = call_asgi(
            "POST",
            "/api/v1/admin/articles",
            {
                "title": "First Security Advisory",
                "excerpt": "Duplicate slug should be rejected cleanly.",
                "category_id": 1,
            },
            headers=admin_headers,
        )
        self.assertEqual(dup_status, 409)

        # Create second article as featured -> unfeatures first article atomically
        s2, a2, _ = call_asgi(
            "POST",
            "/api/v1/admin/articles",
            {
                "title": "Second Featured Story",
                "excerpt": "Second story becomes the sole featured article.",
                "category_id": 1,
                "status": "published",
                "is_featured": True,
            },
            headers=admin_headers,
        )
        self.assertEqual(s2, 201)
        self.assertTrue(a2["is_featured"])

        _, a1_after, _ = call_asgi(
            "GET", f"/api/v1/admin/articles/{a1['id']}", headers=admin_headers
        )
        self.assertFalse(a1_after["is_featured"])

        # Unpublish first article -> hidden from public API
        call_asgi(
            "PATCH",
            f"/api/v1/admin/articles/{a1['id']}",
            {"status": "draft"},
            headers=admin_headers,
        )
        _, pub_list3, _ = call_asgi("GET", "/api/v1/articles")
        self.assertEqual(pub_list3["total"], 1)
        self.assertEqual(pub_list3["items"][0]["id"], a2["id"])

        # Delete both articles
        d1, _, _ = call_asgi(
            "DELETE", f"/api/v1/admin/articles/{a1['id']}", headers=admin_headers
        )
        d2, _, _ = call_asgi(
            "DELETE", f"/api/v1/admin/articles/{a2['id']}", headers=admin_headers
        )
        self.assertEqual((d1, d2), (204, 204))

    def test_category_crud_and_safe_deletion(self) -> None:
        admin_headers = self._login_headers("admin@example.com", "AdminPass123!")

        # Create category
        c_status, cat, _ = call_asgi(
            "POST",
            "/api/v1/admin/categories",
            {"name": "Cloud Security", "description": "Cloud posture & IAM"},
            headers=admin_headers,
        )
        self.assertEqual(c_status, 201)
        self.assertEqual(cat["slug"], "cloud-security")

        # Duplicate name/slug -> 409
        dup_cat, _, _ = call_asgi(
            "POST",
            "/api/v1/admin/categories",
            {"name": "Cloud Security"},
            headers=admin_headers,
        )
        self.assertEqual(dup_cat, 409)

        # Assign an article to the category
        _, art, _ = call_asgi(
            "POST",
            "/api/v1/admin/articles",
            {
                "title": "Cloud IAM Post",
                "excerpt": "Checking safe category deletion constraint.",
                "category_id": cat["id"],
            },
            headers=admin_headers,
        )

        # Deleting category with assigned article -> 409
        del_blocked, _, _ = call_asgi(
            "DELETE", f"/api/v1/admin/categories/{cat['id']}", headers=admin_headers
        )
        self.assertEqual(del_blocked, 409)

        # Remove article, then delete category -> 204
        call_asgi("DELETE", f"/api/v1/admin/articles/{art['id']}", headers=admin_headers)
        del_ok, _, _ = call_asgi(
            "DELETE", f"/api/v1/admin/categories/{cat['id']}", headers=admin_headers
        )
        self.assertEqual(del_ok, 204)


if __name__ == "__main__":
    unittest.main()

