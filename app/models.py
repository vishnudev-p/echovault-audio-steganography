from datetime import datetime
import secrets

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    reset_token = db.Column(db.String(64), nullable=True)
    reset_token_expires = db.Column(db.DateTime, nullable=True)

    files = db.relationship(
        "AudioJob", backref="owner", lazy="dynamic", cascade="all, delete-orphan"
    )

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def generate_reset_token(self):
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expires = datetime.utcnow()
        return self.reset_token

    def initial(self):
        return (self.full_name or self.username or "?").strip()[0].upper()

    def avatar_color(self):
        """Deterministic accent color for the initials avatar, based on username."""
        palette = ["#8b5cf6", "#22d3ee", "#f472b6", "#34d399", "#fb923c", "#60a5fa"]
        index = sum(ord(c) for c in self.username) % len(palette)
        return palette[index]

    def __repr__(self):
        return f"<User {self.username}>"


class AudioJob(db.Model):
    """One row per encode or decode action a user performs."""

    __tablename__ = "audio_jobs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    action = db.Column(db.String(10), nullable=False)  # "encode" or "decode"
    algorithm = db.Column(db.String(20), nullable=False)  # "lsb" or "phase"
    encrypted = db.Column(db.Boolean, default=False)

    source_filename = db.Column(db.String(255), nullable=False)
    output_filename = db.Column(db.String(255), nullable=True)  # stored on disk, encode only
    stored_path = db.Column(db.String(500), nullable=True)

    message_preview = db.Column(db.String(120), nullable=True)  # decode only, truncated
    message_length = db.Column(db.Integer, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def algorithm_label(self):
        return "Phase Coding" if self.algorithm == "phase" else "Least Significant Bit"
