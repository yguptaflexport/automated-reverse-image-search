#!/usr/bin/env python3
import argparse
import pathlib
from ..config import DEFAULT_IMAGE_URL
from . import reverse_image_search as ris


def parse_args():
    p = argparse.ArgumentParser(description="Run reverse image search with a hardcoded image URL.")
    p.add_argument("--output", help="Optional output JSON path (defaults to timestamped file in results/)")
    p.add_argument("--no-headless", action="store_true", help="Show browser UI")
    p.add_argument("--wait-timeout", type=int, default=25, help="Seconds to wait for tiles")
    p.add_argument("--scroll-steps", type=int, default=5, help="Scroll steps to trigger lazy loading")
    p.add_argument("--scroll-pause", type=float, default=0.6, help="Pause between scroll steps")
    p.add_argument("--max-images", type=int, default=60, help="Maximum tiles to extract")
    p.add_argument("--log-level", default="INFO", help="DEBUG, INFO, WARNING, ERROR")
    p.add_argument("--debug-dump-dir", help="Write HTML/screenshot dumps to this directory")
    p.add_argument("--compare-images", action="store_true", help="Enable image similarity comparison")
    p.add_argument("--top-k", type=int, default=3, help="Top K similar images to return")
    p.add_argument("--download-timeout", type=int, default=15, help="Download timeout for images/pages")
    p.add_argument("--resolve-from-details", action="store_true", help="Resolve og:image from details pages")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    ris.run(
        image_url=DEFAULT_IMAGE_URL,
        output_path=args.output,
        headless=not args.no_headless,
        delay_after_load=2.0,
        sellers_path=None,
        include_all_scores=False,
        match_threshold=60.0,
        max_images=args.max_images,
        log_level=args.log_level,
        wait_timeout=args.wait_timeout,
        debug_dump_dir=args.debug_dump_dir,
        compare_images_flag=args.compare_images,
        top_k=args.top_k,
        download_timeout=args.download_timeout,
        resolve_from_details=args.resolve_from_details,
        scroll_steps=args.scroll_steps,
        scroll_pause=args.scroll_pause,
    )


