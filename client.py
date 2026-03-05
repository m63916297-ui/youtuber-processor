from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from typing import Optional, Dict, List, Any


class YouTubeClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.youtube = build("youtube", "v3", developerKey=api_key)

    def get_video_details(self, video_id: str) -> Optional[Dict[str, Any]]:
        request = self.youtube.videos().list(
            part="snippet,statistics,contentDetails,status", id=video_id
        )
        response = request.execute()
        return response.get("items", [None])[0]

    def get_videos_details(self, video_ids: List[str]) -> List[Dict[str, Any]]:
        video_ids_str = ",".join(video_ids)
        request = self.youtube.videos().list(
            part="snippet,statistics,contentDetails,status", id=video_ids_str
        )
        response = request.execute()
        return response.get("items", [])

    def get_channel_videos(
        self, channel_id: str, max_results: int = 50, max_pages: int = 5
    ) -> List[Dict[str, Any]]:
        videos = []
        next_page_token = None

        for _ in range(max_pages):
            request = self.youtube.search().list(
                part="id,snippet",
                channelId=channel_id,
                maxResults=min(max_results, 50),
                pageToken=next_page_token,
                type="video",
                order="date",
            )
            response = request.execute()
            videos.extend(response.get("items", []))
            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

        return videos

    def get_playlist_items(
        self, playlist_id: str, max_results: int = 50
    ) -> List[Dict[str, Any]]:
        items = []
        next_page_token = None

        while len(items) < max_results:
            request = self.youtube.playlistItems().list(
                part="snippet,contentDetails,status",
                playlistId=playlist_id,
                maxResults=min(max_results - len(items), 50),
                pageToken=next_page_token,
            )
            response = request.execute()
            items.extend(response.get("items", []))
            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

        return items

    def get_comments(
        self, video_id: str, max_results: int = 100, max_pages: int = 10
    ) -> List[Dict[str, Any]]:
        comments = []
        next_page_token = None

        for _ in range(max_pages):
            request = self.youtube.commentThreads().list(
                part="snippet,replies",
                videoId=video_id,
                maxResults=min(max_results, 100),
                pageToken=next_page_token,
                order="time",
            )
            response = request.execute()
            comments.extend(response.get("items", []))
            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break

        return comments

    def get_caption_tracks(self, video_id: str) -> List[Dict[str, Any]]:
        request = self.youtube.captions().list(part="snippet", videoId=video_id)
        try:
            response = request.execute()
            return response.get("items", [])
        except HttpError:
            return []
