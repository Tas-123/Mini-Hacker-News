from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.article import Article
    from app.models.rss_source import RSSSource


class RSSItem(Base):
    __tablename__ = "rss_items"
    __table_args__ = (
        UniqueConstraint("rss_source_id", "guid", name="uq_rss_items_source_guid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    rss_source_id: Mapped[int] = mapped_column(
        ForeignKey("rss_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    guid: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    link: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    article_id: Mapped[int | None] = mapped_column(
        ForeignKey("articles.id", ondelete="SET NULL"), nullable=True
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    rss_source: Mapped["RSSSource"] = relationship(back_populates="items")
    article: Mapped["Article | None"] = relationship(back_populates="rss_items")

