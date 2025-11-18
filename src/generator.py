"""Main Caption Generator orchestrator."""

from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime

from .config import Config
from .services.claude_api import ClaudeAPIService
from .services.hashtag_research import HashtagResearchService
from .services.transcription import TranscriptionService, TranscriptionResult
from .formatters.youtube_formatter import YouTubeFormatter
from .formatters.tiktok_formatter import TikTokFormatter
from .utils.language import LanguageDetector, Translator
from .utils.keyword_analyzer import KeywordAnalyzer
from .utils.character_optimizer import CharacterOptimizer


@dataclass
class GeneratedContent:
    """Complete generated content for a video."""

    title: str
    description: str
    caption: str  # Short-form caption
    hashtags: list[str]
    tags: list[str]  # Platform-specific tags
    keywords: list[str]
    platform: str
    language: str

    # Metadata
    character_counts: dict = field(default_factory=dict)
    seo_score: Optional[dict] = None
    warnings: list[str] = field(default_factory=list)
    generated_at: datetime = field(default_factory=datetime.now)

    # Raw analysis data
    content_analysis: Optional[str] = None
    transcription: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "title": self.title,
            "description": self.description,
            "caption": self.caption,
            "hashtags": self.hashtags,
            "tags": self.tags,
            "keywords": self.keywords,
            "platform": self.platform,
            "language": self.language,
            "character_counts": self.character_counts,
            "seo_score": self.seo_score,
            "warnings": self.warnings,
            "generated_at": self.generated_at.isoformat(),
        }


