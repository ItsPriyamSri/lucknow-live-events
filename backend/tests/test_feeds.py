from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.event import Event


async def test_events_json_feed_uses_public_schema(client: AsyncClient, db_session: AsyncSession):
    now = datetime.now(UTC)
    visible = Event(
        slug="public-feed-event",
        title="Public Feed Event",
        start_at=now + timedelta(days=2),
        published_at=now,
        canonical_url="https://example.org/public-feed-event",
        venue_name="Convention Center",
        topics_json=["Python", "AI"],
        audience_json=["students"],
        content_hash="secret-hash",
        last_seen_at=now,
    )
    unpublished = Event(
        slug="draft-feed-event",
        title="Draft Feed Event",
        start_at=now + timedelta(days=3),
        published_at=None,
        canonical_url="https://example.org/draft-feed-event",
    )
    cancelled = Event(
        slug="cancelled-feed-event",
        title="Cancelled Feed Event",
        start_at=now + timedelta(days=4),
        published_at=now,
        is_cancelled=True,
        canonical_url="https://example.org/cancelled-feed-event",
    )
    db_session.add_all([visible, unpublished, cancelled])
    await db_session.commit()

    response = await client.get("/api/v1/feeds/events.json")
    assert response.status_code == 200
    items = response.json()
    assert [item["slug"] for item in items] == ["public-feed-event"]

    entry = items[0]
    assert entry["venue"] == "Convention Center"
    assert entry["topics"] == ["Python", "AI"]
    assert entry["audience"] == ["students"]
    assert entry["status"] == "upcoming"
    for internal_field in (
        "content_hash",
        "last_seen_at",
        "source_id",
        "search_vector",
        "venue_name",
        "topics_json",
        "audience_json",
    ):
        assert internal_field not in entry
