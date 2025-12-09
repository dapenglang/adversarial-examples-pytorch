"""Small demo that exercises the pipeline with synthetic data."""
from pathlib import Path

from .pipeline import CapturePipeline
from .storage import SQLiteStore
from .models import DetectedObject


def mock_detector(frame: dict):
    yield DetectedObject(
        id="det-1",
        session_id="pending",
        track_id=1,
        label="person",
        bbox=(0, 0, frame.get("width", 640) // 2, frame.get("height", 480) // 2),
        confidence=0.9,
        t_start=0.0,
        t_end=1.0,
    )


def mock_tracker(detections):
    for det in detections:
        yield det


def mock_emotion_analyzer(_):
    return "neutral"


def mock_vad(audio):
    mid = len(audio) // 2
    yield (0, mid)
    yield (mid, len(audio))


def mock_speaker_recognizer(_):
    return "speaker_a"


def mock_asr(_):
    return "大家好，这是一个测试片段"


def mock_keywords(text: str):
    return tuple({"测试", "片段"} & set(text.split("，")))


def mock_summary(text: str):
    return text[:10]


def run_demo(db_path: Path) -> dict:
    store = SQLiteStore(db_path)
    pipeline = CapturePipeline(
        store=store,
        detector=mock_detector,
        tracker=mock_tracker,
        emotion_analyzer=mock_emotion_analyzer,
        vad=mock_vad,
        speaker_recognizer=mock_speaker_recognizer,
        asr=mock_asr,
        keyword_extractor=mock_keywords,
        summarizer=mock_summary,
    )

    frames = [{"width": 640, "height": 480}] * 2
    audio = [0.0] * 16000
    session = pipeline.process_clip(frames=frames, audio=audio)
    result = pipeline.export_session_dict(session)
    store.close()
    return result


if __name__ == "__main__":
    output = run_demo(Path("/tmp/pipeline_demo.sqlite"))
    print(output)
