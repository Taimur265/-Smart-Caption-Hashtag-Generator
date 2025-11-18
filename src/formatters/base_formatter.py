"""Base formatter for platform-specific caption formatting."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from ..config import Config, PlatformLimits


@dataclass
class FormattedContent:
    """Formatted content ready for publishing."""

    title: str
    description: str
    hashtags: list[str]
    tags: list[str]  # Platform tags (different from hashtags)
    caption: str  # Short-form caption
    platform: str
    language: str
    character_counts: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def get_full_caption(self) -> str:
        """Get caption with hashtags included."""
        hashtag_str = " ".join(self.hashtags)
        return f"{self.caption}\n\n{hashtag_str}"

    def is_within_limits(self, limits: PlatformLimits) -> bool:
        """Check if content is within platform limits."""
        return len(self.warnings) == 0


class BaseFormatter(ABC):
    """Base class for platform-specific formatters."""

    def __init__(self, config: Optional[Config] = None):
        """Initialize the formatter."""
        self.config = config or Config.from_env()
        self.limits = self.config.platform_limits

    @abstractmethod
    def format(
        self,
        title: str,
        description: str,
        hashtags: list[str],
        language: str = "en",
    ) -> FormattedContent:
        """
        Format content for the specific platform.

        Args:
            title: Video title
            description: Video description
            hashtags: List of hashtags
            language: Content language

        Returns:
            FormattedContent ready for publishing
        """
        pass

    @abstractmethod
    def get_platform_name(self) -> str:
        """Get the platform name."""
        pass

    @abstractmethod
    def get_max_hashtags(self) -> int:
        """Get maximum recommended hashtags for this platform."""
        pass

    def truncate_text(
        self,
        text: str,
        max_length: int,
        suffix: str = "...",
    ) -> str:
        """
        Truncate text to maximum length.

        Args:
            text: Text to truncate
            max_length: Maximum character length
            suffix: Suffix to add when truncated

        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text

        # Find a good break point
        truncated = text[:max_length - len(suffix)]

        # Try to break at word boundary
        last_space = truncated.rfind(' ')
        if last_space > max_length * 0.8:
            truncated = truncated[:last_space]

        return truncated + suffix

    def format_hashtags(
        self,
        hashtags: list[str],
        max_count: Optional[int] = None,
    ) -> list[str]:
        """
        Format and limit hashtags.

        Args:
            hashtags: List of hashtags (with or without #)
            max_count: Maximum number of hashtags

        Returns:
            Formatted list of hashtags with # prefix
        """
        max_count = max_count or self.get_max_hashtags()

        formatted = []
        for tag in hashtags[:max_count]:
            # Ensure hashtag has # prefix
            clean_tag = tag.strip()
            if not clean_tag.startswith('#'):
                clean_tag = f"#{clean_tag}"

            # Remove spaces and special characters
            clean_tag = clean_tag.replace(' ', '').lower()

            if clean_tag not in formatted:
                formatted.append(clean_tag)

        return formatted

    def check_limits(
        self,
        content: FormattedContent,
    ) -> list[str]:
        """
        Check if content exceeds platform limits.

        Args:
            content: Formatted content to check

        Returns:
            List of warning messages
        """
        warnings = []

        # Subclasses should override this with platform-specific checks
        return warnings

    def optimize_for_seo(
        self,
        text: str,
        keywords: list[str],
        min_density: float = 1.0,
        max_density: float = 3.0,
    ) -> str:
        """
        Check and potentially adjust text for keyword density.

        Args:
            text: Text to optimize
            keywords: Target keywords
            min_density: Minimum keyword density percentage
            max_density: Maximum keyword density percentage

        Returns:
            SEO-optimized text (may be unchanged)
        """
        # This is a basic check - the Claude API service handles actual optimization
        word_count = len(text.split())

        for keyword in keywords:
            keyword_lower = keyword.lower()
            occurrences = text.lower().count(keyword_lower)
            density = (occurrences / word_count) * 100 if word_count > 0 else 0

            if density > max_density:
                # Keyword stuffing warning would be added
                pass

        return text
