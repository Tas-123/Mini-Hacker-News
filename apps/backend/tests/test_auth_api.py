from datetime import datetime, timedelta, timezone
import json
import unittest

import anyio
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, settings
from app.core.database import Base, get_db
from app.core.security import hash_password, login_rate_limiter
from app.main import app
from app.models.user import User


def call_asgi(
    method: str,
    path: str,
    body: dict | None = None,
    headers: list[tuple[bytes, bytes]] | None = None,
    client_host: str = "127.0.0.1",
    suppress_origin: bool = False,
) -> tuple[int, dict, list[tuple[str, str]]]:
    """Invoke the FastAPI ASGI app in-process and return (status, json, headers)."""
    raw_body = json.dumps(body).encode("utf-8") if body is not None else b""
    req_headers: list[tuple[bytes, bytes]] = [(b"host", b"testserver")]
    if body is not None:
        req_headers.append((b"content-type", b"application/json"))
    # Login now requires a trusted Origin; send one by default for login calls
    # unless the caller supplies its own or explicitly suppresses it.
    has_origin = bool(headers) and any(k.lower() == b"origin" for k, _ in headers)
    if (
        method == "POST"
        and path == "/api/v1/auth/login"
        and not suppress_origin
        and not has_origin
    ):
        req_headers.append((b"origin", b"http://localhost:5173"))
    if headers:
        req_headers.extend(headers)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": b"",
        "headers": req_headers,
        "client": (client_host, 50000),
        "server": ("testserver", 80),
    }

    async def _run() -> tuple[int, dict, list[tuple[str, str]]]:
        status_code = 500
        resp_headers: list[tuple[str, str]] = []
        chunks: list[bytes] = []
        sent = False

        async def receive() -> dict:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": raw_body, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message: dict) -> None:
            nonlocal status_code, resp_headers
            if message["type"] == "http.response.start":
                status_code = message["status"]
                resp_headers = [
                    (k.decode("latin-1").lower(), v.decode("latin-1"))
                    for k, v in message.get("headers", [])
                ]
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        await app(scope, receive, send)
        decoded = b"".join(chunks).decode("utf-8")
        return status_code, (json.loads(decoded) if decoded else {}), resp_headers

    return anyio.run(_run)


def extract_cookie_value(headers: list[tuple[str, str]], cookie_name: str) -> str | None:
    for name, value in headers:
        if name == "set-cookie" and value.startswith(f"{cookie_name}="):
            return value.split(";", 1)[0].split("=", 1)[1]
    return None


