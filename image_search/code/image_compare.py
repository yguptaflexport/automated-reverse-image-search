import base64
import io
import logging
from typing import List, Dict, Optional, Tuple

import requests
from PIL import Image
import imagehash
from bs4 import BeautifulSoup


def download_bytes(url: str, timeout: int = 15, logger: Optional[logging.Logger] = None) -> Optional[bytes]:
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome Safari",
            "Accept": "*/*",
        }
        resp = requests.get(url, timeout=timeout, headers=headers, stream=True)
        resp.raise_for_status()
        content = resp.content
        if logger:
            logger.debug(f"Downloaded {len(content)} bytes from {url}")
        return content
    except Exception as e:
        if logger:
            logger.debug(f"Failed to download {url}: {e}")
        return None


def open_image(image_bytes: bytes) -> Optional[Image.Image]:
    try:
        bio = io.BytesIO(image_bytes)
        img = Image.open(bio)
        try:
            img.seek(0)
        except Exception:
            pass
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        return img
    except Exception:
        return None


def compute_phash(img: Image.Image) -> Optional[imagehash.ImageHash]:
    try:
        return imagehash.phash(img)
    except Exception:
        return None


def hash_distance_to_confidence(distance: int, hash_bits: int = 64) -> float:
    d = max(0, min(hash_bits, distance))
    return round((1.0 - (d / float(hash_bits))) * 100.0, 2)


def decode_data_uri(data_uri: str) -> Optional[bytes]:
    """Decode a data URI (data:image/...;base64,...) to bytes."""
    try:
        if not data_uri.startswith("data:"):
            return None
        # Format: data:image/jpeg;base64,<base64_data>
        header, encoded = data_uri.split(",", 1)
        if "base64" in header:
            return base64.b64decode(encoded)
        return None
    except Exception:
        return None


def pick_download_url_for_record(rec: Dict[str, object], resolve_from_details: bool, resolve_timeout: int, logger: Optional[logging.Logger]) -> Tuple[Optional[str], Optional[bytes]]:
    """
    Returns (url, data_bytes) tuple.
    - If url is not None, download from that URL.
    - If url is None but data_bytes is not None, use the decoded data URI directly.
    - If both are None, skip this record.
    """
    img_src = rec.get("img_src") or ""
    
    # Priority 1: Direct HTTP(S) URL
    if isinstance(img_src, str) and img_src.startswith("http"):
        if logger:
            logger.debug(f"Using direct img_src URL: {img_src[:80]}...")
        return img_src, None
    
    # Priority 2: Data URI - decode it directly
    if isinstance(img_src, str) and img_src.startswith("data:image"):
        data_bytes = decode_data_uri(img_src)
        if data_bytes:
            if logger:
                logger.debug(f"Decoded data URI, {len(data_bytes)} bytes")
            return None, data_bytes
    
    # Priority 3: Try to resolve from tile_link (most relevant for product pages)
    tile_link = rec.get("tile_link") or ""
    if isinstance(tile_link, str) and tile_link.startswith("http"):
        if logger:
            logger.debug(f"Attempting to resolve image from tile_link: {tile_link}")
        html_bytes = download_bytes(tile_link, timeout=resolve_timeout, logger=logger)
        if html_bytes:
            try:
                soup = BeautifulSoup(html_bytes, "html.parser")
                # Try multiple meta tags for og:image
                og = (soup.find("meta", attrs={"property": "og:image"}) or 
                      soup.find("meta", attrs={"name": "og:image"}) or
                      soup.find("meta", attrs={"property": "og:image:url"}))
                if og:
                    content = og.get("content")
                    if content and content.startswith("http"):
                        if logger:
                            logger.debug(f"Found og:image from tile_link: {content[:80]}...")
                        return content, None
                # Also try to find a main product image in common e-commerce patterns
                img_tags = soup.find_all("img", src=True)
                for img in img_tags:
                    src = img.get("src") or ""
                    if src.startswith("http") and any(keyword in src.lower() for keyword in ["product", "cdn", "shop", "image"]):
                        if logger:
                            logger.debug(f"Found product image from tile_link: {src[:80]}...")
                        return src, None
            except Exception as e:
                if logger:
                    logger.debug(f"Failed to parse tile_link HTML: {e}")
    
    # Priority 4: Try details.links if resolve_from_details is enabled
    if resolve_from_details:
        details = rec.get("details") or {}
        links = details.get("links") or []
        for url in links:
            if not isinstance(url, str) or not url.startswith("http"):
                continue
            if logger:
                logger.debug(f"Attempting to resolve from details link: {url}")
            html_bytes = download_bytes(url, timeout=resolve_timeout, logger=logger)
            if not html_bytes:
                continue
            try:
                soup = BeautifulSoup(html_bytes, "html.parser")
                og = (soup.find("meta", attrs={"property": "og:image"}) or 
                      soup.find("meta", attrs={"name": "og:image"}))
                if og:
                    content = og.get("content")
                    if content and content.startswith("http"):
                        if logger:
                            logger.debug(f"Found og:image from details link: {content[:80]}...")
                        return content, None
            except Exception:
                continue
    
    return None, None


