import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from youtube_processor.client import YouTubeClient
from youtube_processor.video import VideoProcessor
from youtube_processor.transcript import TranscriptProcessor
from youtube_processor.analytics import AnalyticsProcessor


@pytest.fixture
def mock_youtube_client():
    client = Mock(spec=YouTubeClient)
    client.api_key = "test_api_key"
    return client


@pytest.fixture
def sample_video_response():
    return {
        "id": "test_video_id",
        "snippet": {
            "title": "Test Video Title",
            "description": "Test video description",
            "publishedAt": "2024-01-15T10:00:00Z",
            "channelId": "UC_test_channel",
            "channelTitle": "Test Channel",
            "thumbnails": {"high": {"url": "https://example.com/thumb.jpg"}},
            "tags": ["python", "tutorial", "testing"],
            "categoryId": "22",
        },
        "statistics": {
            "viewCount": "10000",
            "likeCount": "500",
            "commentCount": "100",
            "favoriteCount": "50",
        },
        "contentDetails": {
            "duration": "PT10M30S",
            "dimension": "2d",
            "definition": "hd",
            "caption": "true",
        },
    }


@pytest.fixture
def sample_video_data():
    return {
        "video_id": "test_video_id",
        "title": "Test Video Title",
        "description": "Test video description",
        "published_at": "2024-01-15T10:00:00Z",
        "channel_id": "UC_test_channel",
        "channel_title": "Test Channel",
        "thumbnail_url": "https://example.com/thumb.jpg",
        "tags": ["python", "tutorial", "testing"],
        "category_id": "22",
        "duration": "PT10M30S",
        "dimension": "2d",
        "definition": "hd",
        "caption": "true",
        "view_count": 10000,
        "like_count": 500,
        "comment_count": 100,
        "favorite_count": 50,
    }


class TestVideoProcessor:
    def test_extract_basic_info_valid_data(
        self, mock_youtube_client, sample_video_response
    ):
        processor = VideoProcessor(mock_youtube_client)

        result = processor.extract_basic_info(sample_video_response)

        assert result["video_id"] == "test_video_id"
        assert result["title"] == "Test Video Title"
        assert result["view_count"] == 10000
        assert result["like_count"] == 500
        assert result["comment_count"] == 100
        assert result["tags"] == ["python", "tutorial", "testing"]

    def test_extract_basic_info_empty_data(self, mock_youtube_client):
        processor = VideoProcessor(mock_youtube_client)

        result = processor.extract_basic_info({})

        assert result == {}

    def test_extract_basic_info_none(self, mock_youtube_client):
        processor = VideoProcessor(mock_youtube_client)

        result = processor.extract_basic_info(None)

        assert result == {}

    def test_parse_duration_valid_iso(self, mock_youtube_client):
        processor = VideoProcessor(mock_youtube_client)

        assert processor.parse_duration("PT10M30S") == 630
        assert processor.parse_duration("PT1H30M") == 5400
        assert processor.parse_duration("PT30S") == 30
        assert processor.parse_duration("PT0M0S") == 0

    def test_parse_duration_invalid_iso(self, mock_youtube_client):
        processor = VideoProcessor(mock_youtube_client)

        assert processor.parse_duration("invalid") == 0

    def test_format_duration(self, mock_youtube_client):
        processor = VideoProcessor(mock_youtube_client)

        assert processor.format_duration(630) == "10m 30s"
        assert processor.format_duration(5400) == "1h 30m"
        assert processor.format_duration(90) == "1m 30s"

    def test_get_video_success(self, mock_youtube_client, sample_video_response):
        mock_youtube_client.get_video_details.return_value = sample_video_response
        processor = VideoProcessor(mock_youtube_client)

        result = processor.get_video("test_video_id")

        assert result["title"] == "Test Video Title"
        assert result["view_count"] == 10000
        mock_youtube_client.get_video_details.assert_called_once_with("test_video_id")

    def test_get_video_not_found(self, mock_youtube_client):
        mock_youtube_client.get_video_details.return_value = None
        processor = VideoProcessor(mock_youtube_client)

        result = processor.get_video("nonexistent")

        assert result is None

    def test_get_multiple_videos(self, mock_youtube_client):
        mock_youtube_client.get_videos_details.return_value = [
            {
                "id": "video1",
                "snippet": {"title": "Video 1"},
                "statistics": {"viewCount": "100"},
                "contentDetails": {},
            },
            {
                "id": "video2",
                "snippet": {"title": "Video 2"},
                "statistics": {"viewCount": "200"},
                "contentDetails": {},
            },
        ]
        processor = VideoProcessor(mock_youtube_client)

        result = processor.get_multiple_videos(["video1", "video2"])

        assert len(result) == 2


