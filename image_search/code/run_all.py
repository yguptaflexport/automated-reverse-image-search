#!/usr/bin/env python3
import argparse
import sys
import time
import pathlib

from ..config import DEFAULT_IMAGE_URL
from . import reverse_image_search as search_runner
from .util import results_dir, latest_alias, configure_logger


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run search → compare → match sellers end-to-end.")
    p.add_argument("--delay-seconds", type=float, default=2.0, help="Delay between steps.")
    p.add_argument("--no-headless", action="store_true", help="Show browser UI")
    p.add_argument("--log-level", default="INFO", help="DEBUG, INFO, WARNING, ERROR.")
    p.add_argument("--top-k", type=int, default=3, help="Top K similar images.")
    p.add_argument("--resolve-from-details", action="store_true", help="Resolve og:image from details pages.")
    p.add_argument("--match-threshold", type=float, default=60.0, help="Seller match threshold.")
    p.add_argument("--sellers-file", default=str(pathlib.Path(__file__).resolve().parents[2] / "image_search" / "constants" / "sellers_example.csv"))
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    root = pathlib.Path(__file__).resolve().parents[2]
    logger = configure_logger("run_all", args.log_level)

    # 1) Search
    logger.info("Step 1/3: Reverse image search starting")
    search_runner.run(
        image_url=DEFAULT_IMAGE_URL,
        output_path=None,
        headless=not args.no_headless,
        delay_after_load=2.0,
        sellers_path=None,
        include_all_scores=False,
        match_threshold=60.0,
        max_images=100,
        log_level=args.log_level,
        wait_timeout=35,
        debug_dump_dir=str(results_dir(root, "debug_dumps")),
        compare_images_flag=False,
        top_k=args.top_k,
        download_timeout=15,
        resolve_from_details=args.resolve_from_details,
        scroll_steps=8,
        scroll_pause=0.7,
    )
    logger.info("Step 1/3: Reverse image search completed")

    time.sleep(args.delay_seconds)

    # 2) Compare
    logger.info("Step 2/3: Image comparison starting")
    import runpy
    # Set up sys.argv to pass arguments to run_compare
    old_argv = sys.argv[:]
    try:
        compare_args = ["run_compare"]
        if args.top_k:
            compare_args.extend(["--top-k", str(args.top_k)])
        if args.resolve_from_details:
            compare_args.append("--resolve-from-details")
        compare_args.extend(["--log-level", args.log_level])
        sys.argv = compare_args
        runpy.run_module("image_search.code.run_compare", run_name="__main__")
    finally:
        sys.argv = old_argv
    logger.info("Step 2/3: Image comparison completed")

    time.sleep(args.delay_seconds)

    # 3) Match sellers
    logger.info("Step 3/3: Seller matching starting")
    try:
        match_args = ["run_match_sellers"]
        match_args.extend(["--match-threshold", str(args.match_threshold)])
        match_args.extend(["--sellers-file", args.sellers_file])
        match_args.extend(["--log-level", args.log_level])
        sys.argv = match_args
        runpy.run_module("image_search.code.run_match_sellers", run_name="__main__")
    finally:
        sys.argv = old_argv
    logger.info("Step 3/3: Seller matching completed")


