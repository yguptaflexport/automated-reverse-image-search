import logging
import re
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import tldextract


def configure_logger(name: str, level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = logging.Formatter("[%(levelname)s] %(message)s")
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger


def timestamp_str() -> str:
    return time.strftime("%Y%m%d_%H%M%S")


def slug_from_url(url: str) -> str:
    try:
        p = urlparse(url)
        host = p.netloc or p.path
        extracted = tldextract.extract(host)
        domain = f"{extracted.domain}.{extracted.suffix}" if extracted.suffix else host
        tail = Path(p.path).name or extracted.domain
        slug = f"{domain}-{tail}"
        slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", slug)
        return slug.strip("-").lower()
    except Exception:
        return "unknown"


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def results_dir(root: Path, subdir: str = "") -> Path:
    base = root / "image_search" / "results"
    if subdir:
        d = base / subdir
    else:
        d = base
    ensure_dir(d)
    return d


def build_result_path(root: Path, stage: str, url: str, suffix: str = ".json") -> Path:
    ts = timestamp_str()
    slug = slug_from_url(url)
    # map stage -> subfolder
    sub = "search" if stage.startswith("reverse_image_results") else \
          "compare" if stage.startswith("comparison_results") else \
          "match" if stage.startswith("seller_recommendations") else ""
    return results_dir(root, sub) / f"{stage}_{ts}_{slug}{suffix}"


def latest_alias(root: Path, stage: str) -> Path:
    sub = "search" if stage.startswith("reverse_image_results") else \
          "compare" if stage.startswith("comparison_results") else \
          "match" if stage.startswith("seller_recommendations") else ""
    return results_dir(root, sub) / f"{stage}_latest.json"


