"""Language detection and translation utilities."""

from typing import Optional

try:
    from langdetect import detect, detect_langs, LangDetectException
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False

try:
    from deep_translator import GoogleTranslator
    TRANSLATOR_AVAILABLE = True
except ImportError:
    TRANSLATOR_AVAILABLE = False

from ..config import SUPPORTED_LANGUAGES


class LanguageDetector:
    """Detect language of text content."""

    def __init__(self):
        """Initialize the language detector."""
        if not LANGDETECT_AVAILABLE:
            raise ImportError(
                "langdetect is not installed. Install with: pip install langdetect"
            )

    def detect(self, text: str) -> str:
        """
        Detect the language of text.

        Args:
            text: Text to analyze

        Returns:
            ISO 639-1 language code
        """
        if not text or len(text.strip()) < 10:
            return "en"  # Default to English for very short text

        try:
            return detect(text)
        except LangDetectException:
            return "en"  # Default to English on error

    def detect_with_confidence(self, text: str) -> list[tuple[str, float]]:
        """
        Detect language with confidence scores.

        Args:
            text: Text to analyze

        Returns:
            List of (language_code, probability) tuples
        """
        if not text or len(text.strip()) < 10:
            return [("en", 1.0)]

        try:
            results = detect_langs(text)
            return [(result.lang, result.prob) for result in results]
        except LangDetectException:
            return [("en", 1.0)]

    def is_supported(self, language_code: str) -> bool:
        """Check if a language is supported."""
        return language_code in SUPPORTED_LANGUAGES

    def get_language_name(self, language_code: str) -> str:
        """Get the full name of a language."""
        if language_code in SUPPORTED_LANGUAGES:
            return SUPPORTED_LANGUAGES[language_code]["name"]
        return "Unknown"


class Translator:
    """Translate text between languages."""

    def __init__(self):
        """Initialize the translator."""
        if not TRANSLATOR_AVAILABLE:
            raise ImportError(
                "deep-translator is not installed. "
                "Install with: pip install deep-translator"
            )

    def translate(
        self,
        text: str,
        target_language: str,
        source_language: str = "auto",
    ) -> str:
        """
        Translate text to target language.

        Args:
            text: Text to translate
            target_language: Target language code
            source_language: Source language code (auto-detect if 'auto')

        Returns:
            Translated text
        """
        if not text:
            return text

        # Handle auto-detection
        if source_language == "auto":
            detector = LanguageDetector()
            source_language = detector.detect(text)

        # Don't translate if same language
        if source_language == target_language:
            return text

        try:
            translator = GoogleTranslator(
                source=source_language,
                target=target_language,
            )
            return translator.translate(text)
        except Exception as e:
            # Return original text on error
            return text

    def translate_hashtags(
        self,
        hashtags: list[str],
        target_language: str,
        source_language: str = "en",
    ) -> list[str]:
        """
        Translate hashtags while preserving format.

        Args:
            hashtags: List of hashtags to translate
            target_language: Target language code
            source_language: Source language code

        Returns:
            List of translated hashtags
        """
        translated = []

        for hashtag in hashtags:
            # Remove # prefix
            tag = hashtag.strip('#')

            # Skip if it's a common cross-language hashtag
            universal_tags = {
                "fyp", "foryou", "viral", "trending", "youtube",
                "tiktok", "instagram", "shorts", "reels",
            }
            if tag.lower() in universal_tags:
                translated.append(f"#{tag}")
                continue

            # Translate the tag
            translated_tag = self.translate(
                tag,
                target_language,
                source_language,
            )

            # Clean and format
            clean_tag = translated_tag.replace(' ', '').lower()
            translated.append(f"#{clean_tag}")

        return translated

    def localize_caption(
        self,
        caption: str,
        target_language: str,
        source_language: str = "en",
        preserve_emojis: bool = True,
        preserve_hashtags: bool = True,
    ) -> str:
        """
        Localize a caption for a specific language/region.

        Args:
            caption: Caption to localize
            target_language: Target language code
            source_language: Source language code
            preserve_emojis: Keep emojis unchanged
            preserve_hashtags: Keep hashtags unchanged

        Returns:
            Localized caption
        """
        import re

        # Extract elements to preserve
        preserved = {}

        # Preserve emojis
        if preserve_emojis:
            emoji_pattern = re.compile(
                "["
                "\U0001F600-\U0001F64F"  # emoticons
                "\U0001F300-\U0001F5FF"  # symbols & pictographs
                "\U0001F680-\U0001F6FF"  # transport & map symbols
                "\U0001F1E0-\U0001F1FF"  # flags
                "\U00002702-\U000027B0"
                "\U000024C2-\U0001F251"
                "]+",
                flags=re.UNICODE
            )
            emojis = emoji_pattern.findall(caption)
            for i, emoji in enumerate(emojis):
                placeholder = f"__EMOJI_{i}__"
                caption = caption.replace(emoji, placeholder, 1)
                preserved[placeholder] = emoji

        # Preserve hashtags
        if preserve_hashtags:
            hashtag_pattern = re.compile(r'#\w+')
            hashtags = hashtag_pattern.findall(caption)
            for i, hashtag in enumerate(hashtags):
                placeholder = f"__HASHTAG_{i}__"
                caption = caption.replace(hashtag, placeholder, 1)
                preserved[placeholder] = hashtag

        # Translate
        translated = self.translate(caption, target_language, source_language)

        # Restore preserved elements
        for placeholder, original in preserved.items():
            translated = translated.replace(placeholder, original)

        return translated

    def get_localized_hashtags(
        self,
        topic: str,
        language: str,
        count: int = 5,
    ) -> list[str]:
        """
        Get popular localized hashtags for a topic.

        Args:
            topic: Content topic
            language: Target language code
            count: Number of hashtags to generate

        Returns:
            List of localized hashtags
        """
        # Base hashtags in English
        base_hashtags = [
            topic.lower().replace(' ', ''),
            f"{topic.lower().replace(' ', '')}lover",
            f"{topic.lower().replace(' ', '')}life",
        ]

        # Translate if not English
        if language != "en":
            base_hashtags = self.translate_hashtags(
                base_hashtags,
                language,
                "en",
            )
        else:
            base_hashtags = [f"#{tag}" for tag in base_hashtags]

        # Add language-specific trending hashtags
        language_trends = self._get_language_trends(language)
        base_hashtags.extend(language_trends)

        return base_hashtags[:count]

    def _get_language_trends(self, language: str) -> list[str]:
        """Get trending hashtags by language."""
        # Popular hashtags by language
        language_hashtags = {
            "es": ["#parati", "#viral", "#españa", "#mexico", "#latino"],
            "fr": ["#pourtoi", "#france", "#viral", "#paris"],
            "de": ["#fürdich", "#deutschland", "#viral", "#berlin"],
            "pt": ["#brasil", "#viral", "#portugal", "#parati"],
            "it": ["#italia", "#pertè", "#viral", "#roma"],
            "ja": ["#日本", "#おすすめ", "#バイラル"],
            "ko": ["#한국", "#추천", "#바이럴"],
            "zh": ["#中国", "#推荐", "#病毒式"],
            "ar": ["#عربي", "#ترند", "#فايرل"],
            "hi": ["#भारत", "#वायरल", "#ट्रेंडिंग"],
            "ru": ["#россия", "#рекомендации", "#вирусный"],
        }

        return language_hashtags.get(language, [])
