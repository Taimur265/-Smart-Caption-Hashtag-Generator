# Smart Caption & Hashtag Generator

Generate SEO-optimized descriptions, captions, and hashtags for your video content across multiple platforms.

## Features

- **Video Content Analysis** - Transcribe videos and analyze content using AI
- **Platform-Specific Formatting** - Optimized for YouTube SEO and TikTok viral style
- **Trending Hashtag Research** - Research and score relevant hashtags
- **Multi-Language Support** - Generate content in 12+ languages with localized hashtags
- **Character Optimization** - Automatic optimization for platform limits
- **Keyword Density Analysis** - SEO scoring and recommendations for YouTube

## Installation

### Prerequisites

- Python 3.9+
- FFmpeg (for video transcription)
- Anthropic API key

### Install from source

```bash
# Clone the repository
git clone https://github.com/yourusername/smart-caption-generator.git
cd smart-caption-generator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# For transcription support
pip install openai-whisper yt-dlp
```

### Configuration

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Add your API keys to `.env`:
```env
ANTHROPIC_API_KEY=your_anthropic_api_key_here
YOUTUBE_API_KEY=your_youtube_api_key_here  # Optional, for trending data
```

## Quick Start

### Command Line Interface

```bash
# Generate YouTube content
caption-gen generate "Tutorial on Python basics for beginners" -p youtube

# Generate TikTok content
caption-gen generate "Quick recipe for chocolate cake" -p tiktok

# Transcribe and generate from video
caption-gen transcribe "https://youtube.com/watch?v=..." -p youtube

# Generate hashtags only
caption-gen hashtags "Gaming stream Minecraft" -p tiktok -c 5

# Analyze SEO of existing content
caption-gen analyze -t "My Video Title" -d "Description..." -k "keyword1" -k "keyword2"

# Check configuration
caption-gen config

# List supported languages
caption-gen languages
```

### Python API

```python
from src.generator import CaptionGenerator

# Initialize generator
generator = CaptionGenerator()

# Generate YouTube content
result = generator.generate(
    content="Tutorial on building REST APIs with Python and FastAPI",
    platform="youtube",
    language="en",
    keywords=["Python", "FastAPI", "REST API"],
)

print(f"Title: {result.title}")
print(f"Description: {result.description}")
print(f"Hashtags: {' '.join(result.hashtags)}")
print(f"SEO Score: {result.seo_score['score']}/100")
```

## Usage Examples

### YouTube Content Generation

```python
from src.generator import CaptionGenerator

generator = CaptionGenerator()

result = generator.generate(
    content="""
    In this video, we explore 10 must-visit destinations in Japan.
    From the bustling streets of Tokyo to the serene temples of Kyoto,
    discover the best of Japanese culture, food, and landscapes.
    """,
    platform="youtube",
    language="en",
    keywords=["Japan travel", "Tokyo", "Kyoto", "travel guide"],
    include_timestamps=True,
)

# Access all generated content
print(result.title)           # SEO-optimized title
print(result.description)     # Full description with timestamps
print(result.hashtags)        # List of hashtags
print(result.tags)            # YouTube backend tags
print(result.seo_score)       # SEO analysis
```

### TikTok Viral Content

```python
result = generator.generate(
    content="Morning skincare routine with affordable products",
    platform="tiktok",
    language="en",
    keywords=["skincare", "routine", "affordable"],
)

print(result.caption)   # Viral-style caption with emojis
print(result.hashtags)  # Trending + niche hashtags
```

### Multi-Language Support

```python
# Generate in Spanish
result = generator.generate(
    content="Recipe for traditional Italian pasta",
    platform="youtube",
    language="es",
    keywords=["receta", "pasta", "italiano"],
)

# Generate in Japanese
result = generator.generate(
    content="Tech review of latest smartphone",
    platform="youtube",
    language="ja",
    keywords=["スマホ", "レビュー", "テック"],
)
```

### Video Transcription

```python
# Transcribe YouTube video
result = generator.generate(
    content="",  # Will be filled by transcription
    platform="youtube",
    video_url="https://youtube.com/watch?v=...",
    keywords=["topic1", "topic2"],
)

# Transcribe local file
from src.services.transcription import TranscriptionService

service = TranscriptionService()
transcription = service.transcribe_file("video.mp4")
print(transcription.text)
print(transcription.get_timestamps())
```

### Hashtag Research Only

```python
hashtags = generator.generate_hashtags_only(
    content="Fitness workout routine",
    platform="youtube",
    count=15,
)
# Returns: ['#fitness', '#workout', '#gym', ...]
```

### SEO Analysis

```python
analysis = generator.analyze_seo(
    title="Python Tutorial for Beginners",
    description="Learn Python programming...",
    tags=["python", "tutorial", "programming"],
    keywords=["Python", "tutorial"],
)

print(f"Score: {analysis['score']}/100")
print(f"Grade: {analysis['grade']}")
print(f"Issues: {analysis['issues']}")
print(f"Recommendations: {analysis['recommendations']}")
```

## Platform Character Limits

| Platform | Content Type | Limit |
|----------|-------------|-------|
| YouTube | Title | 100 chars (60 recommended) |
| YouTube | Description | 5,000 chars |
| YouTube | Tags | 500 chars total |
| TikTok | Caption | 2,200 chars |
| TikTok | Hashtags | 100 (5 recommended) |

## Supported Languages

- English (en)
- Spanish (es)
- French (fr)
- German (de)
- Portuguese (pt)
- Italian (it)
- Japanese (ja)
- Korean (ko)
- Chinese (zh)
- Arabic (ar)
- Hindi (hi)
- Russian (ru)

## Project Structure

```
smart-caption-generator/
├── src/
│   ├── __init__.py
│   ├── generator.py          # Main orchestrator
│   ├── config.py             # Configuration management
│   ├── cli.py                # Command-line interface
│   ├── services/
│   │   ├── transcription.py  # Video transcription
│   │   ├── claude_api.py     # Claude AI integration
│   │   ├── hashtag_research.py # Hashtag research
│   │   └── youtube_api.py    # YouTube Data API
│   ├── formatters/
│   │   ├── base_formatter.py
│   │   ├── youtube_formatter.py
│   │   └── tiktok_formatter.py
│   └── utils/
│       ├── language.py       # Language detection/translation
│       ├── keyword_analyzer.py # SEO keyword analysis
│       └── character_optimizer.py
├── examples/
│   └── basic_usage.py
├── tests/
├── requirements.txt
├── pyproject.toml
├── .env.example
└── README.md
```

## API Reference

### CaptionGenerator

Main class for generating content.

```python
from src.generator import CaptionGenerator

generator = CaptionGenerator(config=None)  # Uses env vars if no config
```

**Methods:**

- `generate(content, platform, language, keywords, video_url, include_timestamps)` - Generate complete content
- `generate_from_text(text, platform, language, keywords)` - Quick generation from text
- `transcribe_video(source, language)` - Transcribe video file or URL
- `generate_hashtags_only(content, platform, language, count)` - Generate only hashtags
- `analyze_seo(title, description, tags, keywords)` - Analyze SEO quality

### Config

Configuration management.

```python
from src.config import Config

config = Config(
    anthropic_api_key="...",
    youtube_api_key="...",
    default_language="en",
    default_platform="youtube",
    claude_model="claude-sonnet-4-20250514",
    temperature=0.7,
)
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- [Anthropic Claude API](https://anthropic.com) for AI text generation
- [OpenAI Whisper](https://github.com/openai/whisper) for transcription
- [YouTube Data API](https://developers.google.com/youtube/v3) for trending data
