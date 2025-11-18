"""Claude API service for AI-powered text generation."""

from typing import Optional
from dataclasses import dataclass
import anthropic

from ..config import Config, PLATFORM_STYLES


@dataclass
class GenerationResult:
    """Result from Claude API generation."""

    content: str
    model: str
    usage: dict


class ClaudeAPIService:
    """Service for generating captions and content using Claude API."""

    def __init__(self, config: Optional[Config] = None):
        """Initialize the Claude API service."""
        self.config = config or Config.from_env()

        if not self.config.anthropic_api_key:
            raise ValueError(
                "Anthropic API key is required. "
                "Set ANTHROPIC_API_KEY environment variable."
            )

        self.client = anthropic.Anthropic(
            api_key=self.config.anthropic_api_key
        )

    def generate_caption(
        self,
        content: str,
        platform: str,
        language: str = "en",
        keywords: Optional[list[str]] = None,
        tone: Optional[str] = None,
        max_length: Optional[int] = None,
    ) -> GenerationResult:
        """
        Generate a platform-optimized caption.

        Args:
            content: Video content description or transcription
            platform: Target platform (youtube, tiktok, instagram)
            language: Target language code
            keywords: Keywords to include for SEO
            tone: Desired tone (overrides platform default)
            max_length: Maximum caption length

        Returns:
            GenerationResult with generated caption
        """
        style = PLATFORM_STYLES.get(platform, PLATFORM_STYLES["youtube"])
        tone = tone or style["tone"]

        # Build the prompt
        prompt = f"""Generate a {platform.upper()} caption for the following video content.

CONTENT:
{content}

REQUIREMENTS:
- Tone: {tone}
- Structure: {style['structure']}
- Language: {language}
- Include a call-to-action: {style['cta']}
{f'- Maximum length: {max_length} characters' if max_length else ''}
{f'- Include these keywords naturally: {", ".join(keywords)}' if keywords else ''}

Generate ONLY the caption text, without any explanations or metadata."""

        response = self.client.messages.create(
            model=self.config.claude_model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            messages=[{"role": "user", "content": prompt}],
        )

        return GenerationResult(
            content=response.content[0].text,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )

    def generate_title(
        self,
        content: str,
        platform: str,
        language: str = "en",
        keywords: Optional[list[str]] = None,
        max_length: int = 100,
    ) -> GenerationResult:
        """
        Generate an SEO-optimized title.

        Args:
            content: Video content description or transcription
            platform: Target platform
            language: Target language code
            keywords: Keywords to include
            max_length: Maximum title length

        Returns:
            GenerationResult with generated title
        """
        prompt = f"""Generate an SEO-optimized {platform.upper()} video title.

CONTENT SUMMARY:
{content[:1000]}

REQUIREMENTS:
- Maximum {max_length} characters
- Language: {language}
- Make it attention-grabbing and clickable
- Include primary keyword near the beginning
{f'- Target keywords: {", ".join(keywords[:3])}' if keywords else ''}

Generate ONLY the title text, without any explanations."""

        response = self.client.messages.create(
            model=self.config.claude_model,
            max_tokens=200,
            temperature=0.8,
            messages=[{"role": "user", "content": prompt}],
        )

        return GenerationResult(
            content=response.content[0].text.strip(),
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )

    def generate_hashtags(
        self,
        content: str,
        platform: str,
        language: str = "en",
        count: int = 10,
        trending_hashtags: Optional[list[str]] = None,
    ) -> GenerationResult:
        """
        Generate relevant hashtags for the content.

        Args:
            content: Video content description or transcription
            platform: Target platform
            language: Target language code
            count: Number of hashtags to generate
            trending_hashtags: Current trending hashtags to consider

        Returns:
            GenerationResult with generated hashtags
        """
        style = PLATFORM_STYLES.get(platform, PLATFORM_STYLES["youtube"])

        prompt = f"""Generate {count} hashtags for a {platform.upper()} video.

CONTENT:
{content[:1500]}

REQUIREMENTS:
- Hashtag style: {style['hashtag_style']}
- Language: {language}
- Mix of broad and niche hashtags
- Format: Return as comma-separated list with # prefix
{f'- Consider these trending hashtags if relevant: {", ".join(trending_hashtags[:10])}' if trending_hashtags else ''}

Generate ONLY the hashtags, comma-separated, without explanations."""

        response = self.client.messages.create(
            model=self.config.claude_model,
            max_tokens=500,
            temperature=0.7,
            messages=[{"role": "user", "content": prompt}],
        )

        return GenerationResult(
            content=response.content[0].text.strip(),
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )

    def generate_description(
        self,
        content: str,
        platform: str,
        language: str = "en",
        keywords: Optional[list[str]] = None,
        include_timestamps: bool = False,
        timestamps: Optional[list[tuple[str, str]]] = None,
        max_length: Optional[int] = None,
    ) -> GenerationResult:
        """
        Generate a full video description with SEO optimization.

        Args:
            content: Video content or transcription
            platform: Target platform
            language: Target language code
            keywords: SEO keywords to include
            include_timestamps: Whether to include chapter timestamps
            timestamps: List of (timestamp, title) tuples for chapters
            max_length: Maximum description length

        Returns:
            GenerationResult with generated description
        """
        style = PLATFORM_STYLES.get(platform, PLATFORM_STYLES["youtube"])

        timestamp_section = ""
        if include_timestamps and timestamps:
            timestamp_section = "\n\nTIMESTAMPS TO INCLUDE:\n"
            timestamp_section += "\n".join(
                f"{ts} - {title}" for ts, title in timestamps
            )

        prompt = f"""Generate a comprehensive {platform.upper()} video description.

CONTENT:
{content}
{timestamp_section}

REQUIREMENTS:
- Tone: {style['tone']}
- Structure: {style['structure']}
- Language: {language}
- Include a compelling hook in the first 2 lines
- Add call-to-action: {style['cta']}
{f'- Maximum length: {max_length} characters' if max_length else ''}
{f'- Naturally incorporate these keywords: {", ".join(keywords)}' if keywords else ''}

STRUCTURE:
1. Hook/Summary (first 2 lines visible in preview)
2. Detailed description
3. Timestamps/Chapters (if provided)
4. Call-to-action
5. Social links placeholder

Generate ONLY the description, without explanations."""

        response = self.client.messages.create(
            model=self.config.claude_model,
            max_tokens=self.config.max_tokens,
            temperature=0.7,
            messages=[{"role": "user", "content": prompt}],
        )

        return GenerationResult(
            content=response.content[0].text,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )

    def analyze_content(
        self,
        content: str,
        language: str = "en",
    ) -> GenerationResult:
        """
        Analyze content to extract topics, themes, and keyword suggestions.

        Args:
            content: Video content or transcription
            language: Content language

        Returns:
            GenerationResult with analysis in structured format
        """
        prompt = f"""Analyze this video content and extract key information.

CONTENT:
{content}

Provide analysis in this exact format:
MAIN_TOPIC: [single main topic]
SECONDARY_TOPICS: [comma-separated list]
TARGET_AUDIENCE: [description of target audience]
CONTENT_TYPE: [tutorial/review/entertainment/news/vlog/etc]
SUGGESTED_KEYWORDS: [comma-separated SEO keywords]
EMOTIONAL_TONE: [informative/entertaining/inspiring/etc]
KEY_TAKEAWAYS: [3-5 bullet points]

Be concise and specific."""

        response = self.client.messages.create(
            model=self.config.claude_model,
            max_tokens=1000,
            temperature=0.3,
            messages=[{"role": "user", "content": prompt}],
        )

        return GenerationResult(
            content=response.content[0].text,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )

    def translate_content(
        self,
        content: str,
        target_language: str,
        content_type: str = "caption",
    ) -> GenerationResult:
        """
        Translate content while preserving SEO value and platform style.

        Args:
            content: Content to translate
            target_language: Target language code
            content_type: Type of content (caption, title, description)

        Returns:
            GenerationResult with translated content
        """
        prompt = f"""Translate this {content_type} to {target_language}.

ORIGINAL:
{content}

REQUIREMENTS:
- Preserve the tone and style
- Adapt cultural references appropriately
- Keep hashtags relevant in target language
- Maintain SEO value with localized keywords

Provide ONLY the translation, no explanations."""

        response = self.client.messages.create(
            model=self.config.claude_model,
            max_tokens=self.config.max_tokens,
            temperature=0.3,
            messages=[{"role": "user", "content": prompt}],
        )

        return GenerationResult(
            content=response.content[0].text,
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
        )
