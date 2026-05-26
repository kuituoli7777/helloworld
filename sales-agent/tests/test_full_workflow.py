import json

from sales_agent.workflows.runner import run_workflow
from sales_agent.utils.files import write_text


def _write_config(path):
    write_text(
        path,
        """
product_name: "测试产品"
product_category: "consumer_electronics"
target_audience: "测试用户"
region: "CN"
reference_texts:
  - |
    Price: 999 RMB.
    Chipset: Snapdragon 7.
    Battery: 5000mAh.
    Charging: 33W fast charging.
    Selling point: suitable for daily use.
competitor_names:
  - "竞品 A"
deck:
  theme: "clean_tech"
  aspect_ratio: "9:16"
  slide_count: 9
video:
  duration_seconds: 30
  fps: 12
""",
    )


def test_full_workflow_creates_flat_outputs_and_manifest(tmp_path, monkeypatch):
    config_path = tmp_path / "sample.yaml"
    _write_config(config_path)
    monkeypatch.chdir(tmp_path)

    context = run_workflow(config_path)

    expected = [
        "research.json",
        "comparison.csv",
        "source_report.md",
        "article.md",
        "video_script.md",
        "compliance_notes.md",
        "deck_plan.json",
        "deck.pptx",
        "voiceover.txt",
        "subtitles.srt",
        "video.mp4",
        "quality_report.json",
        "quality_report.md",
        "manifest.json",
    ]
    for filename in expected:
        assert (context.run_dir / filename).exists()

    manifest = json.loads((context.run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "success"
    assert manifest["stages"]["research"]["status"] == "success"
    assert manifest["stages"]["quality"]["status"] == "success"


def test_full_workflow_skip_video(tmp_path, monkeypatch):
    config_path = tmp_path / "sample.yaml"
    _write_config(config_path)
    monkeypatch.chdir(tmp_path)

    context = run_workflow(config_path, skip_video=True)

    assert (context.run_dir / "deck.pptx").exists()
    assert (context.run_dir / "quality_report.md").exists()
    manifest = json.loads((context.run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert "video" not in manifest["stages"]


def test_full_workflow_start_from_deck_uses_existing_outputs(tmp_path, monkeypatch):
    config_path = tmp_path / "sample.yaml"
    _write_config(config_path)
    monkeypatch.chdir(tmp_path)

    run_workflow(config_path, skip_video=True)
    context = run_workflow(config_path, start_from="deck", skip_video=True)

    assert (context.run_dir / "deck_plan.json").exists()
    manifest = json.loads((context.run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert list(manifest["stages"].keys()) == ["deck", "quality"]