class TestTranscriptProcessor:
    def test_format_transcript_without_timestamps(self, mock_youtube_client):
        processor = TranscriptProcessor(mock_youtube_client)
        transcript = [
            {"text": "Hello", "start": 0.0, "duration": 5.0},
            {"text": "World", "start": 5.0, "duration": 5.0},
        ]

        result = processor.format_transcript(transcript, include_timestamps=False)

        assert result == "Hello World"

    def test_format_transcript_with_timestamps(self, mock_youtube_client):
        processor = TranscriptProcessor(mock_youtube_client)
        transcript = [
            {"text": "Hello", "start": 0.0, "duration": 5.0},
            {"text": "World", "start": 5.0, "duration": 5.0},
        ]

        result = processor.format_transcript(transcript, include_timestamps=True)

        assert "[00:00.000] Hello" in result
        assert "[00:05.000] World" in result

    def test_format_timestamp(self, mock_youtube_client):
        processor = TranscriptProcessor(mock_youtube_client)

        assert processor.format_timestamp(0.0) == "00:00.000"
        assert processor.format_timestamp(65.5) == "01:05.500"
        assert processor.format_timestamp(3661.123) == "01:01:01.123"

    @patch("youtube_processor.transcript.YouTubeTranscriptApi")
    def test_get_transcript_success(self, mock_transcript_api, mock_youtube_client):
        mock_transcript_api.get_transcript.return_value = [
            {"text": "Test transcript", "start": 0.0, "duration": 10.0}
        ]
        processor = TranscriptProcessor(mock_youtube_client)

        result = processor.get_transcript_from_video("test_video_id")

        assert result == "Test transcript"
        mock_transcript_api.get_transcript.assert_called_once()

    @patch("youtube_processor.transcript.YouTubeTranscriptApi")
    def test_get_transcript_failure(self, mock_transcript_api, mock_youtube_client):
        mock_transcript_api.get_transcript.side_effect = Exception(
            "No transcript available"
        )
        processor = TranscriptProcessor(mock_youtube_client)

        result = processor.get_transcript_from_video("test_video_id")

        assert result is None

    def test_search_in_transcript_found(self, mock_youtube_client):
        with patch.object(
            TranscriptProcessor, "get_transcript_from_video"
        ) as mock_transcript:
            mock_transcript.return_value = "This is a test transcript with test keyword"
            processor = TranscriptProcessor(mock_youtube_client)

            result = processor.search_in_transcript("test_video_id", "test")

            assert len(result) == 2

    def test_search_in_transcript_not_found(self, mock_youtube_client):
        with patch.object(
            TranscriptProcessor, "get_transcript_from_video"
        ) as mock_transcript:
            mock_transcript.return_value = "This is a test transcript"
            processor = TranscriptProcessor(mock_youtube_client)

            result = processor.search_in_transcript("test_video_id", "nonexistent")

            assert result == []

    def test_extract_keywords(self, mock_youtube_client):
        with patch.object(
            TranscriptProcessor, "get_transcript_from_video"
        ) as mock_transcript:
            mock_transcript.return_value = (
                "python programming tutorial learning testing code"
            )
            processor = TranscriptProcessor(mock_youtube_client)

            result = processor.extract_keywords("test_video_id", top_n=3)

            assert len(result) == 3


