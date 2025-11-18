"""Basic usage examples for Smart Caption Generator."""

from src.generator import CaptionGenerator
from src.config import Config


def example_youtube_generation():
    """Generate YouTube content from a text description."""
    print("=" * 50)
    print("Example 1: YouTube Content Generation")
    print("=" * 50)

    # Initialize generator
    generator = CaptionGenerator()

    # Define video content
    content = """
    In this tutorial, we'll learn how to build a REST API using Python and FastAPI.
    We'll cover setting up the project, creating endpoints, handling requests,
    database integration with SQLAlchemy, authentication with JWT tokens,
    and deploying to production. By the end, you'll have a fully functional
    API ready for your applications.
    """

    # Generate content
    result = generator.generate(
        content=content,
        platform="youtube",
        language="en",
        keywords=["Python", "FastAPI", "REST API", "tutorial"],
    )

    # Display results
    print(f"\nTitle: {result.title}")
    print(f"\nDescription:\n{result.description[:500]}...")
    print(f"\nHashtags: {' '.join(result.hashtags)}")
    print(f"\nTags: {', '.join(result.tags[:10])}")

    if result.seo_score:
        print(f"\nSEO Score: {result.seo_score['score']}/100 ({result.seo_score['grade']})")

    return result


def example_tiktok_generation():
    """Generate TikTok viral content."""
    print("\n" + "=" * 50)
    print("Example 2: TikTok Viral Content")
    print("=" * 50)

    generator = CaptionGenerator()

    content = """
    Quick 60-second recipe for the perfect avocado toast.
    Crispy sourdough, perfectly ripe avocado, everything bagel seasoning,
    and a perfectly poached egg on top. Breakfast goals!
    """

    result = generator.generate(
        content=content,
        platform="tiktok",
        language="en",
        keywords=["avocado toast", "breakfast", "recipe"],
    )

    print(f"\nCaption:\n{result.caption}")
    print(f"\nHashtags: {' '.join(result.hashtags)}")

    return result


def example_hashtags_only():
    """Generate hashtags for a topic."""
    print("\n" + "=" * 50)
    print("Example 3: Hashtag Generation Only")
    print("=" * 50)

    generator = CaptionGenerator()

    # For YouTube
    youtube_hashtags = generator.generate_hashtags_only(
        content="Gaming stream playing Minecraft survival mode",
        platform="youtube",
        count=15,
    )
    print(f"\nYouTube Hashtags: {' '.join(youtube_hashtags)}")

    # For TikTok
    tiktok_hashtags = generator.generate_hashtags_only(
        content="Gaming stream playing Minecraft survival mode",
        platform="tiktok",
        count=5,
    )
    print(f"\nTikTok Hashtags: {' '.join(tiktok_hashtags)}")

    return youtube_hashtags, tiktok_hashtags


def example_multilanguage():
    """Generate content in different languages."""
    print("\n" + "=" * 50)
    print("Example 4: Multi-language Support")
    print("=" * 50)

    generator = CaptionGenerator()

    content = """
    Travel vlog exploring the beautiful streets of Paris.
    Visiting the Eiffel Tower, Louvre Museum, and local cafes.
    Experience the charm of the City of Light.
    """

    # Generate in Spanish
    result_es = generator.generate(
        content=content,
        platform="youtube",
        language="es",
        keywords=["Paris", "viaje", "vlog"],
    )

    print(f"\nSpanish Title: {result_es.title}")
    print(f"Spanish Hashtags: {' '.join(result_es.hashtags)}")

    return result_es


def example_seo_analysis():
    """Analyze SEO of existing content."""
    print("\n" + "=" * 50)
    print("Example 5: SEO Analysis")
    print("=" * 50)

    generator = CaptionGenerator()

    analysis = generator.analyze_seo(
        title="Python Tutorial for Beginners - Learn Python in 1 Hour",
        description="""
        Learn Python programming from scratch in this beginner-friendly tutorial.
        We'll cover variables, data types, loops, functions, and more.
        Perfect for those just starting their coding journey.

        Topics covered:
        - Installing Python
        - Basic syntax
        - Variables and data types
        - Control flow
        - Functions
        - Working with files
        """,
        tags=["python", "tutorial", "programming", "beginner", "coding"],
        keywords=["Python", "tutorial", "beginner"],
    )

    print(f"\nSEO Score: {analysis['score']}/100")
    print(f"Grade: {analysis['grade']}")

    if analysis.get("issues"):
        print("\nIssues:")
        for issue in analysis["issues"]:
            print(f"  - {issue}")

    if analysis.get("recommendations"):
        print("\nRecommendations:")
        for rec in analysis["recommendations"]:
            print(f"  - {rec}")

    return analysis


def example_custom_config():
    """Use custom configuration."""
    print("\n" + "=" * 50)
    print("Example 6: Custom Configuration")
    print("=" * 50)

    # Create custom config
    config = Config(
        default_language="en",
        default_platform="youtube",
        claude_model="claude-sonnet-4-20250514",
        temperature=0.8,  # More creative
    )

    # Adjust SEO settings
    config.seo_config.max_hashtags_youtube = 20
    config.seo_config.optimal_keyword_density = 2.5

    generator = CaptionGenerator(config)

    print("Custom configuration applied:")
    print(f"  - Model: {config.claude_model}")
    print(f"  - Temperature: {config.temperature}")
    print(f"  - Max YouTube Hashtags: {config.seo_config.max_hashtags_youtube}")

    return generator


if __name__ == "__main__":
    # Note: Requires ANTHROPIC_API_KEY to be set
    print("Smart Caption Generator - Usage Examples")
    print("=" * 50)
    print("\nNote: Make sure ANTHROPIC_API_KEY is set in your environment")
    print("or in a .env file before running these examples.\n")

    # Uncomment examples to run them:

    # example_youtube_generation()
    # example_tiktok_generation()
    # example_hashtags_only()
    # example_multilanguage()
    # example_seo_analysis()
    # example_custom_config()

    print("\nUncomment the examples in this file to run them.")
