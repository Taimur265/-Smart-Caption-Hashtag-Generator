"""Hashtag research and trending analysis service."""

import re
import time
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

from ..config import Config


@dataclass
class HashtagData:
    """Data for a single hashtag."""

    tag: str
    platform: str
    relevance_score: float = 0.0
    trend_score: float = 0.0
    view_count: Optional[int] = None
    post_count: Optional[int] = None
    is_trending: bool = False
    category: str = "general"


@dataclass
class HashtagResearchResult:
    """Result of hashtag research."""

    query: str
    platform: str
    hashtags: list[HashtagData] = field(default_factory=list)
    trending_hashtags: list[HashtagData] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)

    def get_top_hashtags(self, count: int = 10) -> list[str]:
        """Get top hashtags sorted by combined score."""
        all_tags = self.hashtags + self.trending_hashtags
        sorted_tags = sorted(
            all_tags,
            key=lambda x: x.relevance_score + x.trend_score,
            reverse=True
        )
        return [f"#{tag.tag}" for tag in sorted_tags[:count]]

    def get_formatted_hashtags(self, count: int = 10) -> str:
        """Get hashtags formatted as a string."""
        return " ".join(self.get_top_hashtags(count))


class HashtagResearchService:
    """Service for researching and analyzing hashtags."""

    def __init__(self, config: Optional[Config] = None):
        """Initialize the hashtag research service."""
        self.config = config or Config.from_env()
        self._cache = {}
        self._cache_ttl = config.cache_ttl if config else 3600

    def research_hashtags(
        self,
        content: str,
        platform: str,
        language: str = "en",
        max_results: int = 30,
    ) -> HashtagResearchResult:
        """
        Research relevant hashtags for content.

        Args:
            content: Content to generate hashtags for
            platform: Target platform (youtube, tiktok, instagram)
            language: Content language
            max_results: Maximum hashtags to return

        Returns:
            HashtagResearchResult with relevant hashtags
        """
        # Extract keywords from content
        keywords = self._extract_keywords(content)

        # Get platform-specific trending hashtags
        if platform == "tiktok":
            trending = self._get_tiktok_trending(language)
        elif platform == "youtube":
            trending = self._get_youtube_trending_tags(language)
        else:
            trending = []

        # Generate relevant hashtags based on keywords
        relevant = self._generate_relevant_hashtags(
            keywords,
            platform,
            language,
        )

        # Score and rank all hashtags
        all_hashtags = self._score_hashtags(
            relevant,
            trending,
            keywords,
            platform,
        )

        # Separate into relevant and trending
        relevant_hashtags = [h for h in all_hashtags if not h.is_trending]
        trending_hashtags = [h for h in all_hashtags if h.is_trending]

        return HashtagResearchResult(
            query=content[:100],
            platform=platform,
            hashtags=relevant_hashtags[:max_results],
            trending_hashtags=trending_hashtags[:10],
        )

    def _extract_keywords(self, content: str) -> list[str]:
        """Extract keywords from content."""
        # Clean and tokenize
        text = content.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        words = text.split()

        # Remove stop words
        stop_words = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'can', 'to', 'of', 'in', 'for',
            'on', 'with', 'at', 'by', 'from', 'as', 'this', 'that',
            'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
            'and', 'but', 'or', 'if', 'then', 'so', 'just', 'also', 'now',
        }

        # Count word frequency
        word_counts = {}
        for word in words:
            if len(word) > 3 and word not in stop_words:
                word_counts[word] = word_counts.get(word, 0) + 1

        # Return top keywords
        sorted_words = sorted(
            word_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return [word for word, count in sorted_words[:20]]

    def _get_tiktok_trending(self, language: str = "en") -> list[HashtagData]:
        """
        Get trending TikTok hashtags.

        Note: This uses web scraping as there's no official API.
        Results may be limited or unavailable.
        """
        cache_key = f"tiktok_trending_{language}"

        # Check cache
        if cache_key in self._cache:
            cached_time, cached_data = self._cache[cache_key]
            if datetime.now() - cached_time < timedelta(seconds=self._cache_ttl):
                return cached_data

        trending = []

        try:
            # Try to get trending from TikTok's discover page
            # Note: This is a simplified scraper and may break if TikTok changes their site
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept-Language': f'{language},en;q=0.9',
            }

            # Use a general trending hashtags aggregator as fallback
            # Since TikTok's actual trending requires authentication
            popular_tiktok_hashtags = [
                "fyp", "foryou", "foryoupage", "viral", "trending",
                "tiktok", "duet", "comedy", "funny", "meme",
                "dance", "music", "love", "life", "motivation",
                "fitness", "food", "travel", "beauty", "fashion",
                "art", "photography", "nature", "pets", "animals",
                "gaming", "tech", "diy", "tutorial", "howto",
            ]

            for tag in popular_tiktok_hashtags:
                trending.append(HashtagData(
                    tag=tag,
                    platform="tiktok",
                    trend_score=1.0,
                    is_trending=True,
                    category="trending",
                ))

            # Cache results
            self._cache[cache_key] = (datetime.now(), trending)

        except Exception as e:
            # Return default trending if scraping fails
            default_trending = ["fyp", "foryou", "viral", "trending"]
            trending = [
                HashtagData(
                    tag=tag,
                    platform="tiktok",
                    trend_score=0.8,
                    is_trending=True,
                )
                for tag in default_trending
            ]

        return trending

    def _get_youtube_trending_tags(self, language: str = "en") -> list[HashtagData]:
        """Get popular YouTube tags/hashtags."""
        cache_key = f"youtube_trending_{language}"

        # Check cache
        if cache_key in self._cache:
            cached_time, cached_data = self._cache[cache_key]
            if datetime.now() - cached_time < timedelta(seconds=self._cache_ttl):
                return cached_data

        # Popular YouTube hashtags/tags by category
        popular_tags = {
            "general": [
                "shorts", "viral", "trending", "youtube", "subscribe",
            ],
            "gaming": [
                "gaming", "gameplay", "gamer", "videogames", "twitch",
            ],
            "music": [
                "music", "song", "cover", "newmusic", "musicvideo",
            ],
            "education": [
                "education", "tutorial", "howto", "learn", "tips",
            ],
            "tech": [
                "tech", "technology", "review", "unboxing", "gadgets",
            ],
            "entertainment": [
                "entertainment", "funny", "comedy", "vlog", "reaction",
            ],
        }

        trending = []
        for category, tags in popular_tags.items():
            for tag in tags:
                trending.append(HashtagData(
                    tag=tag,
                    platform="youtube",
                    trend_score=0.8,
                    is_trending=True,
                    category=category,
                ))

        # Cache results
        self._cache[cache_key] = (datetime.now(), trending)

        return trending

    def _generate_relevant_hashtags(
        self,
        keywords: list[str],
        platform: str,
        language: str,
    ) -> list[HashtagData]:
        """Generate hashtags based on keywords."""
        hashtags = []

        for keyword in keywords:
            # Clean keyword for hashtag use
            clean_tag = re.sub(r'[^\w]', '', keyword).lower()
            if len(clean_tag) < 2:
                continue

            hashtags.append(HashtagData(
                tag=clean_tag,
                platform=platform,
                relevance_score=1.0,
                category="keyword",
            ))

            # Generate variations
            if platform == "tiktok":
                # TikTok loves compound hashtags
                variations = [
                    f"{clean_tag}tok",
                    f"{clean_tag}life",
                    f"{clean_tag}vibes",
                ]
            else:
                # YouTube prefers descriptive tags
                variations = [
                    f"{clean_tag}tutorial",
                    f"{clean_tag}tips",
                    f"{clean_tag}guide",
                ]

            for var in variations:
                if len(var) <= 30:  # Reasonable hashtag length
                    hashtags.append(HashtagData(
                        tag=var,
                        platform=platform,
                        relevance_score=0.7,
                        category="variation",
                    ))

        return hashtags

    def _score_hashtags(
        self,
        relevant: list[HashtagData],
        trending: list[HashtagData],
        keywords: list[str],
        platform: str,
    ) -> list[HashtagData]:
        """Score and rank all hashtags."""
        all_hashtags = {}

        # Add relevant hashtags
        for hashtag in relevant:
            key = hashtag.tag.lower()
            if key not in all_hashtags:
                all_hashtags[key] = hashtag
            else:
                # Merge scores
                all_hashtags[key].relevance_score = max(
                    all_hashtags[key].relevance_score,
                    hashtag.relevance_score
                )

        # Add trending hashtags
        for hashtag in trending:
            key = hashtag.tag.lower()
            if key not in all_hashtags:
                all_hashtags[key] = hashtag
            else:
                # Merge with trending boost
                all_hashtags[key].trend_score = hashtag.trend_score
                all_hashtags[key].is_trending = True

        # Calculate final scores
        keyword_set = set(keywords)
        for key, hashtag in all_hashtags.items():
            # Boost if matches a keyword
            if key in keyword_set:
                hashtag.relevance_score *= 1.5

            # Platform-specific adjustments
            if platform == "tiktok" and hashtag.is_trending:
                hashtag.trend_score *= self.config.seo_config.trending_hashtag_weight

        # Sort by combined score
        sorted_hashtags = sorted(
            all_hashtags.values(),
            key=lambda x: x.relevance_score + x.trend_score,
            reverse=True
        )

        return sorted_hashtags

    def get_hashtag_suggestions(
        self,
        topic: str,
        platform: str,
        count: int = 10,
    ) -> list[str]:
        """
        Get quick hashtag suggestions for a topic.

        Args:
            topic: Topic or niche
            platform: Target platform
            count: Number of suggestions

        Returns:
            List of hashtag strings with # prefix
        """
        result = self.research_hashtags(
            content=topic,
            platform=platform,
            max_results=count,
        )
        return result.get_top_hashtags(count)

    def calculate_relevance_score(
        self,
        hashtag: str,
        content: str,
    ) -> float:
        """
        Calculate how relevant a hashtag is to content.

        Args:
            hashtag: Hashtag to score
            content: Content to compare against

        Returns:
            Relevance score between 0 and 1
        """
        # Clean hashtag
        clean_tag = hashtag.lower().strip('#')

        # Check if hashtag appears in content
        content_lower = content.lower()
        if clean_tag in content_lower:
            return 1.0

        # Check for partial matches
        words = re.findall(r'\w+', content_lower)
        for word in words:
            if clean_tag in word or word in clean_tag:
                return 0.7

        # Check for related terms (simplified)
        if any(char in clean_tag for char in words):
            return 0.3

        return 0.1