class TestAnalyticsProcessor:
    def test_calculate_engagement_rate(self, mock_youtube_client, sample_video_data):
        processor = AnalyticsProcessor(mock_youtube_client, Mock())

        rate = processor._calculate_engagement_rate(1000, 50, 10)

        assert rate == 6.0

    def test_calculate_engagement_rate_zero_views(self, mock_youtube_client):
        processor = AnalyticsProcessor(mock_youtube_client, Mock())

        rate = processor._calculate_engagement_rate(0, 50, 10)

        assert rate == 0.0

    def test_calculate_ratio(self, mock_youtube_client):
        processor = AnalyticsProcessor(mock_youtube_client, Mock())

        assert processor._calculate_ratio(50, 100) == 0.5
        assert processor._calculate_ratio(0, 100) == 0.0
        assert processor._calculate_ratio(50, 0) == 0.0

    @patch.object(VideoProcessor, "extract_basic_info")
    def test_get_video_analytics(
        self, mock_extract, mock_youtube_client, sample_video_response
    ):
        mock_youtube_client.get_video_details.return_value = sample_video_response
        mock_extract.return_value = sample_video_data
        video_proc = VideoProcessor(mock_youtube_client)
        processor = AnalyticsProcessor(mock_youtube_client, video_proc)

        result = processor.get_video_analytics("test_video_id")

        assert result["views"] == 10000
        assert result["likes"] == 500
        assert result["comments"] == 100
        assert "engagement_rate" in result

    def test_get_video_analytics_not_found(self, mock_youtube_client):
        mock_youtube_client.get_video_details.return_value = None
        video_proc = VideoProcessor(mock_youtube_client)
        processor = AnalyticsProcessor(mock_youtube_client, video_proc)

        result = processor.get_video_analytics("nonexistent")

        assert result is None

    def test_compare_videos(self, mock_youtube_client):
        mock_youtube_client.get_videos_details.return_value = [
            {
                "id": "v1",
                "snippet": {"title": "Video 1"},
                "statistics": {"viewCount": "1000"},
                "contentDetails": {"duration": "PT5M"},
            },
            {
                "id": "v2",
                "snippet": {"title": "Video 2"},
                "statistics": {"viewCount": "2000"},
                "contentDetails": {"duration": "PT10M"},
            },
        ]
        video_proc = VideoProcessor(mock_youtube_client)
        processor = AnalyticsProcessor(mock_youtube_client, video_proc)

        result = processor.compare_videos(["v1", "v2"])

        assert len(result) == 2

    def test_get_video_health_score_excellent(
        self, mock_youtube_client, sample_video_data
    ):
        mock_youtube_client.get_video_details.return_value = {
            "id": "test",
            "snippet": {},
            "statistics": {
                "viewCount": "100000",
                "likeCount": "10000",
                "commentCount": "1000",
            },
            "contentDetails": {"duration": "PT5M"},
        }
        video_proc = VideoProcessor(mock_youtube_client)
        processor = AnalyticsProcessor(mock_youtube_client, video_proc)

        result = processor.get_video_health_score(
            "test_video_id", channel_avg_views=10000
        )

        assert result["health_score"] > 50
        assert (
            "excellent_engagement" in result["factors"]
            or "high_like_rate" in result["factors"]
        )

    def test_analyze_comments(self, mock_youtube_client):
        mock_youtube_client.get_comments.return_value = [
            {
                "snippet": {
                    "topLevelComment": {
                        "snippet": {"textDisplay": "Comment 1", "likeCount": 10}
                    }
                }
            },
            {
                "snippet": {
                    "topLevelComment": {
                        "snippet": {"textDisplay": "Comment 2", "likeCount": 5}
                    }
                }
            },
        ]
        video_proc = VideoProcessor(mock_youtube_client)
        processor = AnalyticsProcessor(mock_youtube_client, video_proc)

        result = processor.analyze_comments("test_video_id")

        assert result["total_comments"] == 2
        assert result["total_likes"] == 15

    def test_get_content_performance_by_duration(self, mock_youtube_client):
        mock_youtube_client.get_channel_videos.return_value = [
            {"id": {"videoId": "v1"}},
            {"id": {"videoId": "v2"}},
        ]
        mock_youtube_client.get_videos_details.return_value = [
            {
                "id": "v1",
                "snippet": {},
                "statistics": {},
                "contentDetails": {"duration": "PT3M"},
            },
            {
                "id": "v2",
                "snippet": {},
                "statistics": {},
                "contentDetails": {"duration": "PT20M"},
            },
        ]
        video_proc = VideoProcessor(mock_youtube_client)
        processor = AnalyticsProcessor(mock_youtube_client, video_proc)

        result = processor.get_content_performance_by_duration("UC_test")

        assert "short" in result
        assert "medium" in result


class TestYouTubeClient:
    def test_client_initialization(self):
        client = YouTubeClient("test_api_key")

        assert client.api_key == "test_api_key"
        assert client.youtube is not None

    @patch("youtube_processor.client.build")
    def test_get_video_details(self, mock_build):
        mock_youtube = MagicMock()
        mock_youtube.videos.return_value.list.return_value.execute.return_value = {
            "items": [{"id": "test", "snippet": {"title": "Test"}}]
        }
        mock_build.return_value = mock_youtube

        client = YouTubeClient("test_key")
        result = client.get_video_details("test_id")

        assert result["id"] == "test"

    @patch("youtube_processor.client.build")
    def test_get_video_details_not_found(self, mock_build):
        mock_youtube = MagicMock()
        mock_youtube.videos.return_value.list.return_value.execute.return_value = {
            "items": []
        }
        mock_build.return_value = mock_youtube

        client = YouTubeClient("test_key")
        result = client.get_video_details("nonexistent")

        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
