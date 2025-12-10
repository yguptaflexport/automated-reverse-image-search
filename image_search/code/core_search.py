#!/usr/bin/env python3
"""
Reverse Image Search automation and result enrichment.
"""
import json
import sys
import time
from collections import Counter
from typing import List, Dict, Optional
from urllib.parse import urlparse
import re
import logging
from pathlib import Path

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.keys import Keys
import tldextract
from .image_compare import compare_images


def setup_webdriver(headless: bool = True, user_agent: Optional[str] = None, logger: Optional[logging.Logger] = None) -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--lang=en-US,en")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    if user_agent:
        options.add_argument(f"--user-agent={user_agent}")
    try:
        if logger:
            logger.info(f"Initializing Chrome WebDriver (headless={headless})")
        driver = webdriver.Chrome(options=options)
    except WebDriverException as e:
        raise RuntimeError(f"Failed to initialize Chrome WebDriver: {e}") from e
    return driver


def navigate_via_imghp_lens(driver: webdriver.Chrome, image_url: str, logger: Optional[logging.Logger] = None, timeout: int = 25) -> None:
    images_url = "https://www.google.com/imghp?sbi=1"
    if logger:
        logger.info(f"Navigating to Images: {images_url}")
    driver.get(images_url)
    lens_btn_xpath = "//div[@data-base-lens-url]"
    if logger:
        logger.info("Waiting for Lens entrypoint button")
    lens_btn = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.XPATH, lens_btn_xpath))
    )
    lens_btn.click()
    if logger:
        logger.info("Clicked Lens entrypoint")
    input_xpath = "(" \
                  "//input[contains(@placeholder,'Paste image link') and not(@disabled)] | " \
                  "//textarea[contains(@placeholder,'Paste image link') and not(@disabled)] | " \
                  "//input[@aria-label='Paste image link'] | " \
                  "//textarea[@aria-label='Paste image link']" \
                  ")[1]"
    if logger:
        logger.info("Waiting for 'Paste image link' input")
    url_input = WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((By.XPATH, input_xpath))
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", url_input)
    try:
        url_input.click()
    except Exception:
        pass
    try:
        modifier = Keys.COMMAND if sys.platform == "darwin" else Keys.CONTROL
        url_input.send_keys(modifier, "a")
        url_input.send_keys(Keys.BACK_SPACE)
    except Exception:
        pass
    url_input.send_keys(image_url)
    if logger:
        logger.info("Pasted image URL")
    submit_xpath = "(" \
                   "//*[contains(@placeholder,'Paste image link')]/following-sibling::div//*[self::button or @role='button'] | " \
                   "//*[contains(@placeholder,'Paste image link')]/following-sibling::div[1]" \
                   ")[1]"
    if logger:
        logger.info("Waiting for submit button next to input")
    submit_btn = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, submit_xpath))
    )
    try:
        WebDriverWait(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, submit_xpath)))
        submit_btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", submit_btn)
    if logger:
        logger.info("Submitted image URL to start search")


def extract_domain(url: str) -> str:
    try:
        parsed = urlparse(url)
        return parsed.netloc.lower()
    except Exception:
        return ""


def get_registrable_domain(value: str) -> str:
    if not value:
        return ""
    try:
        candidate = value
        if "://" not in candidate:
            candidate = f"http://{candidate}"
        parsed = urlparse(candidate)
        host = parsed.netloc or parsed.path
        extracted = tldextract.extract(host)
        if extracted.suffix:
            return f"{extracted.domain}.{extracted.suffix}".lower()
        return host.lower()
    except Exception:
        return value.lower()


def parse_srcset_best(srcset: Optional[str]) -> str:
    if not srcset:
        return ""
    best_url = ""
    best_size = -1
    parts = [p.strip() for p in srcset.split(",") if p.strip()]
    for part in parts:
        tokens = part.split()
        if not tokens:
            continue
        url = tokens[0]
        size = 0
        if len(tokens) > 1:
            s = tokens[1]
            try:
                if s.endswith("w"):
                    size = int(s[:-1])
                elif s.endswith("x"):
                    size = int(float(s[:-1]) * 1000)
            except Exception:
                size = 0
        if size >= best_size:
            best_size = size
            best_url = url
    return best_url


def choose_image_src(img_el: BeautifulSoup) -> str:
    src = img_el.get("src") or ""
    srcset = img_el.get("srcset") or ""
    if src and src.startswith("http"):
        return src
    best = parse_srcset_best(srcset)
    if best and best.startswith("http"):
        return best
    for attr in ("data-iurl", "data-ll-src", "data-src"):
        v = img_el.get(attr)
        if v and v.startswith("http"):
            return v
    return src or ""


def force_lazyload_scroll(driver: webdriver.Chrome, steps: int = 5, pause_seconds: float = 0.6, logger: Optional[logging.Logger] = None) -> None:
    try:
        viewport = driver.execute_script("return window.innerHeight || 800;")
        delta = int(max(300, viewport * 0.8))
        for i in range(max(0, steps)):
            driver.execute_script("window.scrollBy(0, arguments[0]);", delta)
            if logger:
                logger.debug(f"Scrolled step {i+1}/{steps}")
            time.sleep(max(0.1, pause_seconds))
        driver.execute_script("window.scrollTo(0, 0);")
        if logger:
            logger.debug("Scrolled back to top")
    except Exception as e:
        if logger:
            logger.warning(f"Scroll failed: {e}")


