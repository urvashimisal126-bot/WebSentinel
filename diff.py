import difflib
from PIL import Image
import imagehash
import os
import logging

logger = logging.getLogger(__name__)

def html_diff(baseline_html: str, live_html: str) -> float:
    """
    Compares baseline and live HTML content.
    Returns a float between 0.0 and 1.0 where higher means more different.
    """
    if not baseline_html and not live_html:
        return 0.0
    if not baseline_html or not live_html:
        return 1.0
    
    # We use SequenceMatcher to compare the contents
    matcher = difflib.SequenceMatcher(None, baseline_html, live_html)
    ratio = matcher.ratio()
    return 1.0 - ratio

def image_diff(path_a: str, path_b: str) -> float:
    """
    Compares two screenshots using perceptual hashing (phash).
    Returns a normalized Hamming distance between 0.0 and 1.0.
    """
    if not path_a or not path_b:
        logger.warning("One of the image paths is empty.")
        return 1.0
    
    if not os.path.exists(path_a) or not os.path.exists(path_b):
        logger.warning(f"One of the screenshot files does not exist: {path_a} or {path_b}")
        return 1.0

    try:
        with Image.open(path_a) as img_a, Image.open(path_b) as img_b:
            hash_a = imagehash.phash(img_a)
            hash_b = imagehash.phash(img_b)
            # Subtracting image hashes returns their Hamming distance
            hamming_dist = hash_a - hash_b
            # Normalized Hamming distance (phash size is typically 8x8 = 64 bits)
            normalized_dist = hamming_dist / 64.0
            # Clamp between 0.0 and 1.0 just in case
            return max(0.0, min(1.0, normalized_dist))
    except Exception as e:
        logger.error(f"Error computing image diff: {e}")
        return 1.0

def combined_score(html_score: float, image_score: float, w_html: float = 0.5, w_img: float = 0.5) -> float:
    """
    Calculates weighted average of HTML and image scores.
    Returns rounded score * 100 as tamper % (0.0 to 100.0).
    """
    score = (html_score * w_html) + (image_score * w_img)
    return round(score * 100, 2)
