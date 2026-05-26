from __future__ import annotations

import json
import mimetypes
import re
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse


ARTIFACTS = [
    "manifest.json",
    "research.json",
    "comparison.csv",
    "article.md",
    "video_script.md",
    "deck_plan.json",
    "deck.pptx",
    "video.mp4",
    "quality_report.md",
    "quality_report.json",
]


def run_web_server(host: str = "127.0.0.1", port: int = 8000, outputs_root: Path = Path("outputs")) -> None:
    server = create_server(host=host, port=port, outputs_root=outputs_root)
    print(f"Web review UI: http://{host}:{server.server_port}")
    server.serve_forever()


def create_server(host: str = "127.0.0.1", port: int = 8000, outputs_root: Path = Path("outputs")) -> ThreadingHTTPServer:
    handler = make_handler(outputs_root)
    return ThreadingHTTPServer((host, port), handler)


def list_tasks(outputs_root: Path = Path("outputs")) -> list[dict[str, Any]]:
    if not outputs_root.exists():
        return []
    tasks = []
    for product_dir in sorted([path for path in outputs_root.iterdir() if path.is_dir()], key=lambda p: p.name):
        manifest = _read_json(product_dir / "manifest.json")
        if not manifest and not any((product_dir / artifact).exists() for artifact in ARTIFACTS):
            continue
        product_name = manifest.get("product_name") if manifest else product_dir.name
        status = manifest.get("status", "unknown") if manifest else "unknown"
        updated_at = manifest.get("ended_at") or manifest.get("started_at") if manifest else ""
        tasks.append(
            {
                "slug": product_dir.name,
                "product_name": product_name,
                "status": status,
                "updated_at": updated_at,
                "path": str(product_dir),
                "artifacts": [artifact for artifact in ARTIFACTS if (product_dir / artifact).exists()],
            }
        )
    return tasks


def make_handler(outputs_root: Path):
    root = outputs_root.resolve()

    class ReviewHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = unquote(urlparse(self.path).path)
            try:
                if path == "/":
                    self._html(render_task_list(root))
                elif path == "/api/tasks":
                    self._json(list_tasks(root))
                elif path.startswith("/task/"):
                    self._html(render_task_page(root, path))
                elif path.startswith("/artifact/"):
                    self._artifact(root, path)
                else:
                    self.send_error(404, "Not found")
            except Exception as exc:
                self.send_error(500, str(exc))

        def log_message(self, format: str, *args) -> None:
            return

        def _html(self, content: str) -> None:
            body = content.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _json(self, data: Any) -> None:
            body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _artifact(self, root: Path, path: str) -> None:
            match = re.match(r"^/artifact/([^/]+)/(.+)$", path)
            if not match:
                self.send_error(404, "Artifact not found")
                return
            slug, filename = match.groups()
            file_path = _safe_product_dir(root, slug) / filename
            if not _is_safe_child(root, file_path) or not file_path.exists() or not file_path.is_file():
                self.send_error(404, "Artifact not found")
                return
            content = file_path.read_bytes()
            query = urlparse(self.path).query
            force_download = "download=1" in query
            content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            if force_download or file_path.suffix.lower() in {".pptx", ".csv", ".json", ".md"}:
                self.send_header("Content-Disposition", f'attachment; filename="{file_path.name}"')
            self.end_headers()
            self.wfile.write(content)

    return ReviewHandler


def render_task_list(outputs_root: Path) -> str:
    tasks = list_tasks(outputs_root)
    rows = []
    for task in tasks:
        slug = escape(task["slug"])
        rows.append(
            f"<tr><td><a href='/task/{slug}/research'>{escape(str(task['product_name']))}</a></td>"
            f"<td>{escape(str(task['status']))}</td><td>{escape(str(task['updated_at']))}</td>"
            f"<td>{escape(', '.join(task['artifacts']))}</td></tr>"
        )
    body = "<h1>Sales Agent Review</h1>"
    body += "<p><a href='/api/tasks'>JSON task list</a></p>"
    body += "<table><thead><tr><th>Product</th><th>Status</th><th>Updated</th><th>Artifacts</th></tr></thead><tbody>"
    body += "".join(rows) or "<tr><td colspan='4'>No tasks found.</td></tr>"
    body += "</tbody></table>"
    return page("Tasks", body)


def render_task_page(outputs_root: Path, path: str) -> str:
    match = re.match(r"^/task/([^/]+)/(research|copy|deck|video|quality|manifest)$", path)
    if not match:
        return page("Not found", "<h1>Not found</h1>")
    slug, view = match.groups()
    product_dir = _safe_product_dir(outputs_root, slug)
    if not product_dir.exists():
        return page("Not found", "<h1>Task not found</h1>")
    nav = _task_nav(slug)
    if view == "research":
        body = nav + render_research(product_dir)
    elif view == "copy":
        body = nav + render_copy(product_dir)
    elif view == "deck":
        body = nav + render_deck(product_dir, slug)
    elif view == "video":
        body = nav + render_video(product_dir, slug)
    elif view == "quality":
        body = nav + render_quality(product_dir)
    else:
        body = nav + render_manifest(product_dir)
    return page(f"{slug} - {view}", body)


