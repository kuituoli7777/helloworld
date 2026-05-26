import json

from sales_agent.review.quality_reviewer import build_quality_report
from sales_agent.utils.files import write_json, write_text


def _write_minimal_good_outputs(base):
    write_json(
        base / "research.json",
        {
            "product_name": "Quality Phone",
            "product_category": "smartphone",
            "target_audience": "buyers",
            "region": "CN",
            "last_updated": "2026-05-25T00:00:00+00:00",
            "specs": {
                key: {"value": "ok", "source": "source", "confidence": "medium", "needs_review": False}
                for key in ["price_range", "chipset", "screen", "camera", "battery", "charging", "weight", "storage_options"]
            },
            "selling_points": [],
            "weaknesses": [],
            "competitors": [],
            "conflicts": [],
            "unknown_fields": [],
            "source_urls": ["source"],
        },
    )
    write_text(base / "comparison.csv", "product_name,price_range,chipset,screen,camera,battery,charging,key_selling_points,source,needs_review\nQuality Phone,ok,ok,ok,ok,ok,ok,ok,source,false\n")
    write_text(base / "article.md", "# Title\n## 开场 Hook\nok\n## 购买建议\nok\n## 行动召唤\nok\n")
    write_text(base / "video_script.md", "# 视频口播稿\n## 视频信息\nok\n## 分段脚本\nok\n")
    write_json(
        base / "deck_plan.json",
        {
            "product_name": "Quality Phone",
            "theme": "clean_tech",
            "aspect_ratio": "9:16",
            "slide_count": 1,
            "slides": [
                {
                    "slide_index": 1,
                    "layout_type": "cover",
                    "title": "Title",
                    "main_message": "Message",
                    "bullets": [],
                    "speaker_notes": "Notes",
                    "visual_suggestion": "",
                    "data_sources": [],
                }
            ],
        },
    )
    write_text(base / "deck.pptx", "fake pptx with enough bytes" * 100)
    write_text(base / "subtitles.srt", "1\n00:00:00,000 --> 00:00:02,000\nhello\n")
    write_text(base / "video.mp4", "fake mp4 with enough bytes" * 100)
    write_text(base / "compliance_notes.md", "# 合规检查\n## 未证实承诺检查\n未发现\n")


def test_quality_report_json_structure_and_pass(tmp_path):
    _write_minimal_good_outputs(tmp_path)

    report = build_quality_report(tmp_path)

    assert report.overall_status == "pass"
    assert set(report.checks.keys()) == {"product_data", "copywriting", "deck", "video", "compliance"}
    assert report.missing_files == []


def test_quality_report_can_force_human_review(tmp_path):
    _write_minimal_good_outputs(tmp_path)

    report = build_quality_report(tmp_path, force_human_review=True)

    assert report.overall_status == "pass"
    assert report.needs_human_review is True


def test_quality_report_fails_when_core_file_missing(tmp_path):
    _write_minimal_good_outputs(tmp_path)
    (tmp_path / "research.json").unlink()

    report = build_quality_report(tmp_path)

    assert report.overall_status == "fail"
    assert "research.json" in report.missing_files
    assert report.checks["product_data"].status == "fail"


def test_quality_report_warns_for_unknown_and_conflict(tmp_path):
    _write_minimal_good_outputs(tmp_path)
    data = json.loads((tmp_path / "research.json").read_text(encoding="utf-8"))
    data["specs"]["battery"] = {"value": "unknown", "source": "", "confidence": "unknown", "needs_review": True}
    data["conflicts"] = [{"field": "charging", "values": ["33W", "66W"], "sources": ["a", "b"]}]
    write_json(tmp_path / "research.json", data)

    report = build_quality_report(tmp_path)

    assert report.overall_status == "warning"
    messages = [issue.message for issue in report.checks["product_data"].issues]
    assert any("Unknown product fields" in message for message in messages)
    assert any("Conflicting product fields" in message for message in messages)


def test_quality_report_detects_high_risk_terms(tmp_path):
    _write_minimal_good_outputs(tmp_path)
    write_text(tmp_path / "article.md", "# Title\n## 开场 Hook\n这是最强产品\n## 购买建议\nok\n## 行动召唤\nok\n")

    report = build_quality_report(tmp_path)

    assert report.overall_status == "warning"
    assert report.checks["compliance"].issues


def test_quality_report_detects_bad_deck_slide_fields(tmp_path):
    _write_minimal_good_outputs(tmp_path)
    data = json.loads((tmp_path / "deck_plan.json").read_text(encoding="utf-8"))
    data["slides"][0]["speaker_notes"] = ""
    write_json(tmp_path / "deck_plan.json", data)

    report = build_quality_report(tmp_path)

    assert report.overall_status == "warning"
    assert any("speaker_notes" in issue.message for issue in report.checks["deck"].issues)


def test_quality_report_explains_missing_video(tmp_path):
    _write_minimal_good_outputs(tmp_path)
    (tmp_path / "video.mp4").unlink()
    write_text(tmp_path / "video_production.log", "FFmpeg unavailable or failed: missing executable")

    report = build_quality_report(tmp_path)

    assert report.overall_status == "fail"
    assert "video.mp4" in report.missing_files
    assert any("FFmpeg unavailable" in issue.message for issue in report.checks["video"].issues)
