"""Command-line interface for Smart Caption Generator."""

import json
import sys
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich import print as rprint

from .generator import CaptionGenerator
from .config import Config, SUPPORTED_LANGUAGES


console = Console()


@click.group()
@click.version_option(version="1.0.0")
def main():
    """Smart Caption & Hashtag Generator - Generate SEO-optimized content for videos."""
    pass


@main.command()
@click.argument("content")
@click.option(
    "--platform", "-p",
    type=click.Choice(["youtube", "tiktok"]),
    default="youtube",
    help="Target platform"
)
@click.option(
    "--language", "-l",
    default="en",
    help="Target language code (e.g., en, es, fr)"
)
@click.option(
    "--keywords", "-k",
    multiple=True,
    help="Target keywords for SEO (can be used multiple times)"
)
@click.option(
    "--output", "-o",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format"
)
@click.option(
    "--no-timestamps",
    is_flag=True,
    help="Exclude timestamps from description"
)
def generate(
    content: str,
    platform: str,
    language: str,
    keywords: tuple,
    output: str,
    no_timestamps: bool,
):
    """Generate captions and hashtags from content description.

    CONTENT: Text description of your video content or path to a text file.

    Examples:
        caption-gen generate "Tutorial on Python basics"
        caption-gen generate @content.txt -p tiktok -l es
    """
    try:
        # Check if content is a file path
        if content.startswith("@"):
            file_path = content[1:]
            with open(file_path, "r") as f:
                content = f.read()

        # Initialize generator
        with console.status("[bold green]Initializing generator..."):
            generator = CaptionGenerator()

        # Generate content
        with console.status(f"[bold blue]Generating {platform} content..."):
            result = generator.generate(
                content=content,
                platform=platform,
                language=language,
                keywords=list(keywords) if keywords else None,
                include_timestamps=not no_timestamps,
            )

        # Output results
        if output == "json":
            click.echo(json.dumps(result.to_dict(), indent=2))
        else:
            _display_results(result)

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option(
    "--platform", "-p",
    type=click.Choice(["youtube", "tiktok"]),
    default="youtube",
    help="Target platform"
)
@click.option(
    "--language", "-l",
    default="en",
    help="Target language code"
)
@click.option(
    "--keywords", "-k",
    multiple=True,
    help="Target keywords for SEO"
)
@click.option(
    "--output", "-o",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format"
)
def transcribe(
    url: str,
    platform: str,
    language: str,
    keywords: tuple,
    output: str,
):
    """Transcribe a video and generate captions.

    URL: YouTube video URL or local video file path.

    Examples:
        caption-gen transcribe "https://youtube.com/watch?v=..."
        caption-gen transcribe video.mp4 -p tiktok
    """
    try:
        # Initialize generator
        with console.status("[bold green]Initializing generator..."):
            generator = CaptionGenerator()

        # Transcribe and generate
        with console.status("[bold blue]Transcribing video (this may take a while)..."):
            result = generator.generate(
                content="",  # Will be filled by transcription
                platform=platform,
                language=language,
                keywords=list(keywords) if keywords else None,
                video_url=url,
            )

        # Output results
        if output == "json":
            click.echo(json.dumps(result.to_dict(), indent=2))
        else:
            _display_results(result)

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


@main.command()
@click.argument("content")
@click.option(
    "--platform", "-p",
    type=click.Choice(["youtube", "tiktok", "instagram"]),
    default="youtube",
    help="Target platform"
)
@click.option(
    "--count", "-c",
    default=15,
    help="Number of hashtags to generate"
)
@click.option(
    "--language", "-l",
    default="en",
    help="Target language code"
)
def hashtags(
    content: str,
    platform: str,
    count: int,
    language: str,
):
    """Generate hashtags for content.

    CONTENT: Text description of your content.

    Examples:
        caption-gen hashtags "Cooking recipe for pasta"
        caption-gen hashtags "Gaming stream" -p tiktok -c 5
    """
    try:
        with console.status("[bold green]Generating hashtags..."):
            generator = CaptionGenerator()
            tags = generator.generate_hashtags_only(
                content=content,
                platform=platform,
                language=language,
                count=count,
            )

        # Display hashtags
        console.print("\n[bold]Generated Hashtags:[/bold]")
        console.print(" ".join(tags))
        console.print(f"\n[dim]Count: {len(tags)}[/dim]")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