def compare_images(original_url: str, records: List[Dict[str, object]], top_k: int, download_timeout: int, resolve_from_details: bool, logger: Optional[logging.Logger]) -> Dict[str, object]:
    if logger:
        logger.info("Starting image comparison")
        logger.info(f"Original image: {original_url}")
        logger.info(f"Candidate records: {len(records)}")
    orig_bytes = download_bytes(original_url, timeout=download_timeout, logger=logger)
    if not orig_bytes:
        return {"error": "failed_to_download_original", "top_matches": []}
    orig_img = open_image(orig_bytes)
    if not orig_img:
        return {"error": "failed_to_open_original", "top_matches": []}
    orig_hash = compute_phash(orig_img)
    if orig_hash is None:
        return {"error": "failed_to_hash_original", "top_matches": []}

    scored: List[Dict[str, object]] = []
    processed = 0
    skipped = 0
    for rec in records:
        processed += 1
        aria_label = rec.get("aria_label") or rec.get("alt") or f"Record {processed}"
        if logger and processed % 10 == 0:
            logger.info(f"Comparing candidate {processed}/{len(records)}")
        
        url, data_bytes = pick_download_url_for_record(rec, resolve_from_details=resolve_from_details, resolve_timeout=download_timeout, logger=logger)
        
        # Get image bytes: either from URL download or decoded data URI
        if url:
            cand_bytes = download_bytes(url, timeout=download_timeout, logger=logger)
            if not cand_bytes:
                skipped += 1
                if logger:
                    logger.debug(f"Skipped {aria_label[:50]}... - failed to download from URL")
                continue
            rec["download_url_used"] = url
        elif data_bytes:
            cand_bytes = data_bytes
            rec["download_url_used"] = "data:uri (decoded)"
        else:
            skipped += 1
            if logger:
                logger.debug(f"Skipped {aria_label[:50]}... - no valid image source")
            continue
        
        cand_img = open_image(cand_bytes)
        if not cand_img:
            skipped += 1
            if logger:
                logger.debug(f"Skipped {aria_label[:50]}... - failed to open image")
            continue
        
        cand_hash = compute_phash(cand_img)
        if cand_hash is None:
            skipped += 1
            if logger:
                logger.debug(f"Skipped {aria_label[:50]}... - failed to compute hash")
            continue
        
        dist = int(orig_hash - cand_hash)
        score = hash_distance_to_confidence(dist, hash_bits=64)
        rec["hash_distance"] = dist
        rec["similarity_score"] = score
        scored.append(rec)
        
        if logger:
            logger.debug(f"Processed: {aria_label[:50]}... score={score:.2f} distance={dist}")
    
    if logger:
        logger.info(f"Successfully compared {len(scored)}/{len(records)} images ({skipped} skipped)")

    scored.sort(key=lambda r: r.get("similarity_score", 0.0), reverse=True)
    top = scored[:max(0, top_k)]
    if logger:
        logger.info(f"Computed top {len(top)} matches")
        for i, r in enumerate(top, 1):
            logger.info(f"#{i} score={r.get('similarity_score')} url={r.get('download_url_used','')}")
    return {"top_matches": top}

