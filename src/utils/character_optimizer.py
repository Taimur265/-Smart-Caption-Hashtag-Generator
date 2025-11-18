"""Character count optimization for different platforms."""

from typing import Optional
from dataclasses import dataclass, field

from ..config import PlatformLimits


@dataclass
class OptimizationResult:
    """Result of character optimization."""

    original_length: int
    optimized_length: int
    platform: str
    limit: int
    is_within_limit: bool
    optimized_text: str
    truncated: bool = False
    warnings: list[str] = field(default_factory=list)

    @property
    def characters_over(self) -> int:
        """Calculate how many characters over the limit."""
        return max(0, self.optimized_length - self.limit)

    @property
    def characters_remaining(self) -> int:
        """Calculate remaining characters."""
        return max(0, self.limit - self.optimized_length)


class CharacterOptimizer:
    """Optimize text length for different platform limits."""

    def __init__(self, limits: Optional[PlatformLimits] = None):
        """Initialize the character optimizer."""
        self.limits = limits or PlatformLimits()

    def optimize(
        self,
        text: str,
        platform: str,
        content_type: str = "description",
    ) -> OptimizationResult:
        """
        Optimize text for platform character limits.

        Args:
            text: Text to optimize
            platform: Target platform (youtube, tiktok, instagram)
            content_type: Type of content (title, description, caption)

        Returns:
            OptimizationResult with optimized text
        """
        # Get the appropriate limit
        limit = self._get_limit(platform, content_type)
        original_length = len(text)

        if original_length <= limit:
            return OptimizationResult(
                original_length=original_length,
                optimized_length=original_length,
                platform=platform,
                limit=limit,
                is_within_limit=True,
                optimized_text=text,
                truncated=False,
            )

        # Optimize the text
        optimized = self._smart_truncate(text, limit, content_type)

        return OptimizationResult(
            original_length=original_length,
            optimized_length=len(optimized),
            platform=platform,
            limit=limit,
            is_within_limit=len(optimized) <= limit,
            optimized_text=optimized,
            truncated=True,
            warnings=[
                f"Text truncated from {original_length} to {len(optimized)} characters"
            ],
        )

    def _get_limit(self, platform: str, content_type: str) -> int:
        """Get character limit for platform and content type."""
        limits_map = {
            "youtube": {
                "title": self.limits.youtube_title,
                "description": self.limits.youtube_description,
                "tags": self.limits.youtube_tags_total,
            },
            "tiktok": {
                "title": 150,
                "description": self.limits.tiktok_caption,
                "caption": self.limits.tiktok_caption,
            },
            "instagram": {
                "caption": self.limits.instagram_caption,
                "description": self.limits.instagram_caption,
            },
        }

        platform_limits = limits_map.get(platform, limits_map["youtube"])
        return platform_limits.get(content_type, 5000)

    def _smart_truncate(
        self,
        text: str,
        limit: int,
        content_type: str,
    ) -> str:
        """
        Intelligently truncate text while preserving meaning.

        Args:
            text: Text to truncate
            limit: Character limit
            content_type: Type of content

        Returns:
            Truncated text
        """
        if len(text) <= limit:
            return text

        # Different strategies for different content types
        if content_type == "title":
            return self._truncate_title(text, limit)
        elif content_type in ["caption", "description"]:
            return self._truncate_description(text, limit)
        else:
            return self._simple_truncate(text, limit)

    def _truncate_title(self, text: str, limit: int) -> str:
        """Truncate title preserving key information."""
        if len(text) <= limit:
            return text

        # Try to find a natural break point
        truncated = text[:limit - 3]

        # Try breaking at word boundary
        last_space = truncated.rfind(' ')
        if last_space > limit * 0.7:
            truncated = truncated[:last_space]

        # Try breaking at punctuation
        for char in ['-', ':', '|', '–']:
            pos = truncated.rfind(char)
            if pos > limit * 0.5:
                truncated = truncated[:pos].strip()
                break

        return truncated + "..."

    def _truncate_description(self, text: str, limit: int) -> str:
        """Truncate description preserving structure."""
        if len(text) <= limit:
            return text

        # Split into sections (by double newlines)
        sections = text.split('\n\n')

        # Keep adding sections until we exceed limit
        result = []
        current_length = 0

        for section in sections:
            if current_length + len(section) + 2 <= limit - 50:
                result.append(section)
                current_length += len(section) + 2
            else:
                # Try to fit partial section
                remaining = limit - current_length - 50
                if remaining > 100:
                    partial = self._simple_truncate(section, remaining)
                    result.append(partial)
                break

        final_text = '\n\n'.join(result)

        # Add continuation indicator
        if len(final_text) < len(text):
            final_text += "\n\n[...]"

        return final_text

    def _simple_truncate(self, text: str, limit: int) -> str:
        """Simple truncation at word boundary."""
        if len(text) <= limit:
            return text

        truncated = text[:limit - 3]
        last_space = truncated.rfind(' ')

        if last_space > limit * 0.8:
            truncated = truncated[:last_space]

        return truncated + "..."

    def check_all_limits(
        self,
        title: str,
        description: str,
        hashtags: list[str],
        platform: str,
    ) -> dict:
        """
        Check all content against platform limits.

        Args:
            title: Content title
            description: Content description
            hashtags: List of hashtags
            platform: Target platform

        Returns:
            Dictionary with limit check results
        """
        results = {}

        # Check title
        title_limit = self._get_limit(platform, "title")
        results["title"] = {
            "length": len(title),
            "limit": title_limit,
            "within_limit": len(title) <= title_limit,
            "over_by": max(0, len(title) - title_limit),
        }

        # Check description
        desc_limit = self._get_limit(platform, "description")
        results["description"] = {
            "length": len(description),
            "limit": desc_limit,
            "within_limit": len(description) <= desc_limit,
            "over_by": max(0, len(description) - desc_limit),
        }

        # Check hashtags
        hashtag_str = " ".join(hashtags)
        results["hashtags"] = {
            "count": len(hashtags),
            "total_length": len(hashtag_str),
        }

        # Platform-specific checks
        if platform == "youtube":
            tags_limit = self.limits.youtube_tags_total
            tags_length = sum(len(h.strip('#')) + 1 for h in hashtags)
            results["tags"] = {
                "length": tags_length,
                "limit": tags_limit,
                "within_limit": tags_length <= tags_limit,
            }
        elif platform == "tiktok":
            results["hashtags"]["recommended_max"] = 5
            results["hashtags"]["over_recommended"] = len(hashtags) > 5

        # Overall status
        results["all_within_limits"] = all(
            v.get("within_limit", True)
            for v in results.values()
            if isinstance(v, dict) and "within_limit" in v
        )

        return results

    def get_platform_recommendations(self, platform: str) -> dict:
        """
        Get character limit recommendations for a platform.

        Args:
            platform: Target platform

        Returns:
            Dictionary of recommendations
        """
        recommendations = {
            "youtube": {
                "title": {
                    "limit": self.limits.youtube_title,
                    "recommended": 60,
                    "tip": "Keep under 60 chars to avoid truncation in search",
                },
                "description": {
                    "limit": self.limits.youtube_description,
                    "recommended": 300,
                    "tip": "First 150 chars appear in search results",
                },
                "hashtags": {
                    "limit": 15,
                    "recommended": 3,
                    "tip": "First 3 hashtags appear above video title",
                },
                "tags": {
                    "limit": self.limits.youtube_tags_total,
                    "recommended": 200,
                    "tip": "Use specific, relevant tags",
                },
            },
            "tiktok": {
                "caption": {
                    "limit": self.limits.tiktok_caption,
                    "recommended": 150,
                    "tip": "Short captions perform better",
                },
                "hashtags": {
                    "limit": 100,
                    "recommended": 5,
                    "tip": "Mix trending (#fyp) with niche hashtags",
                },
            },
            "instagram": {
                "caption": {
                    "limit": self.limits.instagram_caption,
                    "recommended": 150,
                    "tip": "First line is most important",
                },
                "hashtags": {
                    "limit": self.limits.instagram_hashtags,
                    "recommended": 20,
                    "tip": "Mix popular and niche hashtags",
                },
            },
        }

        return recommendations.get(platform, recommendations["youtube"])

    def calculate_optimal_length(
        self,
        content_type: str,
        platform: str,
        include_hashtags: bool = True,
        hashtag_count: int = 5,
    ) -> int:
        """
        Calculate optimal content length considering all elements.

        Args:
            content_type: Type of content
            platform: Target platform
            include_hashtags: Whether hashtags will be included
            hashtag_count: Expected number of hashtags

        Returns:
            Optimal character count for main content
        """
        limit = self._get_limit(platform, content_type)

        if include_hashtags:
            # Reserve space for hashtags (average 15 chars each + spaces)
            hashtag_space = hashtag_count * 16
            limit -= hashtag_space

        # Leave some buffer
        buffer = int(limit * 0.05)
        optimal = limit - buffer

        return max(0, optimal)
