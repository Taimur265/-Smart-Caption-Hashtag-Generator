"""TikTok-specific caption formatter for viral content."""

from typing import Optional
import random
from .base_formatter import BaseFormatter, FormattedContent
from ..config import Config


class TikTokFormatter(BaseFormatter):
    """Formatter optimized for TikTok viral content."""

    # Viral TikTok patterns and hooks
    VIRAL_HOOKS = [
        "POV:",
        "Wait for it...",
        "Nobody:",
        "This is your sign to",
        "Tell me you're a {} without telling me",
        "Things that just make sense:",
        "How it started vs how it's going",
        "Did you know",
        "Watch until the end",
        "Story time:",
    ]

    # Popular emojis for TikTok
    POPULAR_EMOJIS = [
        "✨", "💀", "😭", "🤣", "❤️", "🔥", "💯", "👀", "🙌", "💪",
        "🎵", "🎶", "😍", "🥺", "😂", "💕", "⭐", "🌟", "💫", "🤯",
    ]

    def __init__(self, config: Optional[Config] = None):
        """Initialize the TikTok formatter."""
        super().__init__(config)

    def get_platform_name(self) -> str:
        """Get the platform name."""
        return "tiktok"

    def get_max_hashtags(self) -> int:
        """Get maximum recommended hashtags for TikTok."""
        return self.config.seo_config.max_hashtags_tiktok

    def format(
        self,
        title: str,
        description: str,
        hashtags: list[str],
        language: str = "en",
        include_emojis: bool = True,
        viral_hook: Optional[str] = None,
    ) -> FormattedContent:
        """
        Format content for TikTok viral potential.

        Args:
            title: Video title/hook
            description: Video description
            hashtags: List of hashtags
            language: Content language
            include_emojis: Whether to add emojis
            viral_hook: Optional viral hook pattern

        Returns:
            FormattedContent optimized for TikTok
        """
        # Format the caption (TikTok combines title and description)
        formatted_caption = self._format_viral_caption(
            title,
            description,
            include_emojis,
            viral_hook,
        )

        # Format hashtags (TikTok uses fewer, more targeted hashtags)
        formatted_hashtags = self.format_hashtags(
            hashtags,
            max_count=self.get_max_hashtags(),
        )

        # Ensure critical TikTok hashtags
        formatted_hashtags = self._ensure_tiktok_hashtags(formatted_hashtags)

        # Create full caption with hashtags
        full_caption = self._combine_caption_and_hashtags(
            formatted_caption,
            formatted_hashtags,
        )

        # TikTok doesn't have separate title/description like YouTube
        content = FormattedContent(
            title=title[:50],  # Short title for reference
            description=formatted_caption,
            hashtags=formatted_hashtags,
            tags=[],  # TikTok doesn't use separate tags
            caption=full_caption,
            platform="tiktok",
            language=language,
            character_counts={
                "caption": len(full_caption),
                "caption_without_hashtags": len(formatted_caption),
            },
        )

        # Check limits
        content.warnings = self.check_limits(content)

        return content

    def _format_viral_caption(
        self,
        title: str,
        description: str,
        include_emojis: bool,
        viral_hook: Optional[str],
    ) -> str:
        """
        Format caption with viral TikTok style.

        TikTok captions are:
        - Short and punchy
        - Often use viral hooks
        - Include emojis
        - Create curiosity or relatability
        """
        lines = []

        # Add viral hook if provided or appropriate
        if viral_hook:
            lines.append(viral_hook)
        elif title and any(word in title.lower() for word in ['how', 'why', 'what', 'secret']):
            lines.append("Wait for it... 👀")

        # Add main content
        # TikTok captions should be short - max 2-3 sentences
        main_content = description.split('.')[0] if description else title
        main_content = self.truncate_text(main_content, 100, suffix="")

        if include_emojis:
            main_content = self._add_strategic_emojis(main_content)

        lines.append(main_content)

        # Combine
        caption = "\n".join(lines) if lines else title

        return caption

    def _add_strategic_emojis(self, text: str) -> str:
        """Add emojis strategically to text."""
        # Add emoji at end if not present
        if not any(emoji in text for emoji in self.POPULAR_EMOJIS):
            emoji = random.choice(self.POPULAR_EMOJIS[:10])
            text = f"{text} {emoji}"

        return text

    def _ensure_tiktok_hashtags(self, hashtags: list[str]) -> list[str]:
        """Ensure critical TikTok hashtags are included."""
        critical_hashtags = ["#fyp", "#foryou"]

        for critical in critical_hashtags:
            if critical not in hashtags and len(hashtags) < self.limits.tiktok_hashtags:
                hashtags.append(critical)

        return hashtags

    def _combine_caption_and_hashtags(
        self,
        caption: str,
        hashtags: list[str],
    ) -> str:
        """
        Combine caption with hashtags for TikTok.

        TikTok captions include hashtags inline or at the end.
        """
        hashtag_str = " ".join(hashtags)

        # Check total length
        total_length = len(caption) + len(hashtag_str) + 2

        if total_length > self.limits.tiktok_caption:
            # Truncate caption to fit
            max_caption = self.limits.tiktok_caption - len(hashtag_str) - 10
            caption = self.truncate_text(caption, max_caption)

        return f"{caption}\n\n{hashtag_str}"

    def check_limits(self, content: FormattedContent) -> list[str]:
        """Check TikTok-specific limits."""
        warnings = []

        caption_length = content.character_counts.get("caption", 0)

        if caption_length > self.limits.tiktok_caption:
            warnings.append(
                f"Caption exceeds {self.limits.tiktok_caption} character limit "
                f"(current: {caption_length})"
            )

        if len(content.hashtags) > 5:
            warnings.append(
                "TikTok recommends 3-5 hashtags for optimal reach"
            )

        # Check for essential hashtags
        essential = ["#fyp", "#foryou", "#foryoupage"]
        has_essential = any(tag in content.hashtags for tag in essential)
        if not has_essential:
            warnings.append(
                "Consider adding #fyp or #foryou for better discoverability"
            )

        return warnings

    def create_viral_hook(
        self,
        content_type: str,
        topic: str,
    ) -> str:
        """
        Create a viral hook based on content type.

        Args:
            content_type: Type of content (tutorial, comedy, story, etc.)
            topic: Content topic

        Returns:
            Viral hook string
        """
        hooks = {
            "tutorial": [
                f"Learn {topic} in 60 seconds ⏱️",
                f"{topic} hack you need to know 🤯",
                f"The {topic} tip that changed everything ✨",
            ],
            "comedy": [
                f"When {topic} hits different 💀",
                f"Nobody: \nMe during {topic}: 😂",
                f"POV: You just discovered {topic}",
            ],
            "story": [
                f"Story time: {topic} 📖",
                f"The time I learned about {topic}...",
                f"You won't believe what happened with {topic}",
            ],
            "review": [
                f"Honest {topic} review 💯",
                f"Is {topic} worth it? Let's find out",
                f"{topic}: expectation vs reality",
            ],
            "transformation": [
                f"How it started vs how it's going: {topic}",
                f"{topic} glow up ✨",
                f"My {topic} journey",
            ],
        }

        content_hooks = hooks.get(content_type.lower(), hooks["tutorial"])
        return random.choice(content_hooks)

    def generate_trending_caption(
        self,
        topic: str,
        style: str = "casual",
        include_cta: bool = True,
    ) -> str:
        """
        Generate a trending-style TikTok caption.

        Args:
            topic: Content topic
            style: Caption style (casual, funny, informative)
            include_cta: Include call-to-action

        Returns:
            Trending-style caption
        """
        styles = {
            "casual": [
                f"Just {topic} things ✨",
                f"When {topic} > everything else",
                f"This is the {topic} content you needed",
            ],
            "funny": [
                f"Me @ {topic}: 💀",
                f"The way {topic} lives rent free in my head",
                f"Caught in 4k doing {topic}",
            ],
            "informative": [
                f"Everything you need to know about {topic} 📚",
                f"{topic} explained in under a minute",
                f"Here's the truth about {topic}",
            ],
        }

        caption = random.choice(styles.get(style, styles["casual"]))

        if include_cta:
            ctas = [
                "Follow for more! 👆",
                "Save this for later! 📌",
                "Drop a comment if you agree! 💬",
                "Share with someone who needs this! 📤",
            ]
            caption += f"\n\n{random.choice(ctas)}"

        return caption

    def optimize_for_algorithm(
        self,
        caption: str,
        hashtags: list[str],
    ) -> tuple[str, list[str]]:
        """
        Optimize caption and hashtags for TikTok algorithm.

        Args:
            caption: Original caption
            hashtags: Original hashtags

        Returns:
            Tuple of (optimized_caption, optimized_hashtags)
        """
        # TikTok algorithm tips:
        # 1. Keep captions short but engaging
        # 2. Use 3-5 relevant hashtags
        # 3. Include trending hashtags if relevant
        # 4. Add a hook in first line

        # Optimize caption
        if len(caption) > 150:
            # Get first sentence or truncate
            first_sentence = caption.split('.')[0]
            caption = first_sentence[:150]

        # Ensure emoji presence
        if not any(char in caption for char in '✨💀😭🤣❤️🔥💯👀'):
            caption += " ✨"

        # Optimize hashtags
        # Keep niche + broad mix
        optimized_tags = []

        # Add FYP type hashtag
        fyp_tags = ["#fyp", "#foryou", "#foryoupage"]
        optimized_tags.append(random.choice(fyp_tags))

        # Add content-specific hashtags (keep 2-3)
        content_tags = [tag for tag in hashtags if tag not in fyp_tags]
        optimized_tags.extend(content_tags[:3])

        return caption, optimized_tags
