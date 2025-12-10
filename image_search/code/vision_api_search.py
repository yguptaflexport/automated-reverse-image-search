#!/usr/bin/env python3
"""
Alternative implementation using Google Cloud Vision API for reverse image search.
This uses the Web Detection feature which finds similar images on the web.
"""
import base64
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional

from google.cloud import vision
from google.oauth2 import service_account
import requests


def setup_vision_client(credentials_path: Optional[str] = None) -> vision.ImageAnnotatorClient:
    """
    Set up Google Cloud Vision API client.
    
    Args:
        credentials_path: Path to service account JSON key file.
                         If None, uses default credentials from environment.
    
    Returns:
        vision.ImageAnnotatorClient instance
    """
    if credentials_path:
        credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/cloud-vision']
        )
        client = vision.ImageAnnotatorClient(credentials=credentials)
    else:
        # Uses GOOGLE_APPLICATION_CREDENTIALS env var or default credentials
        client = vision.ImageAnnotatorClient()
    return client


def download_image_bytes(url: str, timeout: int = 15) -> Optional[bytes]:
    """Download image from URL."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
        resp = requests.get(url, timeout=timeout, headers=headers)
        resp.raise_for_status()
        return resp.content
    except Exception:
        return None


def reverse_search_via_vision_api(
    image_url: str,
    credentials_path: Optional[str] = None,
    logger: Optional[logging.Logger] = None
) -> Dict[str, object]:
    """
    Perform reverse image search using Google Cloud Vision API Web Detection.
    
    Args:
        image_url: URL of the image to search
        credentials_path: Path to Google Cloud service account JSON key
        logger: Optional logger instance
    
    Returns:
        Dictionary with web detection results including:
        - full_matching_images: Exact matches
        - partial_matching_images: Partial matches  
        - pages_with_matching_images: Pages containing the image
        - visually_similar_images: Visually similar images
    """
    if logger:
        logger.info(f"Downloading image from: {image_url}")
    
    # Download image
    image_bytes = download_image_bytes(image_url)
    if not image_bytes:
        return {"error": "failed_to_download_image", "results": []}
    
    if logger:
        logger.info(f"Image downloaded: {len(image_bytes)} bytes")
    
    # Set up Vision API client
    try:
        client = setup_vision_client(credentials_path)
    except Exception as e:
        if logger:
            logger.error(f"Failed to initialize Vision API client: {e}")
        return {"error": "failed_to_initialize_client", "message": str(e), "results": []}
    
    # Create Vision API image object
    image = vision.Image(content=image_bytes)
    
    # Perform web detection
    if logger:
        logger.info("Calling Vision API Web Detection...")
    
    try:
        response = client.web_detection(image=image)
        web_detection = response.web_detection
        
        if response.error.message:
            if logger:
                logger.error(f"Vision API error: {response.error.message}")
            return {"error": "vision_api_error", "message": response.error.message, "results": []}
        
        # Extract results
        results = []
        
        # Full matching images (exact matches)
        if web_detection.full_matching_images:
            for img in web_detection.full_matching_images:
                results.append({
                    "type": "full_match",
                    "url": img.url,
                    "score": 1.0,  # Exact match
                })
        
        # Partial matching images
        if web_detection.partial_matching_images:
            for img in web_detection.partial_matching_images:
                results.append({
                    "type": "partial_match",
                    "url": img.url,
                    "score": 0.8,  # Partial match
                })
        
        # Visually similar images
        if web_detection.visually_similar_images:
            for img in web_detection.visually_similar_images:
                results.append({
                    "type": "visually_similar",
                    "url": img.url,
                    "score": 0.6,  # Similar
                })
        
        # Pages with matching images
        pages = []
        if web_detection.pages_with_matching_images:
            for page in web_detection.pages_with_matching_images:
                pages.append({
                    "url": page.url,
                    "page_title": page.page_title if hasattr(page, 'page_title') else "",
                })
        
        if logger:
            logger.info(f"Found {len(results)} image matches and {len(pages)} pages")
        
        return {
            "image_url": image_url,
            "full_matches": len([r for r in results if r["type"] == "full_match"]),
            "partial_matches": len([r for r in results if r["type"] == "partial_match"]),
            "similar_images": len([r for r in results if r["type"] == "visually_similar"]),
            "image_results": results,
            "pages_with_images": pages,
        }
        
    except Exception as e:
        if logger:
            logger.error(f"Vision API call failed: {e}")
        return {"error": "api_call_failed", "message": str(e), "results": []}


def compare_approaches():
    """
    Comparison of Selenium vs Vision API approaches.
    """
    comparison = {
        "selenium_approach": {
            "pros": [
                "Free (no API costs)",
                "Exact Google Images/Lens results",
                "Full control over scraping",
                "Can extract detailed metadata (aria-labels, links, etc.)",
            ],
            "cons": [
                "Slower (browser automation)",
                "Fragile (breaks when Google changes UI)",
                "Requires Chrome/ChromeDriver",
                "Can be blocked by Google",
                "Not scalable",
            ],
        },
        "vision_api_approach": {
            "pros": [
                "Fast (direct API calls)",
                "Reliable (official API)",
                "Scalable",
                "No browser dependencies",
                "Structured JSON responses",
            ],
            "cons": [
                "Paid (after free tier: $1.50 per 1,000 requests)",
                "Different results (web detection vs Google Images)",
                "Less detailed metadata",
                "Requires Google Cloud setup",
                "May not find all Google Images results",
            ],
        },
    }
    return comparison


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Reverse image search via Google Cloud Vision API")
    parser.add_argument("--image-url", required=True, help="URL of image to search")
    parser.add_argument("--credentials", help="Path to Google Cloud service account JSON key")
    parser.add_argument("--output", help="Output JSON file path")
    parser.add_argument("--log-level", default="INFO", help="Logging level")
    
    args = parser.parse_args()
    
    logging.basicConfig(level=getattr(logging, args.log_level.upper()))
    logger = logging.getLogger("vision_api")
    
    results = reverse_search_via_vision_api(
        image_url=args.image_url,
        credentials_path=args.credentials,
        logger=logger
    )
    
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Results saved to: {output_path}")
    else:
        print(json.dumps(results, indent=2, ensure_ascii=False))

