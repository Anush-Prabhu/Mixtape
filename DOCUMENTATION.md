# Mixtape — Project Documentation

Complete documentation for **Project 5: Mixtape Bug Hunt** (CodePath AI201).

| Item | Value |
|------|-------|
| **Repository** | `ai201-project5-mixtape-starter-test` |
| **GitHub** | https://github.com/codepath/ai201-project5-mixtape-starter-test |
| **Branch** | `bugfix/mixtape` |
| **Local path** | `E:\AI201\w5\mixtape` |

---

## Table of Contents

1. [Overview](#overview)
2. [Setup & Running](#setup--running)
3. [Architecture](#architecture)
4. [The Five Bugs (Fixed)](#the-five-bugs-fixed)
5. [Regression Tests](#regression-tests)
6. [API Reference](#api-reference)
7. [Demo Guide](#demo-guide)
8. [Submission Checklist](#submission-checklist)
9. [Related Files](#related-files)

---

## Overview

Mixtape is a social music app where users share songs, build collaborative playlists, track listening streaks, and receive notifications when friends interact with their music.

This project required finding, fixing, and documenting bugs in the `services/` layer. **All 5 bugs have been fixed**, each in its own commit on `bugfix/mixtape`, with regression test coverage for every bug.

### What was delivered

- 5 bug fixes (separate commits)
- 17 passing regression tests
- `submission.md` — RCA, codebase map, AI usage
- Web demo UI at `http://127.0.0.1:5000/`

---

## Setup & Running

### Prerequisites

- Python 3.10+
- Git

### Install

```powershell
cd E:\AI201\w5\mixtape
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed_data.py
git checkout bugfix/mixtape
```

### Run the app

**Recommended** (per project brief):

```powershell
$env:FLASK_APP="app:create_app"
flask run --port 5000 --host 127.0.0.1
```

Then open: **http://127.0.0.1:5000/**

> Use `127.0.0.1` instead of `localhost` on Windows if requests hang.

**Do not** use `python app.py` for development — it can cause SQLAlchemy double-import issues. Use `flask run` with `FLASK_APP=app:create_app`.

### Run tests

```powershell
pytest tests/ -v
```

Expected: **17 passed**

### View fix history

```powershell
git log --oneline bugfix/mixtape
```

---

## Architecture

```
Client (browser / API)
        │
        ▼
   routes/          ← HTTP: parse request, return JSON
        │
        ▼
   services/        ← Business logic (bugs were here)
        │
        ▼
   models.py + SQLite
```

### Key principle

Routes are thin wrappers. If an endpoint is broken, trace from the route to the service it calls.

### Example call chains

| User action | Route | Service |
|-------------|-------|---------|
| Rate a song | `POST /songs/<id>/rate` | `notification_service.rate_song()` |
| Search songs | `GET /songs/search?q=...` | `search_service.search_songs()` |
| Friends listening now | `GET /feed/<user_id>/listening-now` | `feed_service.get_friends_listening_now()` |
| View playlist | `GET /playlists/<id>/songs` | `playlist_service.get_playlist_songs()` |
| Record listen | `POST /songs/<id>/listen` | `streak_service.record_listening_event()` |

### Project structure

```
mixtape/
├── app.py
├── models.py
├── seed_data.py
├── submission.md          # Grading submission doc
├── DOCUMENTATION.md       # This file
├── routes/
│   ├── songs.py
│   ├── playlists.py
│   ├── users.py
│   ├── feed.py
│   └── demo.py            # Web UI + bootstrap endpoint
├── services/
│   ├── streak_service.py
│   ├── feed_service.py
│   ├── search_service.py
│   ├── notification_service.py
│   └── playlist_service.py
├── templates/
│   └── index.html         # Demo web UI
└── tests/
    ├── test_streaks.py
    ├── test_feed.py
    ├── test_search.py
    ├── test_notifications.py
    └── test_playlists.py
```

---

## The Five Bugs (Fixed)

### Issue #1 — Listening streak resets on Sunday

| | |
|---|---|
| **Service** | `services/streak_service.py` |
| **Symptom** | Streak resets instead of incrementing when listening on Sunday after Saturday |
| **Root cause** | `elif days_since_last == 1 and today.weekday() != 6` — Sunday (`weekday() == 6`) fell through to the reset branch |
| **Fix** | Removed the erroneous Sunday check; consecutive days always increment |
| **Commit** | `fix: remove erroneous Sunday check that reset streak on consecutive days` |

---

### Issue #2 — Friends Listening Now shows people from yesterday

| | |
|---|---|
| **Service** | `services/feed_service.py` |
| **Symptom** | Stale listening activity from hours or a day ago appears in "listening now" |
| **Root cause** | `RECENT_THRESHOLD = timedelta(hours=24)` — window was too broad |
| **Fix** | Changed to `timedelta(hours=1)` |
| **Commit** | `fix: narrow listening-now window from 24 hours to 1 hour` |

---

### Issue #3 — Same song appears twice (or more) in search

| | |
|---|---|
| **Service** | `services/search_service.py` |
| **Symptom** | Multi-tagged songs appear multiple times in search results |
| **Root cause** | `outerjoin` on `song_tags` produces one SQL row per tag; no deduplication |
| **Fix** | Added `.distinct()` to the query |
| **Commit** | `fix: deduplicate search results when songs have multiple tags` |

---

### Issue #4 — No notification when a friend rates your song

| | |
|---|---|
| **Service** | `services/notification_service.py` |
| **Symptom** | Sharer gets notified when song is added to playlist, but not when rated |
| **Root cause** | `rate_song()` saved the rating but never called `create_notification()` |
| **Fix** | Added `song_rated` notification when `song.shared_by != user_id` |
| **Commit** | `fix: notify song sharer when a friend rates their song` |

---

### Issue #5 — Last song in a playlist never shows up

| | |
|---|---|
| **Service** | `services/playlist_service.py` |
| **Symptom** | Playlist always missing its final track |
| **Root cause** | Return used `songs[:-1]`, slicing off the last element |
| **Fix** | Return full list: `[song.to_dict() for song in songs]` |
| **Commit** | `fix: return all playlist songs including the last entry` |

---

## Regression Tests

Each bug has at least one automated test that fails before the fix and passes after.

| Issue | Test file | Key test | What it verifies |
|-------|-----------|----------|------------------|
| #1 | `test_streaks.py` | `test_streak_increments_on_sunday` | Saturday → Sunday increments streak |
| #2 | `test_feed.py` | `test_listening_now_excludes_stale_events` | Events outside 1-hour window excluded |
| #3 | `test_search.py` | `test_search_no_duplicates_multi_tag_song` | 3-tag song returns once |
| #4 | `test_notifications.py` | `test_rate_song_notifies_sharer` | Rating creates `song_rated` notification |
| #5 | `test_playlists.py` | `test_playlist_returns_all_songs` | 5-song playlist returns 5 songs |

### Run all tests

```powershell
pytest tests/ -v
```

### Run one bug's tests

```powershell
# Issue #1
pytest tests/test_streaks.py::test_streak_increments_on_sunday -v

# Issue #2
pytest tests/test_feed.py -v

# Issue #3
pytest tests/test_search.py::test_search_no_duplicates_multi_tag_song -v

# Issue #4
pytest tests/test_notifications.py -v

# Issue #5
pytest tests/test_playlists.py::test_playlist_returns_all_songs -v
```

### Before vs after fixes

| Metric | Before fixes | After fixes |
|--------|--------------|-------------|
| Tests passing | 10 / 13 (starter only) | **17 / 17** |
| Bugs fixed | 0 | **5** |

---

## API Reference

Base URL: `http://127.0.0.1:5000`

### Songs

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/songs/search?q=<query>` | Search by title or artist |
| GET | `/songs/<song_id>` | Get song details |
| POST | `/songs/<song_id>/rate` | Rate a song. Body: `{"user_id": "...", "score": 1-5}` |
| POST | `/songs/<song_id>/listen` | Record listen. Body: `{"user_id": "..."}` |

### Feed

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/feed/<user_id>/listening-now` | Friends listening in last hour |
| GET | `/feed/<user_id>/activity` | Recent activity (no recency filter) |

### Playlists

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/playlists/<playlist_id>/songs` | List songs in order |
| POST | `/playlists/<playlist_id>/songs` | Add song. Body: `{"song_id": "...", "added_by": "..."}` |

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/users/<user_id>` | User profile |
| GET | `/users/<user_id>/streak` | Listening streak |
| GET | `/users/<user_id>/notifications` | Notifications |

### Demo UI

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Web demo interface |
| GET | `/demo/bootstrap` | User/song/playlist IDs for the UI |

---

## Demo Guide

### Option A — Web UI (easiest)

1. Start server: `flask run --port 5000`
2. Open http://127.0.0.1:5000/
3. Walk through each bug:

| Step | UI action | Proves fix for |
|------|-----------|----------------|
| 1 | Search **Crown** | #3 — 1 result (3 tags, no dupes) |
| 2 | **Friends Listening Now** | #2 — only recent friends |
| 3 | **View Playlist Songs** | #5 — all songs including last |
| 4 | **Rate Song** as another user, check **My Notifications** | #4 — sharer notified |
| 5 | **Listen to Song** + **My Streak** | #1 — streak logic works |

### Option B — Terminal demo script

```powershell
cd E:\AI201\w5\mixtape
.\.venv\Scripts\Activate.ps1

Write-Host "`n=== 5 BUG FIXES ===" -ForegroundColor Cyan
git log --oneline -5

Write-Host "`n=== REGRESSION TESTS ===" -ForegroundColor Cyan
pytest tests/ -v

Write-Host "`n=== LIVE API SAMPLES ===" -ForegroundColor Cyan
$base = "http://127.0.0.1:5000"
Invoke-RestMethod "$base/songs/search?q=Crown"
Invoke-RestMethod "$base/demo/bootstrap"
```

### Option C — Screenshot for submission

Capture these for the CodePath portal:

1. `git log --oneline` on `bugfix/mixtape` (5 `fix:` commits)
2. `pytest tests/ -v` (17 passed)
3. Web UI showing search / notifications / playlist

---

## Submission Checklist

Submit through the CodePath portal:

- [ ] GitHub repo link (forked), branch `bugfix/mixtape`
- [ ] `submission.md` in repo root (RCA + codebase map + AI usage)
- [ ] Screenshot of `git log --oneline` showing separate fix commits
- [ ] Optional: screenshot of `pytest tests/ -v` (17 passed)

### Seeded test users

| Username | Role in demos |
|----------|---------------|
| nova | Main viewer; 7-day streak |
| darius | Friend; receives rating notifications |
| simone | Friend; can rate others' songs |
| kenji | Friend; 12-day streak |
| aaliya | Friend of kenji |

---

## Related Files

| File | Purpose |
|------|---------|
| `DOCUMENTATION.md` | This file — full project documentation |
| `submission.md` | Grading submission (RCA entries, AI usage, codebase map) |
| `README.md` | Starter repo overview |
| `W5.pdf` | Original project brief (parent folder) |

---

*AI201 — Applications of AI Engineering, Project 5: Mixtape Bug Hunt*