class CaptionGenerator:
    """Main orchestrator for generating captions and hashtags."""

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize the Caption Generator.

        Args:
            config: Configuration object. If None, loads from environment.
        """
        self.config = config or Config.from_env()

        # Initialize services
        self.claude_service = ClaudeAPIService(self.config)
        self.hashtag_service = HashtagResearchService(self.config)

        # Initialize formatters
        self.youtube_formatter = YouTubeFormatter(self.config)
        self.tiktok_formatter = TikTokFormatter(self.config)

        # Initialize utilities
        self.language_detector = None
        self.translator = None
        self.keyword_analyzer = KeywordAnalyzer(self.config.seo_config)
        self.char_optimizer = CharacterOptimizer(self.config.platform_limits)

        # Lazy load optional services
        self._transcription_service = None

    @property
    def transcription_service(self) -> TranscriptionService:
        """Lazy load transcription service."""
        if self._transcription_service is None:
            self._transcription_service = TranscriptionService(
                self.config.transcription_config
            )
        return self._transcription_service

    def generate(
        self,
        content: str,
        platform: str = "youtube",
        language: str = "en",
        keywords: Optional[list[str]] = None,
        video_url: Optional[str] = None,
        include_timestamps: bool = True,
        auto_translate: bool = False,
    ) -> GeneratedContent:
        """
        Generate complete caption content for a video.

        Args:
            content: Video content description or transcription
            platform: Target platform (youtube, tiktok)
            language: Target language code
            keywords: Optional target keywords for SEO
            video_url: Optional YouTube URL for transcription
            include_timestamps: Include chapter timestamps (YouTube)
            auto_translate: Auto-translate to target language

        Returns:
            GeneratedContent with all generated elements
        """
        # Transcribe video if URL provided
        transcription = None
        if video_url:
            transcription = self.transcribe_video(video_url)
            content = transcription.text

        # Detect language if not specified or needs translation
        if auto_translate or language == "auto":
            detected = self._detect_language(content)
            if language == "auto":
                language = detected

        # Analyze content
        analysis = self.claude_service.analyze_content(content, language)

        # Extract keywords if not provided
        if not keywords:
            keywords = self._extract_keywords_from_analysis(analysis.content)

        # Generate title
        title_result = self.claude_service.generate_title(
            content=content,
            platform=platform,
            language=language,
            keywords=keywords,
        )

        # Generate description
        timestamps = None
        if include_timestamps and transcription:
            timestamps = self._format_timestamps(transcription)

        description_result = self.claude_service.generate_description(
            content=content,
            platform=platform,
            language=language,
            keywords=keywords,
            include_timestamps=include_timestamps,
            timestamps=timestamps,
        )

        # Generate caption
        caption_result = self.claude_service.generate_caption(
            content=content,
            platform=platform,
            language=language,
            keywords=keywords,
        )

        # Research and generate hashtags
        hashtag_research = self.hashtag_service.research_hashtags(
            content=content,
            platform=platform,
            language=language,
        )

        # Generate AI hashtags
        ai_hashtags = self.claude_service.generate_hashtags(
            content=content,
            platform=platform,
            language=language,
            trending_hashtags=hashtag_research.get_top_hashtags(10),
        )

        # Combine hashtags
        all_hashtags = self._merge_hashtags(
            hashtag_research.get_top_hashtags(15),
            self._parse_hashtags(ai_hashtags.content),
            platform,
        )

        # Format for platform
        if platform == "youtube":
            formatted = self.youtube_formatter.format(
                title=title_result.content,
                description=description_result.content,
                hashtags=all_hashtags,
                language=language,
                timestamps=timestamps,
            )
        else:  # tiktok
            formatted = self.tiktok_formatter.format(
                title=title_result.content,
                description=caption_result.content,
                hashtags=all_hashtags,
                language=language,
            )

        # Calculate SEO score (YouTube only)
        seo_score = None
        if platform == "youtube":
            seo_score = self.keyword_analyzer.get_youtube_seo_score(
                title=formatted.title,
                description=formatted.description,
                tags=formatted.tags,
                target_keywords=keywords,
            )

        # Translate if needed
        if auto_translate and language != self._detect_language(content):
            formatted = self._translate_content(formatted, language)

        return GeneratedContent(
            title=formatted.title,
            description=formatted.description,
            caption=formatted.caption,
            hashtags=formatted.hashtags,
            tags=formatted.tags,
            keywords=keywords,
            platform=platform,
            language=language,
            character_counts=formatted.character_counts,
            seo_score=seo_score,
            warnings=formatted.warnings,
            content_analysis=analysis.content,
            transcription=content if video_url else None,
        )

    def generate_from_text(
        self,
        text: str,
        platform: str = "youtube",
        language: str = "en",
        keywords: Optional[list[str]] = None,
    ) -> GeneratedContent:
        """
        Generate content from plain text description.

        Simplified method for quick generation without transcription.

        Args:
            text: Text description of video content
            platform: Target platform
            language: Target language
            keywords: Optional keywords

        Returns:
            GeneratedContent
        """
        return self.generate(
            content=text,
            platform=platform,
            language=language,
            keywords=keywords,
            include_timestamps=False,
        )

    def transcribe_video(
        self,
        source: str,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        """
        Transcribe a video file or YouTube URL.

        Args:
            source: File path or YouTube URL
            language: Language code (auto-detect if None)

        Returns:
            TranscriptionResult
        """
        if source.startswith(('http://', 'https://', 'www.')):
            return self.transcription_service.transcribe_youtube(source, language)
        else:
            return self.transcription_service.transcribe_file(source, language)

    def generate_hashtags_only(
        self,
        content: str,
        platform: str = "youtube",
        language: str = "en",
        count: int = 15,
    ) -> list[str]:
        """
        Generate only hashtags for content.

        Args:
            content: Content description
            platform: Target platform
            language: Language code
            count: Number of hashtags

        Returns:
            List of hashtags
        """
        # Research hashtags
        research = self.hashtag_service.research_hashtags(
            content=content,
            platform=platform,
            language=language,
            max_results=count,
        )

        # Generate AI hashtags
        ai_result = self.claude_service.generate_hashtags(
            content=content,
            platform=platform,
            language=language,
            count=count,
            trending_hashtags=research.get_top_hashtags(10),
        )

        # Merge and return
        return self._merge_hashtags(
            research.get_top_hashtags(count),
            self._parse_hashtags(ai_result.content),
            platform,
        )[:count]

    def analyze_seo(
        self,
        title: str,
        description: str,
        tags: list[str],
        keywords: list[str],
    ) -> dict:
        """
        Analyze SEO quality of existing content.

        Args:
            title: Video title
            description: Video description
            tags: Video tags
            keywords: Target keywords

        Returns:
            SEO analysis results
        """
        return self.keyword_analyzer.get_youtube_seo_score(
            title=title,
            description=description,
            tags=tags,
            target_keywords=keywords,
        )

    def _detect_language(self, text: str) -> str:
        """Detect text language."""
        if self.language_detector is None:
            try:
                self.language_detector = LanguageDetector()
            except ImportError:
                return "en"
        return self.language_detector.detect(text)

    def _extract_keywords_from_analysis(self, analysis: str) -> list[str]:
        """Extract keywords from Claude's analysis."""
        keywords = []

        # Parse the structured analysis
        for line in analysis.split('\n'):
            if line.startswith('SUGGESTED_KEYWORDS:'):
                kw_text = line.replace('SUGGESTED_KEYWORDS:', '').strip()
                keywords = [kw.strip() for kw in kw_text.split(',')]
                break

        # Fallback: extract from keyword analyzer
        if not keywords:
            extracted = self.keyword_analyzer.extract_keywords(analysis, 5)
            keywords = [kw for kw, density in extracted]

        return keywords[:10]

    def _format_timestamps(
        self,
        transcription: TranscriptionResult,
    ) -> list[tuple[str, str]]:
        """Format transcription into chapter timestamps."""
        chapters = self.transcription_service.get_chapter_suggestions(
            transcription,
            min_chapter_duration=60,
        )

        timestamps = []
        for i, chapter in enumerate(chapters):
            # Create chapter title from content
            preview = chapter["text_preview"][:50]
            # Clean up and create title
            title = f"Chapter {i + 1}: {preview}"
            timestamps.append((chapter["timestamp"], title))

        return timestamps

    def _parse_hashtags(self, hashtag_text: str) -> list[str]:
        """Parse hashtags from text."""
        # Split by common separators
        for sep in [',', '\n', '  ']:
            if sep in hashtag_text:
                tags = hashtag_text.split(sep)
                break
        else:
            tags = hashtag_text.split()

        # Clean and format
        cleaned = []
        for tag in tags:
            tag = tag.strip()
            if tag:
                if not tag.startswith('#'):
                    tag = f"#{tag}"
                cleaned.append(tag.lower())

        return cleaned

    def _merge_hashtags(
        self,
        research_hashtags: list[str],
        ai_hashtags: list[str],
        platform: str,
    ) -> list[str]:
        """Merge hashtags from research and AI generation."""
        # Combine and deduplicate
        seen = set()
        merged = []

        # Prioritize AI hashtags (usually more relevant)
        for tag in ai_hashtags:
            tag_lower = tag.lower()
            if tag_lower not in seen:
                seen.add(tag_lower)
                merged.append(tag)

        # Add research hashtags
        for tag in research_hashtags:
            tag_lower = tag.lower()
            if tag_lower not in seen:
                seen.add(tag_lower)
                merged.append(tag)

        # Platform-specific limits
        if platform == "tiktok":
            max_tags = self.config.seo_config.max_hashtags_tiktok
        else:
            max_tags = self.config.seo_config.max_hashtags_youtube

        return merged[:max_tags]

    def _translate_content(
        self,
        formatted,
        target_language: str,
    ):
        """Translate formatted content to target language."""
        if self.translator is None:
            try:
                self.translator = Translator()
            except ImportError:
                return formatted

        # Translate main content
        formatted.title = self.translator.translate(
            formatted.title, target_language
        )
        formatted.description = self.translator.localize_caption(
            formatted.description, target_language
        )
        formatted.caption = self.translator.localize_caption(
            formatted.caption, target_language
        )

        # Translate hashtags
        formatted.hashtags = self.translator.translate_hashtags(
            formatted.hashtags, target_language
        )

        return formatted
