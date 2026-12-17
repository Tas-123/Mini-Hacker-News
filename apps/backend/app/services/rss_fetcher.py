from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import html
import ipaddress
import re
import socket
import urllib.error
import urllib.request
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

MAX_FEED_BYTES = 2 * 1024 * 1024  # 2 MB cap
REQUEST_TIMEOUT_SECONDS = 10
MAX_ENTRIES_PER_FEED = 50
MAX_REDIRECTS = 3
MAX_SUMMARY_LENGTH = 320

TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")


class SSRFValidationError(ValueError):
    """Raised when a URL fails scheme, hostname, or public-IP validation."""


class FeedFetchError(RuntimeError):
    """Raised when an external feed cannot be fetched or parsed safely."""


@dataclass
class ParsedFeedEntry:
    guid: str
    title: str
    link: str
    summary: str | None
    published_at: datetime | None


@dataclass
class FetchedFeed:
    not_modified: bool
    entries: list[ParsedFeedEntry]
    etag: str | None
    last_modified: str | None


def validate_public_http_url(raw_url: str) -> str:
    """Validate HTTP/HTTPS URL and ensure DNS resolves strictly to public IPs."""
    url = raw_url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or not parsed.hostname:
        raise SSRFValidationError("URL must use http or https with a valid hostname.")

    hostname = parsed.hostname.strip().lower()
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".local"):
        raise SSRFValidationError("Localhost and local network hostnames are not allowed.")

    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    # Check literal IP addresses directly first
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if not ip_obj.is_global:
            raise SSRFValidationError("Non-public IP addresses are not allowed.")
        return url
    except ValueError:
        pass

    try:
        addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise SSRFValidationError("Unable to resolve feed hostname.") from exc

    if not addr_info:
        raise SSRFValidationError("Unable to resolve feed hostname.")

    for entry in addr_info:
        sockaddr = entry[4]
        ip_str = sockaddr[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError as exc:
            raise SSRFValidationError("Invalid resolved IP address.") from exc
        if not ip_obj.is_global:
            raise SSRFValidationError("Feed hostname resolves to a non-public IP address.")

    return url


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Validate every redirect hop against SSRF rules and cap redirect count."""

    max_redirections = MAX_REDIRECTS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_http_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _strip_html_excerpt(raw_text: str | None) -> str | None:
    if not raw_text:
        return None
    unescaped = html.unescape(raw_text)
    plain = TAG_RE.sub(" ", unescaped)
    normalized = WHITESPACE_RE.sub(" ", plain).strip()
    if not normalized:
        return None
    if len(normalized) > MAX_SUMMARY_LENGTH:
        return normalized[: MAX_SUMMARY_LENGTH - 3].rstrip() + "..."
    return normalized


def _parse_datetime(raw_value: str | None) -> datetime | None:
    if not raw_value or not raw_value.strip():
        return None
    text = raw_value.strip()
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        pass

    try:
        iso_text = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(iso_text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def _normalize_link(raw_link: str | None) -> str | None:
    if not raw_link:
        return None
    link = raw_link.strip()
    parsed = urlparse(link)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return link[:500]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(element: ET.Element, *names: str) -> str | None:
    wanted = {name.lower() for name in names}
    for child in element:
        if _local_name(child.tag) in wanted and child.text:
            text = child.text.strip()
            if text:
                return text
    return None


def parse_feed_xml(xml_bytes: bytes) -> list[ParsedFeedEntry]:
    """Parse RSS 2.0 or Atom XML bytes into bounded, plain-text excerpt entries."""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise FeedFetchError("Feed returned malformed XML.") from exc

    root_name = _local_name(root.tag)
    entries: list[ParsedFeedEntry] = []

    if root_name == "rss" or root_name == "rdf":
        channel = next((c for c in root if _local_name(c.tag) == "channel"), root)
        raw_items = [c for c in channel if _local_name(c.tag) == "item"]
        for item in raw_items[:MAX_ENTRIES_PER_FEED]:
            title = _strip_html_excerpt(_child_text(item, "title"))
            link = _normalize_link(_child_text(item, "link"))
            if not title or not link:
                continue
            guid = (_child_text(item, "guid") or link)[:500]
            summary = _strip_html_excerpt(_child_text(item, "description", "summary"))
            published_at = _parse_datetime(_child_text(item, "pubDate", "date"))
            entries.append(
                ParsedFeedEntry(
                    guid=guid,
                    title=title[:500],
                    link=link,
                    summary=summary,
                    published_at=published_at,
                )
            )
        return entries

    if root_name == "feed":
        raw_entries = [c for c in root if _local_name(c.tag) == "entry"]
        for entry in raw_entries[:MAX_ENTRIES_PER_FEED]:
            title = _strip_html_excerpt(_child_text(entry, "title"))
            link = None
            for child in entry:
                if _local_name(child.tag) == "link":
                    rel = (child.attrib.get("rel") or "alternate").lower()
                    href = _normalize_link(child.attrib.get("href"))
                    if href and rel in {"alternate", ""}:
                        link = href
                        break
                    if href and link is None:
                        link = href
            if not title or not link:
                continue
            guid = (_child_text(entry, "id") or link)[:500]
            summary = _strip_html_excerpt(_child_text(entry, "summary", "content"))
            published_at = _parse_datetime(_child_text(entry, "published", "updated"))
            entries.append(
                ParsedFeedEntry(
                    guid=guid,
                    title=title[:500],
                    link=link,
                    summary=summary,
                    published_at=published_at,
                )
            )
        return entries

    raise FeedFetchError("Unsupported feed format (expected RSS 2.0 or Atom).")


def fetch_and_parse_feed(
    feed_url: str,
    etag: str | None = None,
    last_modified: str | None = None,
) -> FetchedFeed:
    """Safely fetch and parse an external RSS/Atom feed with SSRF and size guards."""
    validated_url = validate_public_http_url(feed_url)

    headers = {
        "User-Agent": "MiniHackerNews-RSS/1.0",
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml",
    }
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified

    request = urllib.request.Request(validated_url, headers=headers, method="GET")
    opener = urllib.request.build_opener(SafeRedirectHandler())

    try:
        with opener.open(request, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
            raw = resp.read(MAX_FEED_BYTES + 1)
            if len(raw) > MAX_FEED_BYTES:
                raise FeedFetchError("Feed response exceeded maximum allowed size.")
            new_etag = resp.headers.get("ETag")
            new_last_modified = resp.headers.get("Last-Modified")
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return FetchedFeed(
                not_modified=True,
                entries=[],
                etag=etag,
                last_modified=last_modified,
            )
        raise FeedFetchError(f"Feed server returned HTTP {exc.code}.") from exc
    except SSRFValidationError:
        raise
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FeedFetchError("Unable to reach feed URL.") from exc

    entries = parse_feed_xml(raw)
    return FetchedFeed(
        not_modified=False,
        entries=entries,
        etag=new_etag,
        last_modified=new_last_modified,
    )

