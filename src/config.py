"""Configuration management for Smart Caption Generator."""

import os
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class PlatformLimits(BaseModel):
    """Character limits for different platforms."""

    # YouTube limits
    youtube_title: int = 100
    youtube_description: int = 5000
    youtube_tags_total: int = 500  # Total characters for all tags

    # TikTok limits
    tiktok_caption: int = 2200
    tiktok_hashtags: int = 100  # Recommended max hashtags

    # Instagram limits (for future expansion)
    instagram_caption: int = 2200
    instagram_hashtags: int = 30


class SEOConfig(BaseModel):
    """SEO-related configuration."""

    # Keyword density targets
    min_keyword_density: float = 1.0  # Minimum 1%
    max_keyword_density: float = 3.0  # Maximum 3%
    optimal_keyword_density: float = 2.0  # Target 2%

    # Hashtag settings
    max_hashtags_youtube: int = 15
    max_hashtags_tiktok: int = 5
    trending_hashtag_weight: float = 1.5  # Weight for trending hashtags

    # Content structure
    include_timestamps: bool = True
    include_chapters: bool = True
    include_cta: bool = True  # Call to action


class TranscriptionConfig(BaseModel):
    """Transcription service configuration."""

    whisper_model: str = Field(default="base", description="Whisper model size")
    language: Optional[str] = None  # Auto-detect if None
    task: str = "transcribe"  # or "translate"

    # Audio processing
    sample_rate: int = 16000
    chunk_length: int = 30  # seconds


class Config(BaseModel):
    """Main configuration for Smart Caption Generator."""

    # API Keys
    anthropic_api_key: str = Field(
        default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", "")
    )
    youtube_api_key: str = Field(
        default_factory=lambda: os.getenv("YOUTUBE_API_KEY", "")
    )

    # Default settings
    default_language: str = Field(
        default_factory=lambda: os.getenv("DEFAULT_LANGUAGE", "en")
    )
    default_platform: str = Field(
        default_factory=lambda: os.getenv("DEFAULT_PLATFORM", "youtube")
    )

    # Sub-configurations
    platform_limits: PlatformLimits = Field(default_factory=PlatformLimits)
    seo_config: SEOConfig = Field(default_factory=SEOConfig)
    transcription_config: TranscriptionConfig = Field(default_factory=TranscriptionConfig)

    # Claude API settings
    claude_model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096
    temperature: float = 0.7

    # Caching
    enable_cache: bool = True
    cache_ttl: int = 3600  # 1 hour

    def validate_api_keys(self) -> dict[str, bool]:
        """Check which API keys are configured."""
        return {
            "anthropic": bool(self.anthropic_api_key),
            "youtube": bool(self.youtube_api_key),
        }

    @classmethod
    def from_env(cls) -> "Config":
        """Create configuration from environment variables."""
        return cls(
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            youtube_api_key=os.getenv("YOUTUBE_API_KEY", ""),
            default_language=os.getenv("DEFAULT_LANGUAGE", "en"),
            default_platform=os.getenv("DEFAULT_PLATFORM", "youtube"),
            transcription_config=TranscriptionConfig(
                whisper_model=os.getenv("WHISPER_MODEL", "base")
            ),
        )


# Supported languages with their localized hashtag prefixes
SUPPORTED_LANGUAGES = {
    "en": {"name": "English", "hashtag_prefix": ""},
    "es": {"name": "Spanish", "hashtag_prefix": ""},
    "fr": {"name": "French", "hashtag_prefix": ""},
    "de": {"name": "German", "hashtag_prefix": ""},
    "pt": {"name": "Portuguese", "hashtag_prefix": ""},
    "it": {"name": "Italian", "hashtag_prefix": ""},
    "ja": {"name": "Japanese", "hashtag_prefix": ""},
    "ko": {"name": "Korean", "hashtag_prefix": ""},
    "zh": {"name": "Chinese", "hashtag_prefix": ""},
    "ar": {"name": "Arabic", "hashtag_prefix": ""},
    "hi": {"name": "Hindi", "hashtag_prefix": ""},
    "ru": {"name": "Russian", "hashtag_prefix": ""},
}

# Platform-specific style guides
PLATFORM_STYLES = {
    "youtube": {
        "tone": "professional and informative",
        "structure": "structured with timestamps and chapters",
        "cta": "subscribe, like, comment, share",
        "hashtag_style": "relevant and searchable",
    },
    "tiktok": {
        "tone": "casual, trendy, and engaging",
        "structure": "short, punchy, emoji-rich",
        "cta": "follow, like, share, duet",
        "hashtag_style": "viral and trending",
    },
    "instagram": {
        "tone": "visually descriptive and engaging",
        "structure": "story-telling with line breaks",
        "cta": "link in bio, save, share",
        "hashtag_style": "mix of niche and popular",
    },
}
