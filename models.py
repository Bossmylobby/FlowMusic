from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from sqlalchemy import UniqueConstraint
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Users(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    songs = db.relationship('Song', backref='uploader', lazy='dynamic', cascade='all, delete-orphan')
    playlists = db.relationship('Playlist', back_populates='owner', cascade='all, delete-orphan', lazy='dynamic')
    favorites = db.relationship('Favorite', back_populates='user', cascade='all, delete-orphan', lazy='dynamic')

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return bool(self.password_hash) and check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class Song(db.Model):
    __tablename__ = 'song'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    artist = db.Column(db.String(100), nullable=False)
    genre = db.Column(db.String(50), nullable=False)
    duration = db.Column(db.String(10))
    filename = db.Column(db.String(200))
    plays = db.Column(db.Integer, default=0)
    upload_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    playlist_links = db.relationship('PlaylistTrack', back_populates='song', cascade='all, delete-orphan')
    favorite_links = db.relationship('Favorite', back_populates='song', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Song {self.title} — {self.artist}>'


class Playlist(db.Model):
    __tablename__ = 'playlists'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(240), nullable=False, default='')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)

    owner = db.relationship('Users', back_populates='playlists')
    tracks = db.relationship('PlaylistTrack', back_populates='playlist', cascade='all, delete-orphan', order_by='PlaylistTrack.position')


class PlaylistTrack(db.Model):
    __tablename__ = 'playlist_tracks'
    __table_args__ = (UniqueConstraint('playlist_id', 'song_id', name='uq_playlist_song'),)

    id = db.Column(db.Integer, primary_key=True)
    playlist_id = db.Column(db.Integer, db.ForeignKey('playlists.id', ondelete='CASCADE'), nullable=False, index=True)
    song_id = db.Column(db.Integer, db.ForeignKey('song.id', ondelete='CASCADE'), nullable=False, index=True)
    position = db.Column(db.Integer, nullable=False, default=0)
    added_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    playlist = db.relationship('Playlist', back_populates='tracks')
    song = db.relationship('Song', back_populates='playlist_links')


class Favorite(db.Model):
    __tablename__ = 'favorites'
    __table_args__ = (UniqueConstraint('user_id', 'song_id', name='uq_user_favorite_song'),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    song_id = db.Column(db.Integer, db.ForeignKey('song.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = db.relationship('Users', back_populates='favorites')
    song = db.relationship('Song', back_populates='favorite_links')
