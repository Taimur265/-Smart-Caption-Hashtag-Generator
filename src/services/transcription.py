"""Video transcription service using Whisper."""

import os
import tempfile
import subprocess
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

from ..config import TranscriptionConfig


@dataclass
class TranscriptionResult:
    """Result of a transcription operation."""

    text: str
    language: str
    segments: list[dict]
    duration: float

    def get_timestamps(self) -> list[tuple[float, float, str]]:
        """Get list of (start, end, text) tuples."""
        return [
            (seg["start"], seg["end"], seg["text"].strip())
            for seg in self.segments
        ]

    def format_with_timestamps(self) -> str:
        """Format transcription with timestamps."""
        lines = []
        for start, end, text in self.get_timestamps():
            timestamp = self._format_time(start)
            lines.append(f"[{timestamp}] {text}")
        return "\n".join(lines)

    @staticmethod
    def _format_time(seconds: float) -> str:
        """Format seconds to HH:MM:SS or MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"


class TranscriptionService:
    """Service for transcribing video/audio content."""

    def __init__(self, config: Optional[TranscriptionConfig] = None):
        """Initialize the transcription service."""
        self.config = config or TranscriptionConfig()
        self._model = None

    def _load_model(self):
        """Lazy load the Whisper model."""
        if not WHISPER_AVAILABLE:
            raise ImportError(
                "Whisper is not installed. Install with: "
                "pip install openai-whisper"
            )
        if self._model is None:
            self._model = whisper.load_model(self.config.whisper_model)
        return self._model

    def transcribe_file(
        self,
        file_path: str,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        """
        Transcribe an audio or video file.

        Args:
            file_path: Path to the audio/video file
            language: Language code (e.g., 'en', 'es'). Auto-detect if None.

        Returns:
            TranscriptionResult with text and metadata
        """
        model = self._load_model()

        # Prepare options
        options = {
            "task": self.config.task,
            "verbose": False,
        }
        if language:
            options["language"] = language

        # Transcribe
        result = model.transcribe(file_path, **options)

        return TranscriptionResult(
            text=result["text"].strip(),
            language=result.get("language", language or "unknown"),
            segments=result.get("segments", []),
            duration=result.get("segments", [{}])[-1].get("end", 0) if result.get("segments") else 0,
        )

    def transcribe_youtube(
        self,
        url: str,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        """
        Download and transcribe a YouTube video.

        Args:
            url: YouTube video URL
            language: Language code for transcription

        Returns:
            TranscriptionResult with text and metadata
        """
        # Check if yt-dlp is available
        try:
            subprocess.run(
                ["yt-dlp", "--version"],
                capture_output=True,
                check=True,
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError(
                "yt-dlp is not installed. Install with: pip install yt-dlp"
            )

        # Download audio to temp file
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "audio.mp3"

            # Download audio only
            download_cmd = [
                "yt-dlp",
                "-x",  # Extract audio
                "--audio-format", "mp3",
                "--audio-quality", "0",  # Best quality
                "-o", str(output_path),
                url,
            ]

            result = subprocess.run(
                download_cmd,
                capture_output=True,
                text=True,
            )

            if result.returncode != 0:
                raise RuntimeError(f"Failed to download video: {result.stderr}")

            # Find the actual output file (yt-dlp may add extension)
            audio_files = list(Path(temp_dir).glob("audio.*"))
            if not audio_files:
                raise RuntimeError("No audio file was downloaded")

            audio_file = audio_files[0]

            # Transcribe the downloaded audio
            return self.transcribe_file(str(audio_file), language)

    def extract_key_topics(
        self,
        transcription: TranscriptionResult,
        max_topics: int = 10,
    ) -> list[str]:
        """
        Extract key topics from transcription using simple frequency analysis.

        Args:
            transcription: The transcription result
            max_topics: Maximum number of topics to extract

        Returns:
            List of key topic strings
        """
        # Simple word frequency analysis
        # (Claude API will do better analysis)
        text = transcription.text.lower()

        # Remove common words
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "must", "shall",
            "can", "need", "dare", "ought", "used", "to", "of", "in",
            "for", "on", "with", "at", "by", "from", "as", "into", "like",
            "through", "after", "over", "between", "out", "against",
            "during", "without", "before", "under", "around", "among",
            "this", "that", "these", "those", "i", "you", "he", "she",
            "it", "we", "they", "what", "which", "who", "when", "where",
            "why", "how", "all", "each", "every", "both", "few", "more",
            "most", "other", "some", "such", "no", "not", "only", "own",
            "same", "so", "than", "too", "very", "just", "also", "now",
            "and", "but", "or", "if", "then", "else", "there", "here",
        }

        # Tokenize and count
        words = [
            word.strip(".,!?;:\"'()[]{}")
            for word in text.split()
            if len(word) > 3
        ]

        word_counts = {}
        for word in words:
            if word not in stop_words:
                word_counts[word] = word_counts.get(word, 0) + 1

        # Sort by frequency and return top topics
        sorted_words = sorted(
            word_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return [word for word, count in sorted_words[:max_topics]]

    def get_chapter_suggestions(
        self,
        transcription: TranscriptionResult,
        min_chapter_duration: int = 60,
    ) -> list[dict]:
        """
        Suggest chapter breaks based on transcription segments.

        Args:
            transcription: The transcription result
            min_chapter_duration: Minimum duration for a chapter in seconds

        Returns:
            List of chapter suggestions with timestamps
        """
        if not transcription.segments:
            return []

        chapters = []
        current_chapter_start = 0
        current_chapter_text = []

        for segment in transcription.segments:
            current_chapter_text.append(segment["text"].strip())

            # Check if we should start a new chapter
            segment_end = segment["end"]
            duration = segment_end - current_chapter_start

            if duration >= min_chapter_duration:
                # Create chapter
                chapters.append({
                    "start": current_chapter_start,
                    "end": segment_end,
                    "timestamp": TranscriptionResult._format_time(current_chapter_start),
                    "text_preview": " ".join(current_chapter_text)[:100] + "...",
                })
                current_chapter_start = segment_end
                current_chapter_text = []

        # Add final chapter if there's remaining content
        if current_chapter_text:
            chapters.append({
                "start": current_chapter_start,
                "end": transcription.duration,
                "timestamp": TranscriptionResult._format_time(current_chapter_start),
                "text_preview": " ".join(current_chapter_text)[:100] + "...",
            })

        return chapters
