"""Processing pipeline stubs.

CapturePipeline demonstrates how capture, vision, and audio modules could
be orchestrated. The implementation leaves hooks for real models while
providing deterministic outputs for testing downstream storage logic.
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
import uuid
from typing import Any, Callable, Iterable, Tuple

from .models import ASRSegment, DetectedObject, Event, Session, SpeakerSegment
from .storage import SQLiteStore

Detector = Callable[[Any], Iterable[DetectedObject]]
Tracker = Callable[[Iterable[DetectedObject]], Iterable[DetectedObject]]
EmotionAnalyzer = Callable[[Any], str]
VAD = Callable[[Iterable[float]], Iterable[Tuple[int, int]]]
SpeakerRecognizer = Callable[[Iterable[float]], str]
ASREngine = Callable[[Iterable[float]], str]
KeywordExtractor = Callable[[str], Tuple[str, ...]]
Summarizer = Callable[[str], str]


def _uuid() -> str:
    return uuid.uuid4().hex


class CapturePipeline:
    """Coordinate mock capture and analysis steps.

    Real implementations can swap in hardware-backed readers and ML
    models. The class shows the data exchange among modules and how to
    persist results with :class:`SQLiteStore`.
    """

    def __init__(
        self,
        store: SQLiteStore,
        detector: Detector,
        tracker: Tracker,
        emotion_analyzer: EmotionAnalyzer,
        vad: VAD,
        speaker_recognizer: SpeakerRecognizer,
        asr: ASREngine,
        keyword_extractor: KeywordExtractor,
        summarizer: Summarizer,
    ) -> None:
        self.store = store
        self.detector = detector
        self.tracker = tracker
        self.emotion_analyzer = emotion_analyzer
        self.vad = vad
        self.speaker_recognizer = speaker_recognizer
        self.asr = asr
        self.keyword_extractor = keyword_extractor
        self.summarizer = summarizer

    def process_clip(self, frames: Iterable[Any], audio: Iterable[float]) -> Session:
        session = Session(id=_uuid(), start_time=datetime.utcnow())
        self.store.insert_sessions([session])

        detections = [det for frame in frames for det in self.detector(frame)]
        tracks = list(self.tracker(detections))

        for det in tracks:
            det.emotion = self.emotion_analyzer(None)
        self.store.insert_objects(tracks)

        audio_buffer = list(audio)
        speech_spans = list(self.vad(audio_buffer))
        speakers = [
            SpeakerSegment(
                id=_uuid(),
                session_id=session.id,
                speaker_tag=self.speaker_recognizer(audio_buffer[start:end]),
                t_start=float(start),
                t_end=float(end),
                is_offscreen=False,
            )
            for start, end in speech_spans
        ]
        self.store.insert_speakers(speakers)

        asr_segments = []
        for speaker, (start, end) in zip(speakers, speech_spans):
            text = self.asr(audio_buffer[start:end])
            keywords = list(self.keyword_extractor(text))
            summary = self.summarizer(text)
            asr_segments.append(
                ASRSegment(
                    id=_uuid(),
                    session_id=session.id,
                    speaker_id=speaker.id,
                    t_start=float(start),
                    t_end=float(end),
                    text=text,
                    keywords=keywords,
                    summary=summary,
                )
            )
        self.store.insert_asr_segments(asr_segments)

        mark_event = Event(
            id=_uuid(),
            session_id=session.id,
            timestamp=0.0,
            type="mark",
            payload={"note": "example marker"},
        )
        self.store.insert_events([mark_event])

        session.end_time = datetime.utcnow()
        self.store.insert_sessions([session])
        return session

    def export_session_dict(self, session: Session) -> dict:
        """Return a plain dict representing the session and children."""
        conn = self.store._conn  # intentionally simple; replace with read APIs later
        cursor = conn.cursor()
        objects = cursor.execute(
            "SELECT * FROM objects WHERE session_id=?", (session.id,)
        ).fetchall()
        speakers = cursor.execute(
            "SELECT * FROM speakers WHERE session_id=?", (session.id,)
        ).fetchall()
        asr_segments = cursor.execute(
            "SELECT * FROM asr_segments WHERE session_id=?", (session.id,)
        ).fetchall()
        events = cursor.execute(
            "SELECT * FROM events WHERE session_id=?", (session.id,)
        ).fetchall()

        return {
            "session": asdict(session),
            "objects": objects,
            "speakers": speakers,
            "asr_segments": asr_segments,
            "events": events,
        }
