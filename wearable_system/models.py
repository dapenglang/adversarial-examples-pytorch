"""Data models for the wearable capture pipeline.

These dataclasses represent the minimum fields needed to store capture
sessions, detections, speech segments, and user events. The intention is
for downstream developers to extend them with new attributes without
breaking existing interfaces.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Tuple


@dataclass
class Session:
    """Represents a recording session."""

    id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    device_state: str = "recording"
    file_path: Optional[str] = None


@dataclass
class DetectedObject:
    """Detected object or person within a session."""

    id: str
    session_id: str
    track_id: int
    label: str
    bbox: Tuple[int, int, int, int]
    confidence: float
    t_start: float
    t_end: float
    emotion: Optional[str] = None


@dataclass
class SpeakerSegment:
    """Voice activity assigned to a speaker identity."""

    id: str
    session_id: str
    speaker_tag: str
    t_start: float
    t_end: float
    is_offscreen: bool = False


@dataclass
class ASRSegment:
    """Speech-to-text result with lightweight NLP annotations."""

    id: str
    session_id: str
    speaker_id: str
    t_start: float
    t_end: float
    text: str
    keywords: List[str] = field(default_factory=list)
    summary: Optional[str] = None


@dataclass
class Event:
    """Button presses, voice commands, or system markers."""

    id: str
    session_id: str
    timestamp: float
    type: str
    payload: Optional[dict] = None
