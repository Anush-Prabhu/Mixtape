"""
tests/test_notifications.py — Mixtape

Regression tests for song-rating notifications (Issue #4).
"""

import pytest
from app import create_app, db
from models import User, Song, Notification
from services.notification_service import rate_song, get_notifications


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def seed_users_and_song(app):
    with app.app_context():
        sharer = User(username="sharer", email="sharer@example.com")
        rater = User(username="rater", email="rater@example.com")
        db.session.add_all([sharer, rater])
        db.session.flush()

        song = Song(title="Shared Song", artist="Test Artist", shared_by=sharer.id)
        db.session.add(song)
        db.session.commit()

        yield {"sharer": sharer, "rater": rater, "song": song}


def test_rate_song_notifies_sharer(app, seed_users_and_song):
    """
    Regression: Issue #4 — rating a friend's shared song should create
    a song_rated notification for the sharer.
    """
    with app.app_context():
        sharer_id = seed_users_and_song["sharer"].id
        rater_id = seed_users_and_song["rater"].id
        song_id = seed_users_and_song["song"].id

        rate_song(rater_id, song_id, 5)

        notifications = get_notifications(sharer_id)
        assert len(notifications) == 1
        assert notifications[0]["type"] == "song_rated"
        assert "rater rated your song 'Shared Song' 5/5" in notifications[0]["body"]


def test_rate_own_song_does_not_notify_self(app, seed_users_and_song):
    """Rating your own song should not create a notification."""
    with app.app_context():
        sharer_id = seed_users_and_song["sharer"].id
        song_id = seed_users_and_song["song"].id

        rate_song(sharer_id, song_id, 4)

        assert get_notifications(sharer_id) == []
        assert db.session.query(Notification).filter_by(user_id=sharer_id).count() == 0