def configure_logging(level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger("reverse_image")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        fmt = logging.Formatter("[%(levelname)s] %(message)s")
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger


def debug_dump(driver: webdriver.Chrome, html: str, dump_dir: Optional[str], label: str, logger: Optional[logging.Logger] = None) -> None:
    if not dump_dir:
        return
    try:
        d = Path(dump_dir)
        d.mkdir(parents=True, exist_ok=True)
        html_path = d / f"{label}.html"
        png_path = d / f"{label}.png"
        html_path.write_text(html, encoding="utf-8")
        driver.save_screenshot(str(png_path))
        if logger:
            logger.info(f"Saved debug HTML to {html_path}")
            logger.info(f"Saved debug screenshot to {png_path}")
    except Exception as e:
        if logger:
            logger.warning(f"Failed to write debug dump: {e}")


def summarize_results(results: List[Dict[str, str]]) -> Dict[str, object]:
    domains = [r.get("registrable_domain", "") or r.get("domain", "") for r in results if r.get("domain")]
    domain_counts = Counter(domains)
    top_domains = domain_counts.most_common(5)
    titles = [r.get("product_name", "") for r in results if r.get("product_name")]
    return {
        "total_results": len(results),
        "top_domains": [{"domain": d, "count": c} for d, c in top_domains],
        "sample_titles": titles[:5],
    }


def run(
    image_url: str,
    output_path: str,
    headless: bool = True,
    delay_after_load: float = 2.0,
    sellers_path: Optional[str] = None,
    include_all_scores: bool = False,
    match_threshold: float = 60.0,
    max_images: int = 60,
    log_level: str = "INFO",
    wait_timeout: int = 25,
    debug_dump_dir: Optional[str] = None,
    compare_images_flag: bool = False,
    top_k: int = 3,
    download_timeout: int = 15,
    resolve_from_details: bool = False,
    scroll_steps: int = 5,
    scroll_pause: float = 0.6,
) -> None:
    logger = configure_logging(log_level)
    driver = setup_webdriver(headless=headless, user_agent=None, logger=logger)
    try:
        navigate_via_imghp_lens(driver, image_url, logger=logger, timeout=wait_timeout)
        WebDriverWait(driver, wait_timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.kb0PBd.cvP2Ce img"))
        )
        time.sleep(delay_after_load)
        page_html = driver.page_source
        debug_dump(driver, page_html, debug_dump_dir, "after_wait", logger)
        force_lazyload_scroll(driver, steps=scroll_steps, pause_seconds=scroll_pause, logger=logger)
        page_html = driver.page_source
        debug_dump(driver, page_html, debug_dump_dir, "after_scroll", logger)
        image_tiles = []
        try:
            soup = BeautifulSoup(page_html, "html.parser")
            seen_srcs = set()
            tiles = soup.select("div.kb0PBd.cvP2Ce")
            for tile in tiles:
                label_el = tile.find(attrs={"aria-label": True})
                aria_label = label_el.get("aria-label") if label_el else ""
                img_el = tile.find("img")
                if not img_el:
                    continue
                resolved_src = choose_image_src(img_el)
                alt = img_el.get("alt") or ""
                if not resolved_src or resolved_src in seen_srcs:
                    continue
                seen_srcs.add(resolved_src)
                anchor = tile.find("a", href=True)
                link = anchor["href"] if anchor else ""
                vhid = tile.get("data-vhid") or (label_el.get("data-vhid") if label_el else "") or img_el.get("id") or ""
                details_container = tile.find_next_sibling("div", class_="kb0PBd")
                details_heading = ""
                details_text = ""
                details_links = []
                if details_container:
                    heading_el = details_container.find(attrs={"role": "heading"})
                    if heading_el:
                        details_heading = heading_el.get_text(" ", strip=True)
                    try:
                        details_text = " ".join(details_container.stripped_strings)
                        if len(details_text) > 2000:
                            details_text = details_text[:2000] + "…"
                    except Exception:
                        details_text = ""
                    for a in details_container.find_all("a", href=True):
                        href = a.get("href")
                        if href and href not in details_links:
                            details_links.append(href)
                    if not link and details_links:
                        link = details_links[0]
                image_tiles.append({
                    "aria_label": aria_label or alt,
                    "img_src": resolved_src,
                    "alt": alt,
                    "tile_link": link,
                    "vhid": vhid,
                    "details": {
                        "heading": details_heading,
                        "text": details_text,
                        "links": details_links,
                    },
                })
                if len(image_tiles) >= max_images:
                    break
        except Exception:
            image_tiles = []
        logger.info(f"Extracted {len(image_tiles)} image tiles")

        payload = {
            "image_url": image_url,
            "image_results": image_tiles,
        }
        if compare_images_flag:
            comp = compare_images(
                original_url=image_url,
                records=image_tiles.copy(),
                top_k=top_k,
                download_timeout=download_timeout,
                resolve_from_details=resolve_from_details,
                logger=logger,
            )
            payload["comparison_summary"] = {
                "top_k": top_k,
                "top_matches": comp.get("top_matches", []),
                "error": comp.get("error"),
            }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        logger.info(f"Wrote output JSON to {output_path}")

        if image_tiles:
            print(f"\nExtracted {len(image_tiles)} image tiles. First 5:")
            for it in image_tiles[:5]:
                lbl = (it.get("aria_label") or it.get("alt") or "").strip()
                if len(lbl) > 80:
                    lbl = lbl[:80] + "…"
                src_disp = it.get("img_src", "")
                if src_disp.startswith("data:"):
                    src_disp = "data-uri"
                else:
                    src_disp = src_disp[:100]
                print(f"- img: {src_disp}")
                if lbl:
                    print(f"  label: {lbl}")
                if it.get("tile_link"):
                    print(f"  link: {it.get('tile_link')}")
        print(f"\nSaved full results to: {output_path}")
    finally:
        driver.quit()
        if logger:
            logger.info("Closed browser")
