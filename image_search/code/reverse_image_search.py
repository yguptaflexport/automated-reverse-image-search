from .core_search import run as _run_impl
from .util import build_result_path, latest_alias, configure_logger
from pathlib import Path


def run(
    image_url: str,
    output_path: str | None = None,
    headless: bool = True,
    delay_after_load: float = 2.0,
    sellers_path: str | None = None,
    include_all_scores: bool = False,
    match_threshold: float = 60.0,
    max_images: int = 60,
    log_level: str = "INFO",
    wait_timeout: int = 25,
    debug_dump_dir: str | None = None,
    compare_images_flag: bool = False,
    top_k: int = 3,
    download_timeout: int = 15,
    resolve_from_details: bool = False,
    scroll_steps: int = 5,
    scroll_pause: float = 0.6,
) -> None:
    root = Path(__file__).resolve().parents[2]
    logger = configure_logger("reverse_image_wrapper", log_level)
    out = output_path or str(build_result_path(root, "reverse_image_results", image_url))
    latest = latest_alias(root, "reverse_image_results")
    logger.info(f"Writing search results to: {out}")
    _run_impl(
        image_url=image_url,
        output_path=out,
        headless=headless,
        delay_after_load=delay_after_load,
        sellers_path=sellers_path,
        include_all_scores=include_all_scores,
        match_threshold=match_threshold,
        max_images=max_images,
        log_level=log_level,
        wait_timeout=wait_timeout,
        debug_dump_dir=debug_dump_dir,
        compare_images_flag=compare_images_flag,
        top_k=top_k,
        download_timeout=download_timeout,
        resolve_from_details=resolve_from_details,
        scroll_steps=scroll_steps,
        scroll_pause=scroll_pause,
    )
    # also write/update latest alias
    try:
        Path(latest).write_text(Path(out).read_text(encoding="utf-8"), encoding="utf-8")
        logger.info(f"Updated latest alias: {latest}")
    except Exception as e:
        logger.warning(f"Failed to update latest alias: {e}")