@main.command()
@click.option(
    "--title", "-t",
    required=True,
    help="Video title"
)
@click.option(
    "--description", "-d",
    required=True,
    help="Video description"
)
@click.option(
    "--tags",
    multiple=True,
    help="Video tags"
)
@click.option(
    "--keywords", "-k",
    multiple=True,
    required=True,
    help="Target keywords"
)
def analyze(
    title: str,
    description: str,
    tags: tuple,
    keywords: tuple,
):
    """Analyze SEO quality of existing content.

    Examples:
        caption-gen analyze -t "My Video" -d "Description..." -k "keyword1" -k "keyword2"
    """
    try:
        generator = CaptionGenerator()
        result = generator.analyze_seo(
            title=title,
            description=description,
            tags=list(tags),
            keywords=list(keywords),
        )

        # Display SEO score
        _display_seo_analysis(result)

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


@main.command()
def languages():
    """List supported languages."""
    table = Table(title="Supported Languages")
    table.add_column("Code", style="cyan")
    table.add_column("Language", style="green")

    for code, info in SUPPORTED_LANGUAGES.items():
        table.add_row(code, info["name"])

    console.print(table)


@main.command()
def config():
    """Show current configuration status."""
    try:
        cfg = Config.from_env()
        api_status = cfg.validate_api_keys()

        table = Table(title="Configuration Status")
        table.add_column("Setting", style="cyan")
        table.add_column("Status", style="green")

        # API Keys
        for api, configured in api_status.items():
            status = "[green]Configured[/green]" if configured else "[red]Not Set[/red]"
            table.add_row(f"{api.title()} API", status)

        # Defaults
        table.add_row("Default Language", cfg.default_language)
        table.add_row("Default Platform", cfg.default_platform)
        table.add_row("Claude Model", cfg.claude_model)

        console.print(table)

        if not all(api_status.values()):
            console.print("\n[yellow]Note:[/yellow] Some API keys are not configured.")
            console.print("Copy .env.example to .env and add your API keys.")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


def _display_results(result):
    """Display generation results in a formatted way."""
    console.print()

    # Title
    console.print(Panel(
        result.title,
        title="[bold blue]Title[/bold blue]",
        border_style="blue"
    ))

    # Description
    console.print(Panel(
        result.description,
        title="[bold green]Description[/bold green]",
        border_style="green"
    ))

    # Caption (for TikTok)
    if result.platform == "tiktok":
        console.print(Panel(
            result.caption,
            title="[bold magenta]Caption[/bold magenta]",
            border_style="magenta"
        ))

    # Hashtags
    console.print(Panel(
        " ".join(result.hashtags),
        title="[bold cyan]Hashtags[/bold cyan]",
        border_style="cyan"
    ))

    # Tags (YouTube)
    if result.tags:
        console.print(Panel(
            ", ".join(result.tags),
            title="[bold yellow]Tags[/bold yellow]",
            border_style="yellow"
        ))

    # SEO Score (YouTube)
    if result.seo_score:
        _display_seo_analysis(result.seo_score)

    # Character counts
    table = Table(title="Character Counts")
    table.add_column("Element", style="cyan")
    table.add_column("Count", style="green")

    for key, value in result.character_counts.items():
        table.add_row(key.replace("_", " ").title(), str(value))

    console.print(table)

    # Warnings
    if result.warnings:
        console.print("\n[bold yellow]Warnings:[/bold yellow]")
        for warning in result.warnings:
            console.print(f"  • {warning}")

    console.print()


def _display_seo_analysis(result: dict):
    """Display SEO analysis results."""
    # Score panel
    score = result["score"]
    grade = result["grade"]

    if score >= 80:
        color = "green"
    elif score >= 60:
        color = "yellow"
    else:
        color = "red"

    console.print(Panel(
        f"[bold {color}]{score}/100 ({grade})[/bold {color}]",
        title="[bold]SEO Score[/bold]",
        border_style=color
    ))

    # Issues
    if result.get("issues"):
        console.print("\n[bold red]Issues:[/bold red]")
        for issue in result["issues"]:
            console.print(f"  • {issue}")

    # Recommendations
    if result.get("recommendations"):
        console.print("\n[bold yellow]Recommendations:[/bold yellow]")
        for rec in result["recommendations"]:
            console.print(f"  • {rec}")


if __name__ == "__main__":
    main()
