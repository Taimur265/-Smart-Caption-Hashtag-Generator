"""Keyword density analysis for SEO optimization."""

import re
from collections import Counter
from typing import Optional
from dataclasses import dataclass, field

from ..config import SEOConfig


@dataclass
class KeywordAnalysis:
    """Results of keyword density analysis."""

    total_words: int
    unique_words: int
    keyword_densities: dict[str, float]
    warnings: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)

    def get_primary_keywords(self, min_density: float = 1.0) -> list[str]:
        """Get keywords above minimum density threshold."""
        return [
            kw for kw, density in self.keyword_densities.items()
            if density >= min_density
        ]

    def is_seo_optimized(self, target_keywords: list[str]) -> bool:
        """Check if target keywords have good density."""
        for keyword in target_keywords:
            density = self.keyword_densities.get(keyword.lower(), 0)
            if density < 1.0 or density > 3.0:
                return False
        return True


class KeywordAnalyzer:
    """Analyze and optimize keyword density for SEO."""

    # Common stop words to ignore
    STOP_WORDS = {
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare',
        'ought', 'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by',
        'from', 'as', 'into', 'like', 'through', 'after', 'over', 'between',
        'out', 'against', 'during', 'without', 'before', 'under', 'around',
        'among', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she',
        'it', 'we', 'they', 'what', 'which', 'who', 'when', 'where', 'why',
        'how', 'all', 'each', 'every', 'both', 'few', 'more', 'most', 'other',
        'some', 'such', 'no', 'not', 'only', 'own', 'same', 'so', 'than',
        'too', 'very', 'just', 'also', 'now', 'and', 'but', 'or', 'if',
        'then', 'else', 'there', 'here', 'their', 'your', 'our', 'its',
        "i'm", "you're", "we're", "they're", "it's", "that's", "what's",
    }

    def __init__(self, config: Optional[SEOConfig] = None):
        """Initialize the keyword analyzer."""
        self.config = config or SEOConfig()

    def analyze(
        self,
        text: str,
        target_keywords: Optional[list[str]] = None,
    ) -> KeywordAnalysis:
        """
        Analyze keyword density in text.

        Args:
            text: Text to analyze
            target_keywords: Optional list of keywords to specifically track

        Returns:
            KeywordAnalysis with density information
        """
        # Tokenize text
        words = self._tokenize(text)
        total_words = len(words)

        if total_words == 0:
            return KeywordAnalysis(
                total_words=0,
                unique_words=0,
                keyword_densities={},
                warnings=["Text is empty"],
            )

        # Count word frequencies
        word_counts = Counter(words)
        unique_words = len(word_counts)

        # Calculate densities
        densities = {}
        for word, count in word_counts.items():
            density = (count / total_words) * 100
            densities[word] = round(density, 2)

        # Add target keywords even if not found
        if target_keywords:
            for keyword in target_keywords:
                kw_lower = keyword.lower()
                if kw_lower not in densities:
                    densities[kw_lower] = 0.0

        # Generate analysis
        analysis = KeywordAnalysis(
            total_words=total_words,
            unique_words=unique_words,
            keyword_densities=densities,
        )

        # Check for issues
        analysis.warnings = self._generate_warnings(densities, target_keywords)
        analysis.suggestions = self._generate_suggestions(densities, target_keywords)

        return analysis

    def _tokenize(self, text: str) -> list[str]:
        """Tokenize text into words, removing stop words."""
        # Convert to lowercase and extract words
        text = text.lower()
        words = re.findall(r'\b[a-z]+\b', text)

        # Filter stop words and very short words
        filtered = [
            word for word in words
            if word not in self.STOP_WORDS and len(word) > 2
        ]

        return filtered

    def _generate_warnings(
        self,
        densities: dict[str, float],
        target_keywords: Optional[list[str]],
    ) -> list[str]:
        """Generate warnings based on density analysis."""
        warnings = []

        # Check for keyword stuffing
        for word, density in densities.items():
            if density > self.config.max_keyword_density:
                warnings.append(
                    f"Keyword '{word}' appears too frequently ({density}%). "
                    f"Reduce to below {self.config.max_keyword_density}%"
                )

        # Check if target keywords are missing
        if target_keywords:
            for keyword in target_keywords:
                kw_lower = keyword.lower()
                density = densities.get(kw_lower, 0)

                if density == 0:
                    warnings.append(
                        f"Target keyword '{keyword}' not found in text"
                    )
                elif density < self.config.min_keyword_density:
                    warnings.append(
                        f"Target keyword '{keyword}' has low density ({density}%). "
                        f"Increase to at least {self.config.min_keyword_density}%"
                    )

        return warnings

    def _generate_suggestions(
        self,
        densities: dict[str, float],
        target_keywords: Optional[list[str]],
    ) -> list[str]:
        """Generate SEO improvement suggestions."""
        suggestions = []

        # Sort by density
        sorted_keywords = sorted(
            densities.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # Suggest primary keyword if not specified
        if not target_keywords and sorted_keywords:
            top_keyword = sorted_keywords[0][0]
            suggestions.append(
                f"Consider using '{top_keyword}' as your primary keyword "
                f"(current density: {sorted_keywords[0][1]}%)"
            )

        # Suggest optimal density range
        if target_keywords:
            for keyword in target_keywords:
                kw_lower = keyword.lower()
                density = densities.get(kw_lower, 0)

                if density < self.config.optimal_keyword_density:
                    suggestions.append(
                        f"Increase '{keyword}' usage to reach optimal "
                        f"{self.config.optimal_keyword_density}% density"
                    )
                elif density > self.config.optimal_keyword_density + 0.5:
                    suggestions.append(
                        f"Consider reducing '{keyword}' slightly for natural reading"
                    )

        # Suggest LSI keywords (related terms)
        if len(sorted_keywords) > 5:
            potential_lsi = [kw for kw, d in sorted_keywords[1:6]]
            suggestions.append(
                f"Related keywords to emphasize: {', '.join(potential_lsi)}"
            )

        return suggestions

    def calculate_keyword_density(
        self,
        text: str,
        keyword: str,
    ) -> float:
        """
        Calculate density for a specific keyword.

        Args:
            text: Text to analyze
            keyword: Keyword to find

        Returns:
            Keyword density as percentage
        """
        words = self._tokenize(text)
        if not words:
            return 0.0

        keyword_lower = keyword.lower()
        count = sum(1 for word in words if word == keyword_lower)

        return round((count / len(words)) * 100, 2)

    def optimize_text(
        self,
        text: str,
        target_keywords: list[str],
        target_density: Optional[float] = None,
    ) -> tuple[str, KeywordAnalysis]:
        """
        Analyze text and provide optimization guidance.

        Note: This method analyzes and provides guidance but doesn't
        modify text automatically. Use Claude API for actual rewriting.

        Args:
            text: Text to optimize
            target_keywords: Keywords to optimize for
            target_density: Target density percentage

        Returns:
            Tuple of (original text, analysis with optimization guidance)
        """
        target_density = target_density or self.config.optimal_keyword_density

        analysis = self.analyze(text, target_keywords)

        # Add specific optimization suggestions
        for keyword in target_keywords:
            kw_lower = keyword.lower()
            current_density = analysis.keyword_densities.get(kw_lower, 0)

            if current_density < target_density:
                words_to_add = self._calculate_words_to_add(
                    analysis.total_words,
                    current_density,
                    target_density,
                )
                analysis.suggestions.append(
                    f"Add '{keyword}' approximately {words_to_add} more times "
                    f"to reach {target_density}% density"
                )

        return text, analysis

    def _calculate_words_to_add(
        self,
        total_words: int,
        current_density: float,
        target_density: float,
    ) -> int:
        """Calculate how many keyword instances to add."""
        current_count = int((current_density / 100) * total_words)
        target_count = int((target_density / 100) * total_words)
        return max(0, target_count - current_count)

    def extract_keywords(
        self,
        text: str,
        max_keywords: int = 10,
        min_length: int = 4,
    ) -> list[tuple[str, float]]:
        """
        Extract top keywords from text with their densities.

        Args:
            text: Text to analyze
            max_keywords: Maximum keywords to return
            min_length: Minimum word length

        Returns:
            List of (keyword, density) tuples sorted by density
        """
        words = self._tokenize(text)
        words = [w for w in words if len(w) >= min_length]

        if not words:
            return []

        word_counts = Counter(words)
        total = len(words)

        keywords = [
            (word, round((count / total) * 100, 2))
            for word, count in word_counts.most_common(max_keywords)
        ]

        return keywords

    def get_youtube_seo_score(
        self,
        title: str,
        description: str,
        tags: list[str],
        target_keywords: list[str],
    ) -> dict:
        """
        Calculate SEO score for YouTube content.

        Args:
            title: Video title
            description: Video description
            tags: Video tags
            target_keywords: Target keywords

        Returns:
            Dictionary with scores and recommendations
        """
        score = 0
        max_score = 100
        issues = []
        recommendations = []

        # Check title (30 points)
        title_lower = title.lower()
        for keyword in target_keywords:
            if keyword.lower() in title_lower:
                score += 15
                if title_lower.startswith(keyword.lower()):
                    score += 5  # Bonus for keyword at start
                break
        else:
            issues.append("Primary keyword missing from title")
            recommendations.append("Add main keyword at the beginning of title")

        if len(title) > 60:
            issues.append("Title may be truncated in search results")
            score -= 5

        # Check description (40 points)
        desc_analysis = self.analyze(description, target_keywords)

        for keyword in target_keywords:
            density = desc_analysis.keyword_densities.get(keyword.lower(), 0)
            if 1.0 <= density <= 3.0:
                score += 10
            elif density > 0:
                score += 5
            else:
                issues.append(f"Keyword '{keyword}' not in description")

        # First 150 characters are most important
        first_lines = description[:150].lower()
        if any(kw.lower() in first_lines for kw in target_keywords):
            score += 10
        else:
            recommendations.append("Add primary keyword in first 2 lines")

        # Check tags (30 points)
        tags_lower = [t.lower() for t in tags]
        for keyword in target_keywords:
            if keyword.lower() in tags_lower:
                score += 10
            else:
                recommendations.append(f"Add '{keyword}' to tags")

        return {
            "score": min(score, max_score),
            "max_score": max_score,
            "grade": self._get_grade(score),
            "issues": issues,
            "recommendations": recommendations,
        }

    def _get_grade(self, score: int) -> str:
        """Convert score to letter grade."""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"
