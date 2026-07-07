# Mixtape Bug Hunt — Submission

📖 **Full project documentation:** [DOCUMENTATION.md](DOCUMENTATION.md)

## AI Usage

I used AI (Cursor) throughout this project for codebase navigation and debugging support, not as a substitute for reading the code.

**What I asked the AI to do:**
- Extract and summarize the project brief from the PDF (image-based pages rendered to PNG for reading).
- Clone and set up the starter repository.
- Explain the structure of the `services/` layer and how routes delegate to service functions.
- Confirm my hypotheses about suspicious code (e.g., `weekday() != 6` in streak logic, `songs[:-1]` in playlist retrieval, missing `create_notification` call in `rate_song`).

**What the AI helped me understand:**
- The layered architecture: routes are thin wrappers; bugs live in `services/`.
- That Issue #3 duplicates come from the `outerjoin` on `song_tags` producing one SQL row per tag.
- That Issue #4 is architectural — `add_to_playlist` notifies the sharer but `rate_song` did not follow the same pattern.

**Where I verified or overrode AI output:**
- I read every service file myself before applying fixes.
- I ran `pytest tests/` to confirm each fix (3 tests were failing before fixes; all 13 pass after).
- I chose `timedelta(hours=1)` for the feed threshold based on seed data comments (recent events within 30 minutes, older events at 2+ hours) rather than accepting a generic suggestion.

---

## Codebase Map

### Main Files and Roles

| File | Role |
|------|------|
| `app.py` | Flask app factory (`create_app`), SQLAlchemy `db` init, blueprint registration |
| `models.py` | SQLAlchemy models: `User`, `Song`, `Tag`, `ListeningEvent`, `Rating`, `Playlist`, `Notification`; association tables `friendships`, `song_tags`, `playlist_entries` |
| `seed_data.py` | Populates SQLite DB with 5 users, 13 songs, playlists, listening events, and sample notifications |
| `routes/songs.py` | Song search, detail, rating (`POST /songs/<id>/rate`), and listening events (`POST /songs/<id>/listen`) |
| `routes/playlists.py` | Playlist CRUD, song listing, and adding songs to playlists |
| `routes/users.py` | User profiles, streak lookup, notification retrieval |
| `routes/feed.py` | Friends Listening Now and activity feed endpoints |
| `services/streak_service.py` | Listening streak increment/reset logic |
| `services/feed_service.py` | Friends Listening Now (recency-filtered) and activity feed |
| `services/search_service.py` | Song search by title/artist with tag join |
| `services/notification_service.py` | Notification creation and retrieval; playlist-add and song-rating side effects |
| `services/playlist_service.py` | Playlist creation and ordered song retrieval |

### Architectural Pattern

Every route delegates immediately to a service function. Routes handle HTTP concerns (request parsing, status codes); services contain business logic and database access. If an endpoint misbehaves, trace from the route to the service it calls.

### Data Flow: Rating a Song Triggers a Notification

1. Client sends `POST /songs/<song_id>/rate` with `{user_id, score}`.
2. `routes/songs.py` → `rate()` calls `notification_service.rate_song(user_id, song_id, score)`.
3. `rate_song()` loads the `Song` and `User`, upserts a `Rating` row, commits.
4. If `song.shared_by != user_id`, calls `create_notification()` with type `song_rated`.
5. `create_notification()` inserts a `Notification` row and commits.
6. The song sharer can later fetch notifications via `GET /users/<user_id>/notifications` → `get_notifications()`.

---

## Root Cause Analysis

### Issue #1 — My listening streak keeps resetting

**How I reproduced it:**
Called `update_listening_streak()` with Saturday 2024-06-15 then Sunday 2024-06-16 (one day apart). After Saturday the streak was 1; after Sunday it stayed at 1 instead of incrementing to 2. The failing test `test_streak_increments_on_sunday` confirms this.

**How I found the root cause:**
Read `services/streak_service.py` → `update_listening_streak()`. Traced the `days_since_last == 1` branch. Noticed the extra condition `today.weekday() != 6` on line 73.

**The root cause:**
Python's `datetime.weekday()` returns 6 for Sunday. When a user listened on Saturday and then Sunday (`days_since_last == 1`), the condition `today.weekday() != 6` evaluated to `False` on Sunday, so execution fell through to the `else` branch and reset the streak to 1 instead of incrementing it. The Sunday check had no valid place in consecutive-day streak logic.

**My fix and side-effect check:**
Removed `and today.weekday() != 6` so consecutive calendar days always increment the streak regardless of weekday. Verified: all 5 streak tests pass, including Sunday increment, same-day no double-count, and reset after skipped day.

---

### Issue #2 — Friends Listening Now shows people from yesterday

**How I reproduced it:**
Seeded the database with `python seed_data.py`. Called `get_friends_listening_now()` for user `nova`. Friends with listening events from 2+ hours ago (seed data lines 122–130) appeared alongside truly recent events (10–20 minutes ago). With a 24-hour window, anyone who listened yesterday evening would also appear.

