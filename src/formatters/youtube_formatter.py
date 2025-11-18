"""YouTube-specific caption formatter with SEO optimization."""

from typing import Optional
from .base_formatter import BaseFormatter, FormattedContent
from ..config import Config


class YouTubeFormatter(BaseFormatter):
    """Formatter optimized for YouTube SEO and discoverability."""

    def __init__(self, config: Optional[Config] = None):
        """Initialize the YouTube formatter."""
        super().__init__(config)

    def get_platform_name(self) -> str:
        """Get the platform name."""
        return "youtube"

    def get_max_hashtags(self) -> int:
        """Get maximum recommended hashtags for YouTube."""
        return self.config.seo_config.max_hashtags_youtube

    def format(
        self,
        title: str,
        description: str,
        hashtags: list[str],
        language: str = "en",
        timestamps: Optional[list[tuple[str, str]]] = None,
        tags: Optional[list[str]] = None,
    ) -> FormattedContent:
        """
        Format content for YouTube with SEO optimization.

        Args:
            title: Video title
            description: Video description
            hashtags: List of hashtags
            language: Content language
            timestamps: List of (timestamp, chapter_title) tuples
            tags: Additional tags for YouTube backend

        Returns:
            FormattedContent optimized for YouTube
        """
        # Format title
        formatted_title = self._format_title(title)

        # Format description with timestamps
        formatted_description = self._format_description(
            description,
            hashtags,
            timestamps,
        )

        # Format hashtags (YouTube uses 3 in description)
        formatted_hashtags = self.format_hashtags(hashtags, max_count=3)

        # Tags are separate from hashtags in YouTube
        formatted_tags = tags or self._extract_tags_from_hashtags(hashtags)

        # Create caption (first part of description)
        caption = self._create_caption(description)

        content = FormattedContent(
            title=formatted_title,
            description=formatted_description,
            hashtags=formatted_hashtags,
            tags=formatted_tags,
            caption=caption,
            platform="youtube",
            language=language,
            character_counts={
                "title": len(formatted_title),
                "description": len(formatted_description),
                "tags_total": sum(len(tag) for tag in formatted_tags),
            },
        )

        # Check limits
        content.warnings = self.check_limits(content)

        return content

    def _format_title(self, title: str) -> str:
        """
        Format title for YouTube SEO.

        Best practices:
        - Keep under 60 characters for full display
        - Include main keyword near the beginning
        - Use power words
        - No excessive caps or clickbait
        """
        # Clean up title
        title = title.strip()

        # Truncate if needed (100 char limit, but 60 recommended)
        if len(title) > self.limits.youtube_title:
            title = self.truncate_text(
                title,
                self.limits.youtube_title,
                suffix="",
            )

        return title

    def _format_description(
        self,
        description: str,
        hashtags: list[str],
        timestamps: Optional[list[tuple[str, str]]] = None,
    ) -> str:
        """
        Format description with YouTube SEO structure.

        Structure:
        1. Hook (above the fold - first 2-3 lines)
        2. Main description
        3. Timestamps/Chapters
        4. Links and CTAs
        5. Hashtags (at the end)
        """
        lines = []

        # Split description into hook and body
        desc_lines = description.split('\n')
        hook = '\n'.join(desc_lines[:3]) if len(desc_lines) > 3 else description
        body = '\n'.join(desc_lines[3:]) if len(desc_lines) > 3 else ""

        # Add hook
        lines.append(hook)

        # Add body
        if body:
            lines.append("")
            lines.append(body)

        # Add timestamps if provided
        if timestamps:
            lines.append("")
            lines.append("⏱️ TIMESTAMPS:")
            for ts, chapter_title in timestamps:
                lines.append(f"{ts} - {chapter_title}")

        # Add CTA section
        lines.append("")
        lines.append("━━━━━━━━━━━━━━━━━━━━━━━━")
        lines.append("📌 Don't forget to LIKE, SUBSCRIBE, and hit the NOTIFICATION BELL!")
        lines.append("")
        lines.append("🔗 CONNECT WITH ME:")
        lines.append("• Instagram: [Your Instagram]")
        lines.append("• Twitter: [Your Twitter]")
        lines.append("• Website: [Your Website]")

        # Add hashtags at the end (YouTube shows first 3 above title)
        if hashtags:
            lines.append("")
            formatted_hashtags = self.format_hashtags(hashtags[:15])
            lines.append(" ".join(formatted_hashtags))

        full_description = "\n".join(lines)

        # Truncate if exceeds limit
        if len(full_description) > self.limits.youtube_description:
            full_description = self.truncate_text(
                full_description,
                self.limits.youtube_description,
            )

        return full_description

    def _create_caption(self, description: str) -> str:
        """Create a short caption from description."""
        # Get first paragraph or first 150 characters
        first_para = description.split('\n\n')[0]
        return self.truncate_text(first_para, 150)

    def _extract_tags_from_hashtags(self, hashtags: list[str]) -> list[str]:
        """
        Convert hashtags to YouTube tags.

        YouTube tags are different from hashtags:
        - No # prefix
        - Can include spaces
        - Used for backend search
        """
        tags = []
        total_chars = 0

        for hashtag in hashtags:
            # Remove # and clean
            tag = hashtag.strip('#').strip()

            # YouTube tag limit check
            if total_chars + len(tag) + 1 > self.limits.youtube_tags_total:
                break

            tags.append(tag)
            total_chars += len(tag) + 1  # +1 for separator

        return tags

    def check_limits(self, content: FormattedContent) -> list[str]:
        """Check YouTube-specific limits."""
        warnings = []

        # Title limit
        if content.character_counts.get("title", 0) > self.limits.youtube_title:
            warnings.append(
                f"Title exceeds {self.limits.youtube_title} character limit"
            )

        # Description limit
        if content.character_counts.get("description", 0) > self.limits.youtube_description:
            warnings.append(
                f"Description exceeds {self.limits.youtube_description} character limit"
            )

        # Tags total limit
        if content.character_counts.get("tags_total", 0) > self.limits.youtube_tags_total:
            warnings.append(
                f"Total tags exceed {self.limits.youtube_tags_total} character limit"
            )

        # SEO warnings
        if content.character_counts.get("title", 0) > 60:
            warnings.append(
                "Title over 60 characters may be truncated in search results"
            )

        if len(content.hashtags) > 15:
            warnings.append(
                "YouTube recommends maximum 15 hashtags"
            )

        return warnings

    def create_seo_optimized_title(
        self,
        main_keyword: str,
        secondary_keywords: list[str],
        title_idea: str,
    ) -> str:
        """
        Create an SEO-optimized title with keyword placement.

        Args:
            main_keyword: Primary keyword (place at beginning)
            secondary_keywords: Secondary keywords to include
            title_idea: Base title idea

        Returns:
            SEO-optimized title
        """
        # Ensure main keyword is at the beginning
        if main_keyword.lower() not in title_idea.lower():
            title = f"{main_keyword}: {title_idea}"
        else:
            title = title_idea

        # Check length
        if len(title) > 60:
            title = self.truncate_text(title, 60, suffix="")

        return title

    def generate_video_tags(
        self,
        keywords: list[str],
        category: str,
        max_tags: int = 30,
    ) -> list[str]:
        """
        Generate optimized video tags.

        Args:
            keywords: Content keywords
            category: Video category
            max_tags: Maximum number of tags

        Returns:
            List of optimized tags
        """
        tags = []

        # Start with exact keywords
        for kw in keywords[:10]:
            tags.append(kw)
            # Add variations
            tags.append(f"{kw} tutorial")
            tags.append(f"how to {kw}")
            tags.append(f"{kw} tips")

        # Add category-related tags
        category_tags = self._get_category_tags(category)
        tags.extend(category_tags)

        # Remove duplicates while preserving order
        seen = set()
        unique_tags = []
        for tag in tags:
            if tag.lower() not in seen:
                seen.add(tag.lower())
                unique_tags.append(tag)

        return unique_tags[:max_tags]

    def _get_category_tags(self, category: str) -> list[str]:
        """Get common tags for a category."""
        category_tags = {
            "gaming": ["gaming", "gameplay", "gamer", "lets play", "walkthrough"],
            "music": ["music", "song", "cover", "official", "lyrics"],
            "education": ["tutorial", "how to", "learn", "guide", "tips"],
            "tech": ["tech", "review", "unboxing", "technology", "gadget"],
            "entertainment": ["funny", "comedy", "entertainment", "vlog", "reaction"],
            "howto": ["diy", "tutorial", "how to", "tips", "tricks"],
        }

        return category_tags.get(category.lower(), ["video", "youtube"])
