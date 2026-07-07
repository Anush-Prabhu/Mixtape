"""
tests/test_feed.py — Mixtape

Regression tests for Friends Listening Now feed logic (Issue #2).
"""

import pytest
from datetime import datetime, timedelta, timezone
from app import create_app, db
from models import User, Song, ListeningEvent, friendships
from services.feed_service import get_friends_listening_now, RECENT_THRESHOLD


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def seed_feed(app):
    """Create a viewer, friend, song, and listening events inside/outside the recency window."""
    with app.app_context():
        viewer = User(username="viewer", email="viewer@example.com")
        friend = User(username="friend", email="friend@example.com")
        db.session.add_all([viewer, friend])
        db.session.flush()

        db.session.execute(
            friendships.insert().values(user_id=viewer.id, friend_id=friend.id)
        )
        db.session.execute(
            friendships.insert().values(user_id=friend.id, friend_id=viewer.id)
        )

        song_recent = Song(title="Recent Track", artist="Artist A", shared_by=viewer.id)
        song_stale = Song(title="Stale Track", artist="Artist B", shared_by=viewer.id)
        db.session.add_all([song_recent, song_stale])
        db.session.flush()

        now = datetime.now(timezone.utc)
        db.session.add_all([
            ListeningEvent(
                user_id=friend.id,
                song_id=song_recent.id,
                listened_at=now - timedelta(minutes=20),
            ),
            ListeningEvent(
                user_id=friend.id,
                song_id=song_stale.id,
                listened_at=now - RECENT_THRESHOLD - timedelta(hours=1),
            ),
        ])
        db.session.commit()

        yield {
            "viewer": viewer,
            "friend": friend,
            "song_recent": song_recent,
            "song_stale": song_stale,
        }


def test_listening_now_excludes_stale_events(app, seed_feed):
    """
    Regression: Issue #2 — Friends Listening Now should not include
    friends who only listened outside the recent threshold.
    """
    with app.app_context():
        viewer_id = seed_feed["viewer"].id
        feed = get_friends_listening_now(viewer_id)

        assert len(feed) == 1
        assert feed[0]["song"]["title"] == "Recent Track"


def test_listening_now_includes_recent_events(app, seed_feed):
    """A friend who listened within the recency window should appear."""
    with app.app_context():
        viewer_id = seed_feed["viewer"].id
        friend_usernames = [entry["friend"]["username"] for entry in get_friends_listening_now(viewer_id)]

        assert friend_usernames == ["friend"]
