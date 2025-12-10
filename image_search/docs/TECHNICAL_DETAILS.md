# Technical Details: Reverse Image Search Pipeline

This document provides an in-depth technical explanation of each step in the reverse image search pipeline, the libraries used, and alternative approaches with their pros and cons.

---

## Table of Contents

1. [Step 1: Reverse Image Search (Selenium-based)](#step-1-reverse-image-search-selenium-based)
2. [Step 2: Image Comparison (Perceptual Hashing)](#step-2-image-comparison-perceptual-hashing)
3. [Step 3: Seller Matching (Domain & Text Matching)](#step-3-seller-matching-domain--text-matching)

---

## Step 1: Reverse Image Search (Selenium-based)

### Overview

This step automates Google Images Lens to perform reverse image search by programmatically controlling a Chrome browser, navigating to Google Images, uploading an image URL, and extracting matching image results with metadata.

### How It Works

1. **Browser Initialization**: Launches a headless Chrome browser with anti-detection measures
2. **Navigation**: Navigates to `https://www.google.com/imghp?sbi=1` (Google Images with Lens enabled)
3. **Image Upload**: Clicks the Lens button, pastes the image URL into the input field, and submits
4. **Result Extraction**: Waits for results to load, scrolls to trigger lazy-loading, then parses HTML to extract image metadata
5. **Data Enrichment**: Extracts product names, links, domains, and detail pages from each result tile

### Technical Implementation Details

#### Browser Automation Flow

```
1. Setup Chrome WebDriver with headless mode
   ↓
2. Navigate to Google Images Lens page
   ↓
3. Wait for Lens button → Click
   ↓
4. Wait for URL input → Paste image URL → Submit
   ↓
5. Wait for results to appear (CSS selector: "div.kb0PBd.cvP2Ce img")
   ↓
6. Scroll page to trigger lazy-loading of additional images
   ↓
7. Parse HTML with BeautifulSoup to extract structured data
   ↓
8. Save results as JSON with timestamp and URL slug
```

#### Key Libraries Used

##### **Selenium (v4.25.0)**

**Purpose**: Browser automation and web scraping

**Technical Details**:
- **WebDriver Protocol**: Selenium uses the W3C WebDriver protocol to communicate with browser drivers (ChromeDriver)
- **Element Location**: Uses XPath and CSS selectors to find DOM elements
- **Wait Strategies**: Implements `WebDriverWait` with `expected_conditions` for reliable element interaction
- **JavaScript Execution**: Can execute JavaScript directly in the browser context using `driver.execute_script()`

**How We Use It**:
```python
# Browser setup with anti-detection
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])

# Explicit waits for dynamic content
WebDriverWait(driver, timeout).until(
    EC.element_to_be_clickable((By.XPATH, lens_btn_xpath))
)

# Scrolling to trigger lazy-loading
driver.execute_script("window.scrollBy(0, arguments[0]);", delta)
```

**Why Selenium**:
- Handles JavaScript-rendered content (Google Images uses dynamic loading)
- Can interact with complex UI elements (buttons, inputs, scrolling)
- Supports headless mode for server environments
- Reliable for sites that require real browser behavior

##### **BeautifulSoup4 (v4.12.3)**

**Purpose**: HTML parsing and data extraction

**Technical Details**:
- **Parser Backend**: Uses `html.parser` (Python's built-in parser) - lightweight and fast
- **DOM Traversal**: Provides CSS selector support (`soup.select()`) and find methods
- **Attribute Extraction**: Easily extracts attributes like `src`, `href`, `aria-label` from HTML elements
- **Text Extraction**: Handles whitespace normalization with `stripped_strings`

**How We Use It**:
```python
soup = BeautifulSoup(page_html, "html.parser")
tiles = soup.select("div.kb0PBd.cvP2Ce")
for tile in tiles:
    img_el = tile.find("img")
    resolved_src = choose_image_src(img_el)  # Handles srcset, data attributes
    anchor = tile.find("a", href=True)
```

**Why BeautifulSoup**:
- Simple API for parsing HTML after Selenium renders it
- Handles malformed HTML gracefully
- Efficient for extracting structured data from static HTML

##### **tldextract (v5.1.2)**

**Purpose**: Domain extraction and normalization

**Technical Details**:
- **TLD Database**: Uses the Public Suffix List to correctly identify registrable domains
- **Domain Parsing**: Separates subdomain, domain, and suffix (e.g., `www.example.com` → subdomain=`www`, domain=`example`, suffix=`com`)
- **Normalization**: Handles edge cases like `co.uk`, `com.au` multi-part TLDs

**How We Use It**:
```python
extracted = tldextract.extract(host)
if extracted.suffix:
    return f"{extracted.domain}.{extracted.suffix}".lower()
```

**Why tldextract**:
- More accurate than simple `urlparse().netloc` splitting
- Handles complex TLDs correctly (e.g., `example.co.uk`)
- Prevents false domain matches

### Alternatives & Comparison

#### **Alternative 1: Google Cloud Vision API Web Detection**

**How It Works**: 
- Upload image to Vision API
- API returns web entities, full/partial matching images, and pages containing the image
- No browser automation needed

**Pros**:
- ✅ Official Google API - more reliable long-term
- ✅ No browser overhead - faster execution
- ✅ Structured JSON response - easier to parse
- ✅ No anti-bot detection concerns
- ✅ Scales better (API rate limits vs. browser instances)

**Cons**:
- ❌ **Different results** - Vision API uses different algorithms than Google Images Lens
- ❌ **Cost** - Pay per API call (~$1.50 per 1,000 images)
- ❌ **Less detailed metadata** - Doesn't extract product names, descriptions, or structured product data
- ❌ **No visual similarity ranking** - Results are pre-ranked by Google, less control
- ❌ **Requires authentication** - Service account setup needed

**When to Use**: When you need official Google results and don't require the exact same results as Google Images Lens UI.

---

#### **Alternative 2: SerpAPI / Serper.dev**

**How It Works**:
- Third-party API that scrapes Google Images results
- Provides structured JSON without browser automation

**Pros**:
- ✅ No browser management - simpler infrastructure
- ✅ Structured responses - easier to parse
- ✅ Handles CAPTCHAs and rate limiting
- ✅ Multiple search engines supported

**Cons**:
- ❌ **Cost** - Pay per request (SerpAPI: ~$50/month for 5,000 searches)
- ❌ **Rate limits** - API quotas may be restrictive
- ❌ **Less control** - Can't customize scrolling, waiting, or extraction logic
- ❌ **Dependency on third-party** - Service availability depends on external provider
- ❌ **May violate ToS** - Some services may violate Google's Terms of Service

**When to Use**: When you need quick setup without browser infrastructure and can accept API costs.

---

#### **Alternative 3: Playwright**

**How It Works**:
- Similar to Selenium but uses Chromium/Firefox/WebKit directly
- More modern API and better performance

**Pros**:
- ✅ **Faster** - Direct browser protocol, no WebDriver overhead
- ✅ **Better auto-waiting** - Built-in smart waits reduce flakiness
- ✅ **Multi-browser** - Supports Chromium, Firefox, WebKit
- ✅ **Better debugging** - Built-in trace viewer and screenshots
- ✅ **Modern API** - More Pythonic and easier to use

**Cons**:
- ❌ **Newer library** - Less community resources/tutorials
- ❌ **Larger binary** - Downloads browser binaries (~300MB)
- ❌ **Learning curve** - Different API from Selenium

**When to Use**: For new projects or when performance is critical. Good Selenium replacement.

---

#### **Alternative 4: Scrapy + Splash**

**How It Works**:
- Scrapy for crawling framework + Splash for JavaScript rendering
- More scalable for large-scale scraping

**Pros**:
- ✅ **Scalable** - Built for large-scale web scraping
- ✅ **Efficient** - Can handle thousands of requests
- ✅ **Splash integration** - JavaScript rendering without full browser

**Cons**:
- ❌ **Complex setup** - Requires Splash server
- ❌ **Overkill** - Too complex for single-page scraping
- ❌ **Less interactive** - Harder to handle complex UI interactions

**When to Use**: For large-scale scraping projects with many URLs.

---

### Current Approach: Why Selenium?

**Chosen because**:
1. **Exact Google Images Results** - Gets the same results users see in the UI
2. **Rich Metadata** - Can extract product names, descriptions, links from result tiles
3. **Flexible** - Full control over scrolling, waiting, and extraction logic
4. **No API Costs** - Free (except infrastructure costs)
5. **Mature Ecosystem** - Well-documented, large community

**Trade-offs**:
- Slower than APIs (browser overhead)
- Requires browser maintenance (ChromeDriver updates)
- More fragile (UI changes can break selectors)
- Resource-intensive (memory/CPU for browser instances)

---

## Step 2: Image Comparison (Perceptual Hashing)

### Overview

This step compares the original image against candidate images from search results using perceptual hashing (pHash) to compute similarity scores and rank the most visually similar images.

### How It Works

1. **Image Download**: Downloads original and candidate images from URLs (or decodes data URIs)
2. **Image Processing**: Converts images to RGB format and normalizes them
3. **Hash Computation**: Computes perceptual hash (pHash) for each image
4. **Distance Calculation**: Computes Hamming distance between hashes
5. **Similarity Scoring**: Converts distance to a confidence score (0-100%)
6. **Ranking**: Sorts candidates by similarity score and returns top K matches

### Technical Implementation Details

#### Perceptual Hashing Algorithm

**pHash (Perceptual Hash)**:
- **Purpose**: Generates a hash that represents the "visual fingerprint" of an image
- **Property**: Similar images produce similar hashes (small Hamming distance)
- **Algorithm**: 
  1. Resize image to small size (typically 8x8 or 32x32)
  2. Convert to grayscale
  3. Apply Discrete Cosine Transform (DCT)
  4. Extract low-frequency components (most significant visual features)
  5. Compare to median value to create binary hash
  6. Result: 64-bit hash (or configurable bit length)

**Hamming Distance**:
- Counts the number of bits that differ between two hashes
- Lower distance = more similar images
- Formula: `distance = sum(bit1 XOR bit2)`

**Similarity Score Conversion**:
```python
score = (1.0 - (distance / hash_bits)) * 100.0
# For 64-bit hash: distance 0 = 100%, distance 64 = 0%
```

#### Image URL Resolution Strategy

The system uses a priority-based approach to find the best image URL:

1. **Priority 1**: Direct HTTP(S) URL from `img_src`
2. **Priority 2**: Decode data URI directly (base64 encoded images)
3. **Priority 3**: Extract from `tile_link` (product page) - looks for `og:image` meta tag or product image patterns
4. **Priority 4**: Extract from `details.links` if `--resolve-from-details` flag is enabled

This ensures we compare the highest-quality images available.

### Key Libraries Used

##### **Pillow (PIL) (v10.3.0)**

**Purpose**: Image processing and manipulation

**Technical Details**:
- **Image Formats**: Supports 30+ formats (JPEG, PNG, GIF, WebP, etc.)
- **Color Modes**: Handles RGB, RGBA, L (grayscale), P (palette), etc.
- **Image Operations**: Resizing, cropping, format conversion, color space conversion
- **Memory Efficient**: Uses lazy loading - only loads image data when needed

**How We Use It**:
```python
img = Image.open(io.BytesIO(image_bytes))
if img.mode not in ("RGB", "L"):
    img = img.convert("RGB")  # Normalize to RGB for consistent hashing
```

**Why Pillow**:
- Industry standard for Python image processing
- Handles all common image formats
- Efficient memory usage
- Well-maintained and stable

##### **imagehash (v4.3.1)**

**Purpose**: Perceptual hashing algorithms

**Technical Details**:
- **Algorithms Supported**: 
  - `phash()` - Perceptual hash (DCT-based) - **What we use**
  - `dhash()` - Difference hash (gradient-based)
  - `whash()` - Wavelet hash
  - `average_hash()` - Average hash (simpler, less accurate)
- **Hash Representation**: Returns `ImageHash` object (can be converted to hex string or integer)
- **Distance Calculation**: Supports Hamming distance via subtraction operator (`hash1 - hash2`)

**How We Use It**:
```python
orig_hash = imagehash.phash(orig_img)  # 64-bit hash by default
cand_hash = imagehash.phash(cand_img)
distance = int(orig_hash - cand_hash)  # Hamming distance
```

**Why imagehash**:
- Simple API for perceptual hashing
- Multiple algorithm options
- Efficient implementation
- Well-tested and reliable

**Technical Deep Dive - pHash Algorithm**:

1. **Resize**: Image is resized to 32x32 pixels (configurable)
2. **Grayscale**: Convert to grayscale to remove color information
3. **DCT (Discrete Cosine Transform)**: 
   - Transforms image from spatial domain to frequency domain
   - Low-frequency components = main visual features
   - High-frequency components = noise/details
4. **Extract Low Frequencies**: Takes top-left 8x8 block (lowest frequencies)
5. **Median Calculation**: Computes median value of the 8x8 block
6. **Binary Hash**: Each pixel > median = 1, else = 0
7. **Result**: 64-bit binary hash (8x8 = 64 bits)

**Why pHash Works**:
- **Rotation Invariant**: Small rotations don't significantly change low-frequency components
- **Scale Invariant**: Resizing affects high frequencies more than low frequencies
- **Compression Tolerant**: JPEG compression mainly affects high frequencies
- **Color Invariant**: Grayscale conversion removes color variations

##### **requests (v2.32.3)**

**Purpose**: HTTP client for downloading images

**Technical Details**:
- **HTTP Methods**: Supports GET, POST, PUT, DELETE, etc.
- **Streaming**: Can download large files efficiently with `stream=True`
- **Timeout Handling**: Configurable timeouts prevent hanging requests
- **Headers**: Custom headers (User-Agent) to avoid blocking

**How We Use It**:
```python
resp = requests.get(url, timeout=timeout, headers=headers, stream=True)
resp.raise_for_status()  # Raises exception for 4xx/5xx status codes
content = resp.content  # Binary image data
```

**Why requests**:
- Simple, intuitive API
- Handles redirects, cookies, authentication automatically
- Good error handling
- Widely used and well-documented

##### **BeautifulSoup4 (v4.12.3)** - Also used here

**Purpose**: HTML parsing for image URL resolution

**How We Use It**:
```python
soup = BeautifulSoup(html_bytes, "html.parser")
og = soup.find("meta", attrs={"property": "og:image"})
content = og.get("content")  # Extract og:image URL
```

**Why BeautifulSoup** (same as Step 1):
- Efficient HTML parsing for meta tag extraction
- Handles malformed HTML
- Simple API for finding specific elements

### Alternatives & Comparison

#### **Alternative 1: Structural Similarity Index (SSIM)**

**How It Works**:
- Compares images pixel-by-pixel considering luminance, contrast, and structure
- Returns similarity score between 0 and 1

**Pros**:
- ✅ **More Accurate** - Better at detecting subtle differences
- ✅ **Theoretically Sound** - Based on human visual perception model
- ✅ **Detailed Analysis** - Can identify which regions differ

**Cons**:
- ❌ **Slower** - Requires full image comparison (O(n²) complexity)
- ❌ **Memory Intensive** - Needs to load full images in memory
- ❌ **Less Robust** - Sensitive to image size, rotation, cropping
- ❌ **No Pre-computation** - Can't pre-compute hashes for fast lookup

**When to Use**: When accuracy is critical and you have time/memory resources.

**Library**: `scikit-image` (`skimage.metrics.structural_similarity`)

---

#### **Alternative 2: Feature Matching (ORB/SIFT/SURF)**

**How It Works**:
- Detects keypoints and computes descriptors (feature vectors)
- Matches features between images using distance metrics
- Similarity = ratio of matched features

**Pros**:
- ✅ **Rotation/Scale Invariant** - Handles transformations well
- ✅ **Partial Matching** - Can match images with partial overlap
- ✅ **Robust** - Handles occlusion and viewpoint changes

**Cons**:
- ❌ **Very Slow** - Feature detection and matching is computationally expensive
- ❌ **Complex** - Requires tuning parameters (thresholds, matching algorithms)
- ❌ **Overkill** - Too complex for simple similarity comparison
- ❌ **Memory Heavy** - Stores feature descriptors for each image

**When to Use**: For object detection, image stitching, or when images may be rotated/scaled.

**Libraries**: `opencv-python` (cv2.ORB, cv2.SIFT)

---

#### **Alternative 3: Deep Learning Embeddings**

**How It Works**:
- Use pre-trained CNN (e.g., ResNet, VGG) to extract feature vectors
- Compute cosine similarity between embeddings
- Similarity = cosine distance between vectors

**Pros**:
- ✅ **Most Accurate** - State-of-the-art for image similarity
- ✅ **Semantic Understanding** - Understands image content, not just pixels
- ✅ **Robust** - Handles variations in lighting, angle, style

**Cons**:
- ❌ **Heavy Dependencies** - Requires PyTorch/TensorFlow (hundreds of MB)
- ❌ **Slower** - GPU recommended for reasonable performance
- ❌ **Complex Setup** - Model loading, preprocessing, GPU configuration
- ❌ **Overkill** - Too complex for simple similarity tasks

**When to Use**: For production systems where accuracy is critical and you have GPU resources.

**Libraries**: `torchvision`, `tensorflow`, `sentence-transformers` (CLIP)

---

#### **Alternative 4: Average Hash (aHash)**

**How It Works**:
- Simpler version of perceptual hash
- Resize to 8x8, compute average pixel value, create binary hash

**Pros**:
- ✅ **Faster** - Simpler algorithm than pHash
- ✅ **Good Enough** - Works for many use cases

**Cons**:
- ❌ **Less Accurate** - More false positives than pHash
- ❌ **Less Robust** - More sensitive to minor changes

**When to Use**: For simple use cases where speed is more important than accuracy.

**Library**: `imagehash.average_hash()`

---

#### **Alternative 5: Difference Hash (dHash)**

**How It Works**:
- Compares adjacent pixels horizontally
- More sensitive to edges and gradients

**Pros**:
- ✅ **Edge Detection** - Good at detecting structural differences
- ✅ **Fast** - Similar performance to pHash

**Cons**:
- ❌ **Directional** - Only compares horizontal differences
- ❌ **Less Robust** - May miss vertical changes

**When to Use**: When images have strong horizontal structure.

**Library**: `imagehash.dhash()`

---

### Current Approach: Why pHash?

**Chosen because**:
1. **Good Balance** - Accuracy vs. speed trade-off is optimal
2. **Robust** - Handles compression, resizing, minor rotations
3. **Fast** - Can compare thousands of images quickly
4. **Simple** - Easy to implement and understand
5. **Proven** - Widely used in industry (e.g., TinEye, Google Images)

**Trade-offs**:
- May miss subtle differences that SSIM would catch
- Less accurate than deep learning approaches
- But much faster and simpler than alternatives

**Performance Characteristics**:
- **Hash Computation**: ~10-50ms per image (depends on size)
- **Distance Calculation**: <1ms (bitwise operations)
- **Memory**: ~64 bits per hash (very efficient)
- **Scalability**: Can compare millions of images with pre-computed hashes

---

## Step 3: Seller Matching (Domain & Text Matching)

### Overview

This step matches image search results to a database of sellers (from CSV) by comparing domains and product names/text using fuzzy string matching and domain extraction.

### How It Works

1. **Data Loading**: Loads seller database from CSV (organizationId, businessName, shopDomain, publicEmail)
2. **Domain Extraction**: Extracts registrable domains from result URLs, image URLs, and detail links
3. **Text Normalization**: Normalizes product names and seller names (lowercase, remove special chars)
4. **Scoring Algorithm**: Computes match score based on:
   - Domain exact match (70 points)
   - Domain partial match (50 points)
   - Business name presence in title (15 points)
   - Token overlap (10-20 points)
   - String similarity (0-30 points)
5. **Ranking**: Sorts results by match score and marks recommendations above threshold

### Technical Implementation Details

#### Scoring Algorithm Breakdown

**Total Score Range**: 0-100 points

**Component 1: Domain Matching (0-70 points)**
```python
# Exact domain match: 70 points
if result_domain == seller_domain:
    score += 70.0

# Partial match (subdomain or related): 50 points
if seller_domain in result_domain or result_domain.endswith(seller_domain):
    score += 50.0
```

**Component 2: Text Matching (0-30 points)**
```python
# Name presence: 15 points
if normalized_seller_name in normalized_product_title:
    score += 15.0

# Token overlap: 10-20 points (based on number of matching tokens)
overlap = token_set(seller_name) & token_set(product_title)
score += min(20.0, 10.0 + len(overlap) * 2.0)

# String similarity: 0-30 points (based on SequenceMatcher ratio)
similarity = SequenceMatcher(None, normalized_seller_name, normalized_product_title).ratio()
score += 30.0 * similarity
```

**Final Score**: `min(100.0, max(0.0, domain_score + text_score))`

#### Domain Extraction Strategy

The system extracts domains from multiple sources:

1. **tile_link** - Main product page URL
2. **details.links** - Related links from result details
3. **img_src** - Image hosting domain (if HTTP URL)

All domains are normalized using `tldextract` to get registrable domains (e.g., `www.example.com` → `example.com`).

#### Text Normalization Process

```python
def normalize_text(text: str) -> str:
    text = text.lower()                    # Case insensitive
    text = re.sub(r"[^a-z0-9]+", " ", text)  # Remove special chars
    text = re.sub(r"\s+", " ", text)        # Normalize whitespace
    return text.strip()
```

Example: `"Nike Air Max 90 - Men's Shoes"` → `"nike air max 90 men s shoes"`

### Key Libraries Used

##### **tldextract (v5.1.2)** - Also used in Step 1

**Purpose**: Domain extraction and normalization

**How We Use It**:
```python
extracted = tldextract.extract(host)
registrable_domain = f"{extracted.domain}.{extracted.suffix}"
```

**Why tldextract** (same as Step 1):
- Accurate domain extraction
- Handles complex TLDs
- Prevents false matches

##### **difflib.SequenceMatcher**

**Purpose**: String similarity calculation

**Technical Details**:
- **Algorithm**: Uses Ratcliff-Obershelp algorithm (gestalt pattern matching)
- **Ratio Calculation**: Returns float between 0.0 (no similarity) and 1.0 (identical)
- **Complexity**: O(n²) worst case, but optimized for common cases
- **Use Case**: Measures how similar two strings are character-by-character

**How We Use It**:
```python
similarity = SequenceMatcher(None, normalized_seller_name, normalized_product_title).ratio()
# Returns 0.0 to 1.0, we multiply by 30 to get 0-30 points
```

**Why SequenceMatcher**:
- Built into Python standard library (no dependencies)
- Good balance of accuracy and speed
- Handles character-level differences well

**Algorithm Details**:
1. Finds longest common subsequence (LCS) between strings
2. Recursively finds LCS in remaining parts
3. Ratio = (2 * matches) / (len(str1) + len(str2))

##### **csv (Python Standard Library)**

**Purpose**: CSV file parsing

**Technical Details**:
- **DictReader**: Reads CSV rows as dictionaries (column names as keys)
- **Encoding**: Handles UTF-8 encoding for international characters
- **Memory Efficient**: Reads file line-by-line (streaming)

**How We Use It**:
```python
with path.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        org_id = row.get("organizationId")
        business_name = row.get("businessName")
```

**Why csv**:
- Standard library - no dependencies
- Simple API
- Handles edge cases (quotes, commas, newlines)

##### **re (Python Standard Library)**

**Purpose**: Regular expressions for text normalization

**How We Use It**:
```python
text = re.sub(r"[^a-z0-9]+", " ", text)  # Replace non-alphanumeric with space
text = re.sub(r"\s+", " ", text)          # Collapse multiple spaces
```

**Why re**:
- Standard library
- Efficient for text processing
- Powerful pattern matching

### Alternatives & Comparison

#### **Alternative 1: FuzzyWuzzy / RapidFuzz**

**How It Works**:
- Advanced fuzzy string matching with multiple algorithms
- Supports partial matching, token sorting, weighted ratios

**Pros**:
- ✅ **More Accurate** - Better algorithms than SequenceMatcher
- ✅ **Multiple Algorithms** - Ratio, partial_ratio, token_sort_ratio, token_set_ratio
- ✅ **Fast** (RapidFuzz) - C++ implementation, much faster than FuzzyWuzzy
- ✅ **Handles Typos** - Better at matching strings with spelling errors

**Cons**:
- ❌ **External Dependency** - Requires installation
- ❌ **More Complex** - Need to choose which algorithm to use
- ❌ **Overkill** - May be too sophisticated for simple name matching

**When to Use**: When you need better accuracy for fuzzy matching, especially with typos or variations.

**Library**: `rapidfuzz` (recommended) or `fuzzywuzzy`

**Example**:
```python
from rapidfuzz import fuzz
score = fuzz.ratio("Nike Air Max", "Nike Air Max 90")  # 85.7
score = fuzz.partial_ratio("Nike", "Nike Air Max 90")  # 100 (substring match)
```

---

#### **Alternative 2: Levenshtein Distance**

**How It Works**:
- Measures edit distance (insertions, deletions, substitutions)
- Similarity = 1 - (distance / max_length)

**Pros**:
- ✅ **Theoretically Sound** - Well-understood algorithm
- ✅ **Configurable** - Can weight different operations differently
- ✅ **Good for Typos** - Handles character-level errors well

**Cons**:
- ❌ **Slower** - O(n*m) complexity
- ❌ **Word Order Sensitive** - "Nike Air Max" vs "Air Max Nike" have high distance
- ❌ **Less Semantic** - Doesn't understand word meanings

**When to Use**: For character-level similarity when word order matters.

**Library**: `python-Levenshtein` or `rapidfuzz.distance.Levenshtein`

---

#### **Alternative 3: TF-IDF + Cosine Similarity**

**How It Works**:
- Converts text to TF-IDF vectors
- Computes cosine similarity between vectors
- Higher cosine = more similar

**Pros**:
- ✅ **Semantic Understanding** - Considers word importance (TF-IDF weighting)
- ✅ **Scalable** - Can handle large vocabularies
- ✅ **Standard Approach** - Widely used in information retrieval

**Cons**:
- ❌ **Requires Corpus** - Needs training data for IDF calculation
- ❌ **More Complex** - Requires vectorization pipeline
- ❌ **Overkill** - Too complex for simple name matching

**When to Use**: When you have large text corpora and need semantic similarity.

**Library**: `scikit-learn` (`TfidfVectorizer`, `cosine_similarity`)

---

#### **Alternative 4: Machine Learning Classifiers**

**How It Works**:
- Train a classifier (e.g., Random Forest, XGBoost) on labeled data
- Features: domain match, text similarity, token overlap, etc.
- Predicts match probability

**Pros**:
- ✅ **Learns Patterns** - Can learn complex matching rules from data
- ✅ **Adaptive** - Improves with more training data
- ✅ **Handles Edge Cases** - Can learn domain-specific patterns

**Cons**:
- ❌ **Requires Training Data** - Needs labeled examples
- ❌ **Complex Setup** - Feature engineering, model training, evaluation
- ❌ **Maintenance** - Model needs retraining as data changes
- ❌ **Overkill** - Too complex for rule-based matching

**When to Use**: When you have large amounts of labeled data and complex matching rules.

**Libraries**: `scikit-learn`, `xgboost`, `lightgbm`

---

#### **Alternative 5: Elasticsearch / Solr**

**How It Works**:
- Index seller database in search engine
- Query with product names/text
- Uses built-in fuzzy matching and scoring

**Pros**:
- ✅ **Scalable** - Handles millions of records
- ✅ **Fast** - Optimized for search queries
- ✅ **Advanced Features** - Boosting, filters, aggregations
- ✅ **Fuzzy Matching** - Built-in typo tolerance

**Cons**:
- ❌ **Infrastructure Overhead** - Requires search server setup
- ❌ **Complex** - Learning curve for query syntax
- ❌ **Overkill** - Too complex for simple matching

**When to Use**: When you have large seller databases (millions) and need fast search.

**Libraries**: `elasticsearch-py`, `pysolr`

---

### Current Approach: Why Rule-Based Matching?

**Chosen because**:
1. **Simple & Transparent** - Easy to understand and debug
2. **Fast** - No external services or complex algorithms
3. **No Training Data** - Works immediately without labeled examples
4. **Interpretable** - Can explain why a match was made (reasons list)
5. **Good Enough** - Provides reasonable accuracy for domain + text matching

**Trade-offs**:
- Less accurate than ML approaches for complex cases
- May miss subtle matches that fuzzy matching would catch
- But simple, fast, and maintainable

**Performance Characteristics**:
- **Domain Extraction**: <1ms per URL
- **Text Normalization**: <1ms per string
- **Scoring**: ~1-5ms per result-seller pair
- **Scalability**: Can match thousands of results against hundreds of sellers in seconds

---

## Summary: Technology Stack Rationale

### Why This Stack?

1. **Selenium** - Best for getting exact Google Images results with rich metadata
2. **pHash** - Optimal balance of accuracy and speed for image similarity
3. **Rule-Based Matching** - Simple, fast, interpretable seller matching

### When to Consider Alternatives

- **Use Vision API** if: You need official Google results and can accept different data structure
- **Use Playwright** if: Starting a new project or need better performance than Selenium
- **Use SSIM** if: Image comparison accuracy is critical and speed is less important
- **Use RapidFuzz** if: You need better fuzzy matching for seller names with typos
- **Use ML Classifiers** if: You have labeled training data and complex matching rules

### Performance Benchmarks (Approximate)

| Step | Time per Image/Result | Scalability |
|------|----------------------|-------------|
| Reverse Image Search | 10-30 seconds | Limited by browser instances |
| Image Comparison | 50-200ms per candidate | Can compare thousands quickly |
| Seller Matching | 1-5ms per result-seller pair | Can match millions of pairs |

---

## References & Further Reading

- **Selenium Documentation**: https://www.selenium.dev/documentation/
- **Perceptual Hashing**: https://www.hackerfactor.com/blog/index.php?/archives/432-Looks-Like-It.html
- **imagehash Library**: https://github.com/JohannesBuchner/imagehash
- **tldextract**: https://github.com/john-kurkowski/tldextract
- **SequenceMatcher Algorithm**: https://docs.python.org/3/library/difflib.html#difflib.SequenceMatcher