class AuthAPITestCase(unittest.TestCase):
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
        cls._seed_users()

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    def setUp(self) -> None:
        login_rate_limiter.reset("127.0.0.1")
        login_rate_limiter.reset("10.0.0.99")

    @classmethod
    def _seed_users(cls) -> None:
        db = cls.TestingSessionLocal()
        try:
            admin = User(
                email="admin@example.com",
                username="adminuser",
                hashed_password=hash_password("StrongAdminPass123!"),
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
            inactive = User(
                email="disabled@example.com",
                username="disableduser",
                hashed_password=hash_password("DisabledPass123!"),
                role="admin",
                is_active=False,
            )
            db.add_all([admin, member, inactive])
            db.commit()
        finally:
            db.close()

    def test_production_rejects_weak_secret_key(self) -> None:
        with self.assertRaises(ValueError):
            Settings(
                APP_ENV="production",
                DATABASE_URL="sqlite:///:memory:",
                SECRET_KEY="dev-only-short-secret",
            )

        prod = Settings(
            APP_ENV="production",
            DATABASE_URL="sqlite:///:memory:",
            SECRET_KEY="a" * 40,
        )
        self.assertTrue(prod.cookie_secure)

    def test_admin_login_sets_httponly_cookie_and_verifies_session(self) -> None:
        status, data, headers = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "admin@example.com", "password": "StrongAdminPass123!"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["user"]["role"], "admin")
        self.assertNotIn("hashed_password", data["user"])

        set_cookies = [v for k, v in headers if k == "set-cookie"]
        self.assertTrue(any("HttpOnly" in c and "Path=/api" in c for c in set_cookies))
        token = extract_cookie_value(headers, settings.AUTH_COOKIE_NAME)
        self.assertIsNotNone(token)

        me_status, me_data, _ = call_asgi(
            "GET",
            "/api/v1/auth/me",
            headers=[(b"cookie", f"{settings.AUTH_COOKIE_NAME}={token}".encode("utf-8"))],
        )
        self.assertEqual(me_status, 200)
        self.assertEqual(me_data["username"], "adminuser")

        admin_status, _, _ = call_asgi(
            "GET",
            "/api/v1/auth/admin-check",
            headers=[(b"cookie", f"{settings.AUTH_COOKIE_NAME}={token}".encode("utf-8"))],
        )
        self.assertEqual(admin_status, 200)

    def test_invalid_credentials_and_inactive_user_return_generic_401(self) -> None:
        s1, d1, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "nobody@example.com", "password": "wrong"},
        )
        s2, d2, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "admin@example.com", "password": "wrong"},
        )
        s3, d3, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "disabled@example.com", "password": "DisabledPass123!"},
        )
        self.assertEqual((s1, s2, s3), (401, 401, 401))
        self.assertEqual(d1["detail"], "Invalid credentials")
        self.assertEqual(d2["detail"], "Invalid credentials")
        self.assertEqual(d3["detail"], "Invalid credentials")

    def test_non_admin_user_forbidden_from_admin_check(self) -> None:
        _, _, headers = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "member@example.com", "password": "MemberPass123!"},
        )
        token = extract_cookie_value(headers, settings.AUTH_COOKIE_NAME)
        status, data, _ = call_asgi(
            "GET",
            "/api/v1/auth/admin-check",
            headers=[(b"cookie", f"{settings.AUTH_COOKIE_NAME}={token}".encode("utf-8"))],
        )
        self.assertEqual(status, 403)
        self.assertEqual(data["detail"], "Admin privileges required")

    def test_expired_and_missing_tokens_return_401(self) -> None:
        unauth_status, _, _ = call_asgi("GET", "/api/v1/auth/me")
        self.assertEqual(unauth_status, 401)

        expired = jwt.encode(
            {
                "sub": "1",
                "role": "admin",
                "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
            },
            settings.SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        exp_status, _, _ = call_asgi(
            "GET",
            "/api/v1/auth/me",
            headers=[(b"cookie", f"{settings.AUTH_COOKIE_NAME}={expired}".encode("utf-8"))],
        )
        self.assertEqual(exp_status, 401)

    def test_login_rate_limiting(self) -> None:
        for _ in range(5):
            s, _, _ = call_asgi(
                "POST",
                "/api/v1/auth/login",
                {"identifier": "admin@example.com", "password": "bad"},
                client_host="10.0.0.99",
            )
            self.assertEqual(s, 401)

        blocked_status, blocked_data, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "admin@example.com", "password": "StrongAdminPass123!"},
            client_host="10.0.0.99",
        )
        self.assertEqual(blocked_status, 429)
        self.assertIn("Too many login attempts", blocked_data["detail"])

    def test_logout_csrf_origin_protection_and_cookie_clearing(self) -> None:
        _, _, headers = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "admin@example.com", "password": "StrongAdminPass123!"},
        )
        token = extract_cookie_value(headers, settings.AUTH_COOKIE_NAME)
        cookie_header = (b"cookie", f"{settings.AUTH_COOKIE_NAME}={token}".encode("utf-8"))

        # Missing Origin with cookie -> 403
        missing_origin, _, _ = call_asgi("POST", "/api/v1/auth/logout", headers=[cookie_header])
        self.assertEqual(missing_origin, 403)

        # Untrusted Origin with cookie -> 403
        bad_origin, _, _ = call_asgi(
            "POST",
            "/api/v1/auth/logout",
            headers=[cookie_header, (b"origin", b"https://evil.example")],
        )
        self.assertEqual(bad_origin, 403)

        # Trusted Origin -> 200 and cookie cleared
        ok_status, _, ok_headers = call_asgi(
            "POST",
            "/api/v1/auth/logout",
            headers=[cookie_header, (b"origin", b"http://localhost:5173")],
        )
        self.assertEqual(ok_status, 200)
        cleared = [v for k, v in ok_headers if k == "set-cookie" and settings.AUTH_COOKIE_NAME in v]
        self.assertTrue(any("Max-Age=0" in c and "Path=/api" in c for c in cleared))


