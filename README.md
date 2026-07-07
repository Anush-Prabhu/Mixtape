# Mixtape

A social music app where friends share songs, build collaborative playlists, and track listening stats.

**Project 5: Mixtape Bug Hunt** — all 5 bugs fixed on branch `bugfix/mixtape`.

📖 **Full documentation:** [DOCUMENTATION.md](DOCUMENTATION.md)  
📋 **Submission (RCA, AI usage):** [submission.md](submission.md)

---

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed_data.py
git checkout bugfix/mixtape
$env:FLASK_APP="app:create_app"
flask run --port 5000
```

Open **http://127.0.0.1:5000/** for the demo UI.

```powershell
pytest tests/ -v   # 17 tests, all passing
```

---

## App Structure

```
ai201-project5-mixtape-starter/
├── app.py                      # Flask app factory and DB setup
├── models.py                   # SQLAlchemy models for all entities
├── routes/
│   ├── songs.py                # Song sharing, search, and rating routes
│   ├── playlists.py            # Playlist creation and song management
│   ├── users.py                # User profiles, streaks, notifications
│   └── feed.py                 # Friends listening now, activity feed
├── services/
│   ├── streak_service.py       # Listening streak logic
│   ├── feed_service.py         # Friends listening now feed logic
│   ├── search_service.py       # Song search logic
│   ├── notification_service.py # Notification creation and retrieval
│   └── playlist_service.py     # Playlist retrieval logic
├── tests/
│   ├── test_streaks.py
│   ├── test_feed.py
│   ├── test_search.py
│   ├── test_notifications.py
│   └── test_playlists.py
├── templates/index.html        # Demo web UI
├── DOCUMENTATION.md            # Full project docs
├── submission.md               # Grading submission
├── seed_data.py                # Populates DB with test data
└── requirements.txt
```

The bugs live in the `services/` layer. The routes call services — if something is broken in an endpoint, trace it back to the service it calls.

---

## Setup

```bash
pip install -r requirements.txt
```

Seed the database with test data:

```bash
python seed_data.py
```

Run the app:

```bash
python app.py
```

Run tests:

```bash
pytest tests/
```

---

## The Five Issues (All Fixed)

| # | Title | Service | Status |
|---|-------|---------|--------|
| 1 | My listening streak keeps resetting | `streak_service.py` | ✅ Fixed |
| 2 | Friends Listening Now shows people from yesterday | `feed_service.py` | ✅ Fixed |
| 3 | The same song keeps showing up twice in search | `search_service.py` | ✅ Fixed |
| 4 | Notified on playlist add but not on rating | `notification_service.py` | ✅ Fixed |
| 5 | The last song in a playlist never shows up | `playlist_service.py` | ✅ Fixed |

See [DOCUMENTATION.md](DOCUMENTATION.md) for root causes, fixes, regression tests, and demo steps.

---

## How to Read the Code

Start with `models.py` to understand the data model. Then trace a feature through from its route to its service. For example:

- A user rates a song → `POST /songs/<song_id>/rate` → `routes/songs.py` → `notification_service.rate_song()`
- A user views a playlist → `GET /playlists/<id>/songs` → `routes/playlists.py` → `playlist_service.get_playlist_songs()`

Understanding the full call chain is part of the exercise — don't skip to the service file directly.

---

## Submission

Branch: `bugfix/mixtape` — each bug fix is its own commit with conventional format:

```
fix: correct Sunday boundary condition in streak reset logic
```

See [submission.md](submission.md) and [DOCUMENTATION.md](DOCUMENTATION.md) for full details.
