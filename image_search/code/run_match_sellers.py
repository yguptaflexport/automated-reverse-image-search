#!/usr/bin/env python3
import argparse
import csv
import json
import pathlib
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import tldextract
from difflib import SequenceMatcher
from .util import build_result_path, latest_alias, configure_logger


def get_registrable_domain(value: str) -> str:
    if not value:
        return ""
    try:
        host = value
        if "://" in value:
            host = urlparse(value).netloc or urlparse(value).path
        extracted = tldextract.extract(host)
        if extracted.suffix:
            return f"{extracted.domain}.{extracted.suffix}".lower()
        return host.lower()
    except Exception:
        return value.lower()


def normalize_text(text: str) -> str:
    import re
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def token_set(text: str) -> set:
    return {t for t in normalize_text(text).split() if len(t) > 2}


def string_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio()


def load_sellers_org_csv(path: pathlib.Path, logger) -> List[Dict[str, object]]:
    sellers: List[Dict[str, object]] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            org_id = (row.get("organizationId") or "").strip()
            business_name = (row.get("businessName") or "").strip()
            public_email = (row.get("publicEmail") or "").strip()
            shop_domain = (row.get("shopDomain") or "").strip()
            if not org_id or not business_name:
                continue
            domains: List[str] = []
            reg_shop = get_registrable_domain(shop_domain) if shop_domain else ""
            if reg_shop:
                domains.append(reg_shop)
            if "@" in public_email:
                email_domain = public_email.split("@")[-1]
                reg_email = get_registrable_domain(email_domain)
                if reg_email and reg_email not in domains:
                    domains.append(reg_email)
            sellers.append({
                "organizationId": org_id,
                "businessName": business_name,
                "publicEmail": public_email,
                "shopDomain": shop_domain,
                "domains": domains,
            })
    logger.info(f"Loaded {len(sellers)} sellers from {path}")
    return sellers


def extract_result_domains(record: Dict[str, object]) -> List[str]:
    domains: List[str] = []
    link = record.get("tile_link") or ""
    if isinstance(link, str):
        reg = get_registrable_domain(link)
        if reg:
            domains.append(reg)
    details = record.get("details") or {}
    if isinstance(details, dict):
        for href in details.get("links", []) or []:
            if not isinstance(href, str):
                continue
            reg = get_registrable_domain(href)
            if reg and reg not in domains:
                domains.append(reg)
    img_src = record.get("img_src") or ""
    if isinstance(img_src, str) and img_src.startswith("http"):
        reg = get_registrable_domain(img_src)
        if reg and reg not in domains:
            domains.append(reg)
    return domains


def score_result_against_seller(result: Dict[str, object], seller: Dict[str, object]) -> Tuple[float, List[str]]:
    reasons: List[str] = []
    score = 0.0
    result_domains = extract_result_domains(result)
    seller_domains: List[str] = seller.get("domains", []) or []
    domain_points = 0.0
    for rd in result_domains:
        if rd in seller_domains:
            domain_points = max(domain_points, 70.0)
            reasons.append(f"exact domain match: {rd}")
        else:
            for sd in seller_domains:
                if sd and (rd.endswith(sd) or sd in (result.get("tile_link") or "")):
                    domain_points = max(domain_points, 50.0)
                    reasons.append(f"related domain: result={rd} seller={sd}")
    score += domain_points
    title = (result.get("details", {}) or {}).get("heading") or ""
    if not title:
        title = result.get("aria_label") or ""
    haystack = f"{title}"
    name = seller.get("businessName") or ""
    presence_points = 0.0
    similarity_points = 0.0
    if name:
        if normalize_text(name) and normalize_text(name) in normalize_text(haystack):
            presence_points = max(presence_points, 15.0)
            reasons.append("name appears in title/label")
        overlap = token_set(name) & token_set(haystack)
        if overlap:
            presence_points = max(presence_points, 10.0 + min(10.0, len(overlap) * 2.0))
            reasons.append(f"token overlap: {', '.join(sorted(list(overlap))[:5])}")
        sim = string_similarity(name, haystack)
        similarity_points = max(similarity_points, 30.0 * sim)
    score += min(30.0, presence_points + similarity_points)
    score = max(0.0, min(100.0, score))
    return score, reasons[:5]


def attach_best_sellers(matches: List[Dict[str, object]], sellers: List[Dict[str, object]], threshold: float, logger) -> List[Dict[str, object]]:
    enriched: List[Dict[str, object]] = []
    for rec in matches:
        best = None
        for s in sellers:
            sc, reasons = score_result_against_seller(rec, s)
            if best is None or sc > best["score"]:
                best = {
                    "organizationId": s.get("organizationId"),
                    "businessName": s.get("businessName"),
                    "score": round(sc, 2),
                    "reasons": reasons,
                }
        if best:
            out = dict(rec)
            out["matched_organizationId"] = best["organizationId"]
            out["matched_businessName"] = best["businessName"]
            out["match_score"] = best["score"]
            out["match_reasons"] = best["reasons"]
            out["is_recommended"] = best["score"] >= threshold
            enriched.append(out)
    enriched.sort(key=lambda r: (r.get("similarity_score", 0.0), r.get("match_score", 0.0)), reverse=True)
    logger.info(f"Annotated {len(enriched)} results with seller matches")
    return enriched


def parse_args() -> argparse.Namespace:
    root = pathlib.Path(__file__).resolve().parents[2]
    p = argparse.ArgumentParser(description="Match comparison results to best sellers.")
    p.add_argument("--comparison-file", help="Path to comparison_results.json (defaults to latest).")
    p.add_argument("--sellers-file", default=str(root / "image_search" / "constants" / "sellers_example.csv"), help="Path to sellers CSV (organization schema)")
    p.add_argument("--match-threshold", type=float, default=60.0, help="Score threshold to mark as recommended")
    p.add_argument("--output", help="Optional output path (defaults to results/match/seller_recommendations_TIMESTAMP_SLUG.json)")
    p.add_argument("--log-level", default="INFO", help="DEBUG, INFO, WARNING, ERROR")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    logger = configure_logger("seller_match", args.log_level)

    root = pathlib.Path(__file__).resolve().parents[2]
    comp_path = pathlib.Path(args.comparison_file) if args.comparison_file else latest_alias(root, "comparison_results")
    sellers_path = pathlib.Path(args.sellers_file)

    logger.info(f"Reading comparison file: {comp_path}")
    comp = json.loads(comp_path.read_text(encoding="utf-8"))
    top_matches = (comp.get("comparison_summary") or {}).get("top_matches", [])
    sellers = load_sellers_org_csv(sellers_path, logger)

    enriched = attach_best_sellers(top_matches, sellers, threshold=args.match_threshold, logger=logger)

    payload = {
        "image_url": comp.get("image_url"),
        "threshold": args.match_threshold,
        "recommendations": enriched,
    }
    base_url = comp.get("image_url") or (top_matches[0].get("tile_link") if top_matches else "")
    out_path = pathlib.Path(args.output) if args.output else build_result_path(root, "seller_recommendations", base_url or "")
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    latest = latest_alias(root, "seller_recommendations")
    try:
        latest.write_text(out_path.read_text(encoding="utf-8"), encoding="utf-8")
    except Exception:
        pass
    print(f"Wrote seller recommendations to: {out_path}")