**How I found the root cause:**
Read `services/feed_service.py`. Found `RECENT_THRESHOLD = timedelta(hours=24)` used as the cutoff for "listening now." A 24-hour rolling window is far too broad for a real-time feed.

**The root cause:**
`RECENT_THRESHOLD` was set to 24 hours. The feed query filtered `listened_at >= now - 24h`, so any friend who listened within the past day appeared — including yesterday's sessions. "Friends Listening Now" should reflect very recent activity, not the past 24 hours.

**My fix and side-effect check:**
Changed `RECENT_THRESHOLD` to `timedelta(hours=1)`. Recent seed events (10–20 min ago) still appear; stale events from 2+ hours ago are excluded. `get_activity_feed()` is unchanged — it still returns historical events without recency filtering.

---

### Issue #3 — The same song keeps showing up twice in search

**How I reproduced it:**
Searched for "Crown Heights" — a song tagged with `rap`, `hip-hop`, and `boom bap`. Without the fix, the SQL `outerjoin` on `song_tags` returns 3 rows for that one song. The API `count` field would report 3 results for a single song.

**How I found the root cause:**
Read `services/search_service.py` → `search_songs()`. The query joins `song_tags` via `outerjoin` but does not deduplicate. Each tag multiplies the row count.

**The root cause:**
`db.session.query(Song).outerjoin(song_tags, ...)` produces one result row per tag association. A song with 3 tags appears 3 times in the returned list. Songs with 0 or 1 tag are unaffected, which is why the bug is conditional on tag count.

**My fix and side-effect check:**
Added `.distinct()` before `.all()` on the query. All 5 search tests pass, including `test_search_no_duplicates_multi_tag_song`. Songs with no tags and single-tag songs still return correctly.

---

### Issue #4 — Notified when friend added song to playlist but not when they rated it

**How I reproduced it:**
Compared `add_to_playlist()` and `rate_song()` in `notification_service.py`. Added a song to a playlist as a different user — notification created. Rated another user's song — no notification row created for the sharer.

**How I found the root cause:**
Read `notification_service.py` line by line. `add_to_playlist()` calls `create_notification()` when `song.shared_by != added_by_user_id`. `rate_song()` saves the rating and returns without any notification call.

**The root cause:**
`rate_song()` was incomplete — it handled rating persistence but omitted the notification side effect that `add_to_playlist()` already implemented. This is an architectural inconsistency, not a typo: the notification pattern existed in one function but was never added to the other.

**My fix and side-effect check:**
After committing the rating, added a `create_notification()` call with type `song_rated` when the rater is not the song sharer, mirroring the `add_to_playlist` pattern. Verified rating still works for self-ratings (no notification) and that existing notification retrieval is unaffected.

---

### Issue #5 — The last song in a playlist never shows up

**How I reproduced it:**
Created a playlist with 5 songs via test fixture. Called `get_playlist_songs()` — received 4 songs; "Track 5" was missing. Tests `test_playlist_returns_all_songs` and `test_playlist_returns_songs_in_order` both failed.

**How I found the root cause:**
Read `services/playlist_service.py` → `get_playlist_songs()`. Line 66 returned `songs[:-1]`, explicitly excluding the last element.

**The root cause:**
The return statement sliced off the final song with Python's `[:-1]` negative indexing. Every playlist lost its last track regardless of playlist length.

**My fix and side-effect check:**
Changed return to `[song.to_dict() for song in songs]` (no slice). All 3 playlist tests pass. Empty playlists still return `[]`.

---

## Regression Tests

Added regression tests for the two bugs that previously had no automated coverage (Issues #2 and #4). The starter repo already included regression tests for Issues #1, #3, and #5.

| Issue | Test file | Key test |
|-------|-----------|----------|
| #1 Sunday streak reset | `tests/test_streaks.py` | `test_streak_increments_on_sunday` |
| #2 Stale listening-now feed | `tests/test_feed.py` | `test_listening_now_excludes_stale_events` |
| #3 Search duplicates | `tests/test_search.py` | `test_search_no_duplicates_multi_tag_song` |
| #4 Missing rating notification | `tests/test_notifications.py` | `test_rate_song_notifies_sharer` |
| #5 Missing last playlist song | `tests/test_playlists.py` | `test_playlist_returns_all_songs` |

Run all tests with:

```bash
pytest tests/ -v
```

---

## Git Log

```
git log --oneline bugfix/mixtape
```

```
57e029c fix: return all playlist songs including the last entry
fa612a3 fix: notify song sharer when a friend rates their song
0b197f3 fix: deduplicate search results when songs have multiple tags
3546a9a fix: narrow listening-now window from 24 hours to 1 hour
e19af4b fix: remove erroneous Sunday check that reset streak on consecutive days
```
