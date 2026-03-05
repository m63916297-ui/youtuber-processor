from typing import Dict, Any, Optional, List
from datetime import datetime
import isodate


class VideoProcessor:
    def __init__(self, client):
        self.client = client

    def extract_basic_info(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        if not video_data:
            return {}

        snippet = video_data.get("snippet", {})
        statistics = video_data.get("statistics", {})
        content_details = video_data.get("contentDetails", {})

        return {
            "video_id": video_data.get("id"),
            "title": snippet.get("title"),
            "description": snippet.get("description"),
            "published_at": snippet.get("publishedAt"),
            "channel_id": snippet.get("channelId"),
            "channel_title": snippet.get("channelTitle"),
            "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url"),
            "tags": snippet.get("tags", []),
            "category_id": snippet.get("categoryId"),
            "duration": content_details.get("duration"),
            "dimension": content_details.get("dimension"),
            "definition": content_details.get("definition"),
            "caption": content_details.get("caption"),
            "view_count": int(statistics.get("viewCount", 0)),
            "like_count": int(statistics.get("likeCount", 0)),
            "comment_count": int(statistics.get("commentCount", 0)),
            "favorite_count": int(statistics.get("favoriteCount", 0)),
        }

    def parse_duration(self, iso_duration: str) -> int:
        try:
            duration = isodate.parse_duration(iso_duration)
            return int(duration.total_seconds())
        except Exception:
            return 0

    def format_duration(self, seconds: int) -> str:
        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m {seconds}s"

    def get_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        video_data = self.client.get_video_details(video_id)
        if not video_data:
            return None
        return self.extract_basic_info(video_data)

    def get_multiple_videos(self, video_ids: List[str]) -> List[Dict[str, Any]]:
        videos_data = self.client.get_videos_details(video_ids)
        return [self.extract_basic_info(v) for v in videos_data]

    def get_channel_videos(
        self, channel_id: str, max_results: int = 50
    ) -> List[Dict[str, Any]]:
        videos = self.client.get_channel_videos(channel_id, max_results)
        results = []
        for item in videos:
            video_id = item.get("id", {}).get("videoId")
            if video_id:
                results.append(
                    {
                        "video_id": video_id,
                        "title": item.get("snippet", {}).get("title"),
                        "description": item.get("snippet", {}).get("description"),
                        "published_at": item.get("snippet", {}).get("publishedAt"),
                        "thumbnail_url": item.get("snippet", {})
                        .get("thumbnails", {})
                        .get("high", {})
                        .get("url"),
                    }
                )
        return results

    def get_playlist_videos(
        self, playlist_id: str, max_results: int = 50
    ) -> List[Dict[str, Any]]:
        items = self.client.get_playlist_items(playlist_id, max_results)
        video_ids = [item.get("contentDetails", {}).get("videoId") for item in items]
        video_ids = [vid for vid in video_ids if vid]

        if not video_ids:
            return []

        return self.get_multiple_videos(video_ids)

    def search_videos(
        self, channel_id: str, query: str, max_results: int = 50
    ) -> List[Dict[str, Any]]:
        from googleapiclient.discovery import build

        youtube = build("youtube", "v3", developerKey=self.client.api_key)
        request = youtube.search().list(
            part="id,snippet",
            channelId=channel_id,
            q=query,
            maxResults=max_results,
            type="video",
        )
        response = request.execute()

        results = []
        for item in response.get("items", []):
            video_id = item.get("id", {}).get("videoId")
            if video_id:
                results.append(
                    {
                        "video_id": video_id,
                        "title": item.get("snippet", {}).get("title"),
                        "description": item.get("snippet", {}).get("description"),
                        "published_at": item.get("snippet", {}).get("publishedAt"),
                    }
                )
        return results
