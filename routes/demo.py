"""routes/demo.py — Simple web UI for exploring the Mixtape API"""

from flask import Blueprint, render_template, jsonify
from app import db
from models import User, Playlist, Song

demo_bp = Blueprint("demo", __name__)


@demo_bp.route("/")
def index():
    return render_template("index.html")


@demo_bp.route("/demo/bootstrap")
def bootstrap():
    users = User.query.order_by(User.username).all()
    playlists = Playlist.query.all()
    songs = Song.query.limit(8).all()
    return jsonify({
        "users": [{"id": u.id, "username": u.username, "streak": u.listening_streak} for u in users],
        "playlists": [{"id": p.id, "name": p.name} for p in playlists],
        "songs": [{"id": s.id, "title": s.title, "artist": s.artist} for s in songs],
    })
