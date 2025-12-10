#!/usr/bin/env python3
import argparse
import json
import pathlib
from .util import build_result_path, latest_alias, configure_logger
from .image_compare import compare_images


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run image comparison on an existing results JSON.")
    p.add_argument("--results-file", help="Path to reverse_image_results.json (defaults to latest).")
    p.add_argument("--output", help="Optional output path (defaults to results/compare/comparison_results_TIMESTAMP_SLUG.json)")
    p.add_argument("--top-k", type=int, default=3, help="Top K similar images to return")
    p.add_argument("--download-timeout", type=int, default=15, help="HTTP timeout for image/page downloads")
    p.add_argument(
        "--resolve-from-details",
        action="store_true",
        help="Try resolving a better image URL from details links (og:image).",
    )
    p.add_argument("--log-level", default="INFO", help="DEBUG, INFO, WARNING, ERROR")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    logger = configure_logger("compare", args.log_level)

    root = pathlib.Path(__file__).resolve().parents[2]
    results_path = pathlib.Path(args.results_file) if args.results_file else latest_alias(root, "reverse_image_results")
    logger.info(f"Reading reverse image results from: {results_path}")
    data = json.loads(results_path.read_text(encoding="utf-8"))

    original_url = data.get("image_url", "")
    records = data.get("image_results", [])

    if not original_url or not isinstance(records, list):
        raise SystemExit("Invalid results file: missing image_url or image_results")

    result = compare_images(
        original_url=original_url,
        records=records,
        top_k=args.top_k,
        download_timeout=args.download_timeout,
        resolve_from_details=args.resolve_from_details,
        logger=logger,
    )

    payload = {
        "image_url": original_url,
        "top_k": args.top_k,
        "comparison_summary": result,
    }
    out_path = pathlib.Path(args.output) if args.output else build_result_path(root, "comparison_results", original_url)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    latest = latest_alias(root, "comparison_results")
    try:
        latest.write_text(out_path.read_text(encoding="utf-8"), encoding="utf-8")
    except Exception:
        pass
    print(f"Wrote comparison summary to: {out_path}")