def render_research(product_dir: Path) -> str:
    data = _read_json(product_dir / "research.json")
    if not data:
        return "<h1>Research</h1><p>research.json not found.</p>"
    specs = data.get("specs", {})
    rows = []
    for name, spec in specs.items():
        rows.append(
            f"<tr><td>{escape(name)}</td><td>{escape(str(spec.get('value', '')))}</td>"
            f"<td>{escape(str(spec.get('confidence', '')))}</td><td>{escape(str(spec.get('needs_review', '')))}</td>"
            f"<td>{escape(str(spec.get('source', '')))}</td></tr>"
        )
    selling = _list_items([item.get("point", "") for item in data.get("selling_points", [])])
    conflicts = _pre_json(data.get("conflicts", []))
    unknown = _list_items(data.get("unknown_fields", []))
    return (
        f"<h1>{escape(str(data.get('product_name', 'Research')))}</h1>"
        "<h2>Key Specs</h2><table><thead><tr><th>Field</th><th>Value</th><th>Confidence</th><th>Needs Review</th><th>Source</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        f"<h2>Selling Points</h2>{selling}<h2>Conflicts</h2>{conflicts}<h2>Unknown Fields</h2>{unknown}"
    )


def render_copy(product_dir: Path) -> str:
    return "<h1>Copywriting</h1>" + _markdown_block("Article", product_dir / "article.md") + _markdown_block("Video Script", product_dir / "video_script.md")


def render_deck(product_dir: Path, slug: str) -> str:
    plan = _read_json(product_dir / "deck_plan.json")
    link = _download_link(slug, "deck.pptx", "Download deck.pptx") if (product_dir / "deck.pptx").exists() else "<p>deck.pptx not found.</p>"
    slides = ""
    for slide in plan.get("slides", []) if plan else []:
        slides += f"<section><h3>{escape(str(slide.get('slide_index')))}. {escape(str(slide.get('title', '')))}</h3>"
        slides += f"<p>{escape(str(slide.get('main_message', '')))}</p><pre>{escape(str(slide.get('speaker_notes', '')))}</pre></section>"
    return f"<h1>Deck</h1>{link}<h2>Slides</h2>{slides or '<p>deck_plan.json not found.</p>'}"


def render_video(product_dir: Path, slug: str) -> str:
    if (product_dir / "video.mp4").exists():
        video = (
            f"<video controls width='360' src='/artifact/{escape(slug)}/video.mp4'></video>"
            f"<p>{_download_link(slug, 'video.mp4', 'Download video.mp4')}</p>"
        )
    else:
        video = "<p>video.mp4 not found.</p>"
    return f"<h1>Video</h1>{video}" + _markdown_block("Voiceover", product_dir / "voiceover.txt") + _markdown_block("Subtitles", product_dir / "subtitles.srt")


def render_quality(product_dir: Path) -> str:
    return "<h1>Quality Report</h1>" + _markdown_block("Markdown", product_dir / "quality_report.md") + "<h2>JSON</h2>" + _pre_json(_read_json(product_dir / "quality_report.json"))


def render_manifest(product_dir: Path) -> str:
    return "<h1>Manifest</h1>" + _pre_json(_read_json(product_dir / "manifest.json"))


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{escape(title)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #1f2933; }}
    table {{ border-collapse: collapse; width: 100%; margin: 12px 0 24px; }}
    th, td {{ border: 1px solid #d7dee8; padding: 8px; vertical-align: top; }}
    th {{ background: #f3f6f9; text-align: left; }}
    nav a {{ margin-right: 12px; }}
    pre {{ background: #f6f8fa; padding: 12px; overflow: auto; white-space: pre-wrap; }}
    section {{ border-top: 1px solid #d7dee8; padding: 12px 0; }}
  </style>
</head>
<body>{body}</body>
</html>"""


def _task_nav(slug: str) -> str:
    views = ["research", "copy", "deck", "video", "quality", "manifest"]
    links = " ".join(f"<a href='/task/{escape(slug)}/{view}'>{view}</a>" for view in views)
    return f"<nav><a href='/'>Tasks</a> {links}</nav>"


def _markdown_block(title: str, path: Path) -> str:
    if not path.exists():
        return f"<h2>{escape(title)}</h2><p>{escape(path.name)} not found.</p>"
    return f"<h2>{escape(title)}</h2><pre>{escape(path.read_text(encoding='utf-8', errors='replace'))}</pre>"


def _pre_json(data: Any) -> str:
    return f"<pre>{escape(json.dumps(data, ensure_ascii=False, indent=2))}</pre>"


def _list_items(items: list[Any]) -> str:
    if not items:
        return "<p>None.</p>"
    return "<ul>" + "".join(f"<li>{escape(str(item))}</li>" for item in items) + "</ul>"


def _download_link(slug: str, filename: str, label: str) -> str:
    return f"<a download href='/artifact/{escape(slug)}/{escape(filename)}?download=1'>{escape(label)}</a>"


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _safe_product_dir(root: Path, slug: str) -> Path:
    return (root / slug).resolve()


def _is_safe_child(root: Path, child: Path) -> bool:
    try:
        child.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True
