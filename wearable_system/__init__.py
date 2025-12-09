"""Wearable/handheld capture system stubs.

This package provides lightweight data models and pipeline scaffolding
for a video/audio capture and analysis device. The code focuses on clear
interfaces for later expansion rather than full functionality.
"""

from .models import Session, DetectedObject, SpeakerSegment, ASRSegment, Event
from .storage import SQLiteStore
from .pipeline import CapturePipeline

__all__ = [
    "Session",
    "DetectedObject",
    "SpeakerSegment",
    "ASRSegment",
    "Event",
    "SQLiteStore",
    "CapturePipeline",
]
