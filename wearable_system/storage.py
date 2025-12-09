"""Minimal SQLite storage helpers for capture metadata."""
from pathlib import Path
import sqlite3
from typing import Iterable

from .models import Session, DetectedObject, SpeakerSegment, ASRSegment, Event


class SQLiteStore:
    """Create and populate a lightweight SQLite database.

    The schema mirrors the design tables in the technical plan and is
    intentionally simple so it can run on low-power devices. Each `insert`
    method accepts dataclass instances, making it easy to plug different
    detectors or ASR engines into the same storage layer.
    """

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._create_tables()

    def _create_tables(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                start_time TEXT,
                end_time TEXT,
                device_state TEXT,
                file_path TEXT
            );

            CREATE TABLE IF NOT EXISTS objects (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                track_id INTEGER,
                label TEXT,
                bbox TEXT,
                confidence REAL,
                t_start REAL,
                t_end REAL,
                emotion TEXT
            );

            CREATE TABLE IF NOT EXISTS speakers (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                speaker_tag TEXT,
                t_start REAL,
                t_end REAL,
                is_offscreen INTEGER
            );

            CREATE TABLE IF NOT EXISTS asr_segments (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                speaker_id TEXT,
                t_start REAL,
                t_end REAL,
                text TEXT,
                keywords TEXT,
                summary TEXT
            );

            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                timestamp REAL,
                type TEXT,
                payload TEXT
            );
            """
        )
        self._conn.commit()

    def insert_sessions(self, sessions: Iterable[Session]) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?)",
            [
                (
                    session.id,
                    session.start_time.isoformat(),
                    session.end_time.isoformat() if session.end_time else None,
                    session.device_state,
                    session.file_path,
                )
                for session in sessions
            ],
        )
        self._conn.commit()

    def insert_objects(self, objects: Iterable[DetectedObject]) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO objects VALUES (?,?,?,?,?,?,?,?,?)",
            [
                (
                    obj.id,
                    obj.session_id,
                    obj.track_id,
                    obj.label,
                    str(obj.bbox),
                    obj.confidence,
                    obj.t_start,
                    obj.t_end,
                    obj.emotion,
                )
                for obj in objects
            ],
        )
        self._conn.commit()

    def insert_speakers(self, speakers: Iterable[SpeakerSegment]) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO speakers VALUES (?,?,?,?,?,?)",
            [
                (
                    sp.id,
                    sp.session_id,
                    sp.speaker_tag,
                    sp.t_start,
                    sp.t_end,
                    int(sp.is_offscreen),
                )
                for sp in speakers
            ],
        )
        self._conn.commit()

    def insert_asr_segments(self, segments: Iterable[ASRSegment]) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO asr_segments VALUES (?,?,?,?,?,?,?,?)",
            [
                (
                    seg.id,
                    seg.session_id,
                    seg.speaker_id,
                    seg.t_start,
                    seg.t_end,
                    seg.text,
                    ",".join(seg.keywords),
                    seg.summary,
                )
                for seg in segments
            ],
        )
        self._conn.commit()

    def insert_events(self, events: Iterable[Event]) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO events VALUES (?,?,?,?,?)",
            [
                (
                    event.id,
                    event.session_id,
                    event.timestamp,
                    event.type,
                    str(event.payload) if event.payload else None,
                )
                for event in events
            ],
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()
