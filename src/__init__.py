"""
Smart Caption & Hashtag Generator

Generate SEO-optimized descriptions, captions, and hashtags for video content.
"""

__version__ = "1.0.0"
__author__ = "Smart Caption Generator Team"

from .generator import CaptionGenerator
from .config import Config

__all__ = ["CaptionGenerator", "Config", "__version__"]
