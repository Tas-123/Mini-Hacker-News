from datetime import datetime, timedelta, timezone
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.article import Article
from app.models.category import Category

SEED_CATEGORIES = [
    "Cyber Attacks",
    "Vulnerabilities",
    "Data Breaches",
    "Malware",
    "AI Security",
    "Research",
]

SEED_ARTICLES = [
    {
        "title": "Critical security vulnerability puts enterprise systems at risk",
        "excerpt": (
            "Security researchers have disclosed a serious vulnerability that could "
            "expose enterprise infrastructure to remote attacks."
        ),
        "category": "Vulnerabilities",
        "source": "Security Research Desk",
        "minutes_ago": 12,
        "read_time": "5 min read",
        "author": "Editorial Team",
        "icon": "⚠",
        "theme": "purple",
        "is_featured": True,
    },
    {
        "title": "New phishing campaign targets corporate email accounts",
        "excerpt": (
            "A sophisticated phishing campaign is using convincing email messages to "
            "target employees across multiple industries."
        ),
        "category": "Cyber Attacks",
        "source": "Threat Intelligence",
        "minutes_ago": 35,
        "read_time": "4 min read",
        "author": "News Desk",
        "icon": "🎯",
        "theme": "blue",
        "is_featured": False,
    },
    {
        "title": "Researchers uncover a new malware distribution technique",
        "excerpt": (
            "The latest research highlights how attackers are changing their delivery "
            "methods to evade traditional security controls."
        ),
        "category": "Malware",
        "source": "Malware Research",
        "minutes_ago": 60,
        "read_time": "6 min read",
        "author": "Research Team",
        "icon": "⌘",
        "theme": "orange",
        "is_featured": False,
    },
    {
        "title": "AI security: Researchers examine emerging attack surfaces",
        "excerpt": (
            "A new security analysis explores the risks introduced by AI-powered "
            "applications and connected services."
        ),
        "category": "AI Security",
        "source": "AI Security Lab",
        "minutes_ago": 120,
        "read_time": "7 min read",
        "author": "Editorial Team",
        "icon": "✳",
        "theme": "green",
        "is_featured": False,
    },
    {
        "title": "Large-scale data exposure raises privacy concerns",
        "excerpt": (
            "An investigation into exposed information highlights the importance of "
            "access controls and responsible data handling."
        ),
        "category": "Data Breaches",
        "source": "Security Monitor",
        "minutes_ago": 180,
        "read_time": "4 min read",
        "author": "News Desk",
        "icon": "◈",
        "theme": "pink",
        "is_featured": False,
    },
    {
        "title": "Security experts publish new defensive research",
        "excerpt": (
            "The research community shares practical findings that can help "
            "organizations strengthen their security posture."
        ),
        "category": "Research",
        "source": "Research Journal",
        "minutes_ago": 300,
        "read_time": "8 min read",
        "author": "Research Team",
        "icon": "⌕",
        "theme": "cyan",
        "is_featured": False,
    },
    {
        "title": "Organizations urged to review cloud security configurations",
        "excerpt": (
            "Security teams are encouraged to review permissions, credentials and "
            "exposed services across cloud environments."
        ),
        "category": "Vulnerabilities",
        "source": "Cloud Security Desk",
        "minutes_ago": 360,
        "read_time": "5 min read",
        "author": "Editorial Team",
        "icon": "☁",
        "theme": "blue",
        "is_featured": False,
    },
    {
        "title": "Cybersecurity teams share incident response guidance",
        "excerpt": (
            "New guidance focuses on preparation, detection and recovery during "
            "cybersecurity incidents."
        ),
        "category": "Research",
        "source": "Security Research Desk",
        "minutes_ago": 480,
        "read_time": "6 min read",
        "author": "News Desk",
        "icon": "⌁",
        "theme": "green",
        "is_featured": False,
    },
]


def slugify(value: str) -> str:
    """Match frontend slug generation for categories and articles."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def seed_database(db: Session) -> dict[str, int]:
    """Insert initial categories and articles idempotently."""
    now = datetime.now(timezone.utc)
    categories_created = 0
    articles_created = 0

    category_map: dict[str, Category] = {}
    for name in SEED_CATEGORIES:
        slug = slugify(name)
        existing = db.scalar(select(Category).where(Category.slug == slug))
        if existing is None:
            existing = Category(name=name, slug=slug)
            db.add(existing)
            db.flush()
            categories_created += 1
        category_map[name] = existing

    for item in SEED_ARTICLES:
        slug = slugify(item["title"])
        existing_article = db.scalar(select(Article).where(Article.slug == slug))
        if existing_article is None:
            category = category_map[item["category"]]
            article = Article(
                title=item["title"],
                slug=slug,
                excerpt=item["excerpt"],
                category_id=category.id,
                source=item["source"],
                author=item["author"],
                read_time=item["read_time"],
                icon=item["icon"],
                theme=item["theme"],
                is_featured=item["is_featured"],
                status="published",
                published_at=now - timedelta(minutes=item["minutes_ago"]),
            )
            db.add(article)
            articles_created += 1

    db.commit()
    return {
        "categories_created": categories_created,
        "articles_created": articles_created,
    }


def main() -> None:
    db = SessionLocal()
    try:
        result = seed_database(db)
        print(
            f"Seed complete: categories_created={result['categories_created']}, "
            f"articles_created={result['articles_created']}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()