class LoginCSRFAndProxyTestCase(unittest.TestCase):
    """Phase 10C: login origin enforcement, trusted-proxy IP keying, docs/CORS gating."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.TestingSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=cls.engine
        )
        Base.metadata.create_all(bind=cls.engine)

        def override_get_db():
            db = cls.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        db = cls.TestingSessionLocal()
        try:
            db.add(
                User(
                    email="csrf@example.com",
                    username="csrfuser",
                    hashed_password=hash_password("CsrfPass123!"),
                    role="admin",
                    is_active=True,
                )
            )
            db.commit()
        finally:
            db.close()

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    def setUp(self) -> None:
        for key in ("127.0.0.1", "10.0.0.5", "203.0.113.7", "198.51.100.9"):
            login_rate_limiter.reset(key)

    def _login(self, **kwargs):
        return call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "csrf@example.com", "password": "CsrfPass123!"},
            **kwargs,
        )

    def test_login_missing_origin_rejected(self) -> None:
        status, data, _ = self._login(suppress_origin=True)
        self.assertEqual(status, 403)
        self.assertIn("origin", data["detail"].lower())

    def test_login_untrusted_origin_rejected(self) -> None:
        status, _, _ = self._login(
            headers=[(b"origin", b"https://evil.example")]
        )
        self.assertEqual(status, 403)

    def test_login_trusted_origin_allowed(self) -> None:
        status, _, _ = self._login()
        self.assertEqual(status, 200)

    def test_forwarded_ip_used_only_from_private_peer(self) -> None:
        # Private (nginx-like) peer + X-Real-IP -> keyed on forwarded IP
        for _ in range(5):
            s, _, _ = call_asgi(
                "POST",
                "/api/v1/auth/login",
                {"identifier": "csrf@example.com", "password": "bad"},
                client_host="10.0.0.5",
                headers=[(b"x-real-ip", b"203.0.113.7"), (b"origin", b"http://localhost:5173")],
            )
            self.assertEqual(s, 401)
        blocked, blocked_data, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "csrf@example.com", "password": "bad"},
            client_host="10.0.0.5",
            headers=[(b"x-real-ip", b"203.0.113.7"), (b"origin", b"http://localhost:5173")],
        )
        self.assertEqual(blocked, 429)
        # Different forwarded IP from same peer is NOT limited
        other, _, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "csrf@example.com", "password": "bad"},
            client_host="10.0.0.5",
            headers=[(b"x-real-ip", b"198.51.100.9"), (b"origin", b"http://localhost:5173")],
        )
        self.assertEqual(other, 401)

    def test_loopback_peer_cannot_spoof_forwarded_ip(self) -> None:
        # Direct/dev request: X-Real-IP must be ignored, keyed on 127.0.0.1
        for _ in range(5):
            s, _, _ = call_asgi(
                "POST",
                "/api/v1/auth/login",
                {"identifier": "csrf@example.com", "password": "bad"},
                client_host="127.0.0.1",
                headers=[(b"x-real-ip", b"203.0.113.7"), (b"origin", b"http://localhost:5173")],
            )
            self.assertEqual(s, 401)
        blocked, _, _ = call_asgi(
            "POST",
            "/api/v1/auth/login",
            {"identifier": "csrf@example.com", "password": "bad"},
            client_host="127.0.0.1",
            headers=[(b"x-real-ip", b"198.51.100.9"), (b"origin", b"http://localhost:5173")],
        )
        self.assertEqual(blocked, 429)

    def test_api_docs_disabled_in_production(self) -> None:
        from app.main import api_docs_kwargs

        original_env = settings.APP_ENV
        try:
            object.__setattr__(settings, "APP_ENV", "production")
            kwargs = api_docs_kwargs()
            self.assertIsNone(kwargs["docs_url"])
            self.assertIsNone(kwargs["openapi_url"])
        finally:
            object.__setattr__(settings, "APP_ENV", original_env)
        self.assertEqual(api_docs_kwargs()["docs_url"], "/docs")

    def test_production_cors_drops_loopback_origins(self) -> None:
        prod = Settings(
            APP_ENV="production",
            DATABASE_URL="sqlite:///:memory:",
            SECRET_KEY="a" * 40,
            CORS_ORIGINS="https://example.com,http://localhost:5173,http://127.0.0.1:8080",
        )
        self.assertEqual(prod.cors_origins_list, ["https://example.com"])


if __name__ == "__main__":
    unittest.main()

