"""YouTube Data API service for video metadata and trending data."""

from typing import Optional
from dataclasses import dataclass

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    YOUTUBE_API_AVAILABLE = True
except ImportError:
    YOUTUBE_API_AVAILABLE = False

from ..config import Config


@dataclass
class VideoMetadata:
    """YouTube video metadata."""

    video_id: str
    title: str
    description: str
    tags: list[str]
    category_id: str
    channel_title: str
    view_count: int
    like_count: int
    comment_count: int
    duration: str
    published_at: str


@dataclass
class TrendingVideo:
    """Trending video information."""

    video_id: str
    title: str
    channel_title: str
    tags: list[str]
    view_count: int
    category_id: str


class YouTubeAPIService:
    """Service for interacting with YouTube Data API."""

    def __init__(self, config: Optional[Config] = None):
        """Initialize the YouTube API service."""
        if not YOUTUBE_API_AVAILABLE:
            raise ImportError(
                "Google API client is not installed. Install with: "
                "pip install google-api-python-client"
            )

        self.config = config or Config.from_env()

        if not self.config.youtube_api_key:
            raise ValueError(
                "YouTube API key is required. "
                "Set YOUTUBE_API_KEY environment variable."
            )

        self.youtube = build(
            "youtube",
            "v3",
            developerKey=self.config.youtube_api_key,
        )

    def get_video_metadata(self, video_id: str) -> VideoMetadata:
        """
        Get metadata for a specific YouTube video.

        Args:
            video_id: YouTube video ID

        Returns:
            VideoMetadata with video information
        """
        try:
            response = self.youtube.videos().list(
                part="snippet,contentDetails,statistics",
                id=video_id,
            ).execute()

            if not response.get("items"):
                raise ValueError(f"Video not found: {video_id}")

            item = response["items"][0]
            snippet = item["snippet"]
            statistics = item.get("statistics", {})
            content_details = item.get("contentDetails", {})

            return VideoMetadata(
                video_id=video_id,
                title=snippet.get("title", ""),
                description=snippet.get("description", ""),
                tags=snippet.get("tags", []),
                category_id=snippet.get("categoryId", ""),
                channel_title=snippet.get("channelTitle", ""),
                view_count=int(statistics.get("viewCount", 0)),
                like_count=int(statistics.get("likeCount", 0)),
                comment_count=int(statistics.get("commentCount", 0)),
                duration=content_details.get("duration", ""),
                published_at=snippet.get("publishedAt", ""),
            )

        except HttpError as e:
            raise RuntimeError(f"YouTube API error: {e}")

    def get_trending_videos(
        self,
        region_code: str = "US",
        category_id: Optional[str] = None,
        max_results: int = 50,
    ) -> list[TrendingVideo]:
        """
        Get currently trending videos.

        Args:
            region_code: ISO 3166-1 alpha-2 country code
            category_id: YouTube category ID (optional)
            max_results: Maximum number of results

        Returns:
            List of TrendingVideo objects
        """
        try:
            params = {
                "part": "snippet,statistics",
                "chart": "mostPopular",
                "regionCode": region_code,
                "maxResults": min(max_results, 50),
            }
            if category_id:
                params["videoCategoryId"] = category_id

            response = self.youtube.videos().list(**params).execute()

            trending = []
            for item in response.get("items", []):
                snippet = item["snippet"]
                statistics = item.get("statistics", {})

                trending.append(TrendingVideo(
                    video_id=item["id"],
                    title=snippet.get("title", ""),
                    channel_title=snippet.get("channelTitle", ""),
                    tags=snippet.get("tags", []),
                    view_count=int(statistics.get("viewCount", 0)),
                    category_id=snippet.get("categoryId", ""),
                ))

            return trending

        except HttpError as e:
            raise RuntimeError(f"YouTube API error: {e}")

    def extract_trending_tags(
        self,
        region_code: str = "US",
        category_id: Optional[str] = None,
        max_videos: int = 50,
    ) -> dict[str, int]:
        """
        Extract popular tags from trending videos.

        Args:
            region_code: ISO 3166-1 alpha-2 country code
            category_id: YouTube category ID (optional)
            max_videos: Number of videos to analyze

        Returns:
            Dictionary of tag -> frequency
        """
        trending = self.get_trending_videos(
            region_code=region_code,
            category_id=category_id,
            max_results=max_videos,
        )

        tag_counts = {}
        for video in trending:
            for tag in video.tags:
                tag_lower = tag.lower()
                tag_counts[tag_lower] = tag_counts.get(tag_lower, 0) + 1

        # Sort by frequency
        return dict(
            sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        )

    def search_videos(
        self,
        query: str,
        max_results: int = 25,
        order: str = "relevance",
        region_code: str = "US",
    ) -> list[dict]:
        """
        Search for videos and extract their metadata.

        Args:
            query: Search query
            max_results: Maximum number of results
            order: Sort order (relevance, date, viewCount, rating)
            region_code: ISO 3166-1 alpha-2 country code

        Returns:
            List of video metadata dictionaries
        """
        try:
            response = self.youtube.search().list(
                part="snippet",
                q=query,
                type="video",
                maxResults=min(max_results, 50),
                order=order,
                regionCode=region_code,
            ).execute()

            results = []
            for item in response.get("items", []):
                snippet = item["snippet"]
                results.append({
                    "video_id": item["id"]["videoId"],
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", ""),
                    "channel_title": snippet.get("channelTitle", ""),
                    "published_at": snippet.get("publishedAt", ""),
                })

            return results

        except HttpError as e:
            raise RuntimeError(f"YouTube API error: {e}")

    def get_related_tags(
        self,
        query: str,
        max_results: int = 25,
    ) -> list[str]:
        """
        Get tags from videos related to a search query.

        Args:
            query: Search query
            max_results: Number of videos to analyze

        Returns:
            List of related tags sorted by frequency
        """
        # Search for videos
        search_results = self.search_videos(query, max_results)

        # Get full metadata for each video to access tags
        tag_counts = {}
        for result in search_results:
            try:
                metadata = self.get_video_metadata(result["video_id"])
                for tag in metadata.tags:
                    tag_lower = tag.lower()
                    tag_counts[tag_lower] = tag_counts.get(tag_lower, 0) + 1
            except Exception:
                continue  # Skip videos that fail

        # Sort by frequency and return
        sorted_tags = sorted(
            tag_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return [tag for tag, count in sorted_tags]

    def get_category_name(self, category_id: str, region_code: str = "US") -> str:
        """
        Get the name of a YouTube category by ID.

        Args:
            category_id: YouTube category ID
            region_code: Region code for localized names

        Returns:
            Category name
        """
        try:
            response = self.youtube.videoCategories().list(
                part="snippet",
                id=category_id,
                regionCode=region_code,
            ).execute()

            if response.get("items"):
                return response["items"][0]["snippet"]["title"]
            return "Unknown"

        except HttpError:
            return "Unknown"


# YouTube category IDs for reference
YOUTUBE_CATEGORIES = {
    "1": "Film & Animation",
    "2": "Autos & Vehicles",
    "10": "Music",
    "15": "Pets & Animals",
    "17": "Sports",
    "18": "Short Movies",
    "19": "Travel & Events",
    "20": "Gaming",
    "21": "Videoblogging",
    "22": "People & Blogs",
    "23": "Comedy",
    "24": "Entertainment",
    "25": "News & Politics",
    "26": "Howto & Style",
    "27": "Education",
    "28": "Science & Technology",
    "29": "Nonprofits & Activism",
    "30": "Movies",
    "31": "Anime/Animation",
    "32": "Action/Adventure",
    "33": "Classics",
    "34": "Comedy",
    "35": "Documentary",
    "36": "Drama",
    "37": "Family",
    "38": "Foreign",
    "39": "Horror",
    "40": "Sci-Fi/Fantasy",
    "41": "Thriller",
    "42": "Shorts",
    "43": "Shows",
    "44": "Trailers",
}
