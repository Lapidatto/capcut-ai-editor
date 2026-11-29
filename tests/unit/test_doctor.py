from video_editor.application.doctor import run_doctor
from video_editor.core.config import load_settings


def test_doctor_report_is_structured_and_read_only() -> None:
    report = run_doctor(load_settings())
    assert report["project_version"]
    assert "ffmpeg" in report["tools"]
    assert "ffprobe" in report["tools"]
    assert "read-only" in report["notes"][0]
