from __future__ import annotations

from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from sales_agent.schemas.config import ProductConfig
from sales_agent.skills.product_research.extractor import SourceDocument


def collect_source_documents(config: ProductConfig, raw_dir: Path | None = None) -> tuple[list[SourceDocument], list[str]]:
    documents: list[SourceDocument] = []
    warnings: list[str] = []

    for index, text in enumerate(config.reference_texts, start=1):
        source_id = f"reference_text_{index}"
        documents.append(SourceDocument(source_id=source_id, text=text, url=source_id))
        if raw_dir:
            _write_raw(raw_dir, f"{source_id}.txt", text)

    for index, url in enumerate(config.reference_urls, start=1):
        source_id = f"reference_url_{index}"
        try:
            text = fetch_url_text(url)
            documents.append(SourceDocument(source_id=source_id, text=text, url=url))
            if raw_dir:
                _write_raw(raw_dir, f"{source_id}.txt", text)
        except URLError as exc:
            warnings.append(f"Could not fetch {url}: {exc.reason}")
        except OSError as exc:
            warnings.append(f"Could not fetch {url}: {exc}")

    return documents, warnings


def fetch_url_text(url: str, timeout: int = 10) -> str:
    request = Request(url, headers={"User-Agent": "sales-agent/0.1"})
    with urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get("content-type", "")
        charset = "utf-8"
        if "charset=" in content_type:
            charset = content_type.split("charset=", 1)[1].split(";", 1)[0].strip()
        body = response.read(1_000_000)
    return body.decode(charset, errors="replace")


def _write_raw(raw_dir: Path, name: str, text: str) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / name).write_text(text, encoding="utf-8")
