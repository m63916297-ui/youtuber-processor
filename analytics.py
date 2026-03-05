from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import Counter


class AnalyticsProcessor:
    def __init__(self, client, video_processor):
        self.client = client
        self.video_processor = video_processor

    def get_video_analytics(self, video_id: str) -> Optional[Dict[str, Any]]:
        video_data = self.client.get_video_details(video_id)
        if not video_data:
            return None

        video_info = self.video_processor.extract_basic_info(video_data)
        stats = video_info.get("statistics", {})

        return {
            "video_id": video_id,
            "views": video_info.get("view_count", 0),
            "likes": video_info.get("like_count", 0),
            "comments": video_info.get("comment_count", 0),
            "engagement_rate": self._calculate_engagement_rate(
                video_info.get("view_count", 0),
                video_info.get("like_count", 0),
                video_info.get("comment_count", 0),
            ),
            "duration_seconds": self.video_processor.parse_duration(
                video_info.get("duration", "PT0M0S")
            ),
            "likes_per_view": self._calculate_ratio(
                video_info.get("like_count", 0), video_info.get("view_count", 0)
            ),
            "comments_per_view": self._calculate_ratio(
                video_info.get("comment_count", 0), video_info.get("view_count", 0)
            ),
        }

    def _calculate_engagement_rate(
        self, views: int, likes: int, comments: int
    ) -> float:
        if views == 0:
            return 0.0
        return round(((likes + comments) / views) * 100, 2)

    def _calculate_ratio(self, numerator: int, denominator: int) -> float:
        if denominator == 0:
            return 0.0
        return round(numerator / denominator, 4)

    def compare_videos(self, video_ids: List[str]) -> List[Dict[str, Any]]:
        videos = self.video_processor.get_multiple_videos(video_ids)

        comparisons = []
        for video in videos:
            comparisons.append(
                {
                    "video_id": video.get("video_id"),
                    "title": video.get("title"),
                    "views": video.get("view_count", 0),
                    "likes": video.get("like_count", 0),
                    "comments": video.get("comment_count", 0),
                    "engagement_rate": self._calculate_engagement_rate(
                        video.get("view_count", 0),
                        video.get("like_count", 0),
                        video.get("comment_count", 0),
                    ),
                    "duration_seconds": self.video_processor.parse_duration(
                        video.get("duration", "PT0M0S")
                    ),
                }
            )

        return comparisons

    def get_top_performing_videos(
        self, channel_id: str, metric: str = "views", limit: int = 10
    ) -> List[Dict[str, Any]]:
        videos = self.video_processor.get_channel_videos(channel_id, max_results=50)

        if not videos:
            return []

        video_ids = [v["video_id"] for v in videos]
        videos_data = self.video_processor.get_multiple_videos(video_ids)

        sorted_videos = sorted(
            videos_data, key=lambda x: x.get(metric, 0), reverse=True
        )

        return sorted_videos[:limit]

    def get_engagement_summary(self, channel_id: str, days: int = 30) -> Dict[str, Any]:
        videos = self.video_processor.get_channel_videos(channel_id, max_results=100)

        if not videos:
            return {}

        video_ids = [v["video_id"] for v in videos]
        videos_data = self.video_processor.get_multiple_videos(video_ids)

        total_views = 0
        total_likes = 0
        total_comments = 0
        video_count = 0

        for video in videos_data:
            published = video.get("published_at", "")
            if published:
                try:
                    pub_date = datetime.fromisoformat(published.replace("Z", "+00:00"))
                    if (datetime.now(pub_date.tzinfo) - pub_date).days <= days:
                        total_views += video.get("view_count", 0)
                        total_likes += video.get("like_count", 0)
                        total_comments += video.get("comment_count", 0)
                        video_count += 1
                except Exception:
                    pass

        return {
            "total_videos": video_count,
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "avg_views_per_video": round(total_views / video_count, 2)
            if video_count > 0
            else 0,
            "avg_likes_per_video": round(total_likes / video_count, 2)
            if video_count > 0
            else 0,
            "avg_comments_per_video": round(total_comments / video_count, 2)
            if video_count > 0
            else 0,
            "overall_engagement_rate": self._calculate_engagement_rate(
                total_views, total_likes, total_comments
            ),
        }

    def analyze_comments(self, video_id: str) -> Dict[str, Any]:
        comments = self.client.get_comments(video_id, max_results=200)

        if not comments:
            return {}

        comment_texts = []
        total_likes = 0
        has_replies = 0

        for comment in comments:
            snippet = (
                comment.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
            )
            comment_texts.append(snippet.get("textDisplay", ""))
            total_likes += snippet.get("likeCount", 0)
            if comment.get("snippet", {}).get("totalReplyCount", 0) > 0:
                has_replies += 1

        return {
            "total_comments": len(comments),
            "total_likes": total_likes,
            "comments_with_replies": has_replies,
            "avg_likes_per_comment": round(total_likes / len(comments), 2),
            "sample_comments": comment_texts[:5],
        }

    def get_video_health_score(
        self, video_id: str, channel_avg_views: Optional[int] = None
    ) -> Dict[str, Any]:
        analytics = self.get_video_analytics(video_id)
        if not analytics:
            return {}

        score = 50
        factors = []

        if analytics["engagement_rate"] > 5:
            score += 20
            factors.append("excellent_engagement")
        elif analytics["engagement_rate"] > 2:
            score += 10
            factors.append("good_engagement")

        if analytics["likes_per_view"] > 0.05:
            score += 15
            factors.append("high_like_rate")

        if channel_avg_views:
            if analytics["views"] > channel_avg_views * 1.5:
                score += 15
                factors.append("above_average_views")
            elif analytics["views"] < channel_avg_views * 0.5:
                score -= 10
                factors.append("below_average_views")

        return {
            "video_id": video_id,
            "health_score": min(100, max(0, score)),
            "factors": factors,
            "metrics": analytics,
        }

    def get_content_performance_by_duration(
        self, channel_id: str
    ) -> Dict[str, List[Dict[str, Any]]]:
        videos = self.video_processor.get_channel_videos(channel_id, max_results=100)

        if not videos:
            return {}

        video_ids = [v["video_id"] for v in videos]
        videos_data = self.video_processor.get_multiple_videos(video_ids)

        buckets = {
            "short": [],  # < 5 min
            "medium": [],  # 5-15 min
            "long": [],  # 15-30 min
            "extended": [],  # > 30 min
        }

        for video in videos_data:
            duration = self.video_processor.parse_duration(
                video.get("duration", "PT0M0S")
            )
            minutes = duration / 60

            bucket = "short"
            if minutes >= 30:
                bucket = "extended"
            elif minutes >= 15:
                bucket = "long"
            elif minutes >= 5:
                bucket = "medium"

            buckets[bucket].append(
                {
                    "video_id": video.get("video_id"),
                    "title": video.get("title"),
                    "views": video.get("view_count", 0),
                    "duration_seconds": duration,
                }
            )

        return buckets

    def get_trending_topics(self, video_ids: List[str]) -> List[str]:
        all_keywords = []

        for video_id in video_ids:
            video_data = self.client.get_video_details(video_id)
            if video_data:
                tags = video_data.get("snippet", {}).get("tags", [])
                all_keywords.extend(tags)

        if not all_keywords:
            return []

        counter = Counter(all_keywords)
        return [word for word, _ in counter.most_common(20)]

    def generate_performance_report(
        self, channel_id: str, video_id: Optional[str] = None
    ) -> Dict[str, Any]:
        if video_id:
            analytics = self.get_video_analytics(video_id)
            health = self.get_video_health_score(video_id)
            comments = self.analyze_comments(video_id)

            return {
                "video_id": video_id,
                "analytics": analytics,
                "health": health,
                "comments": comments,
            }
        else:
            summary = self.get_engagement_summary(channel_id)
            top_videos = self.get_top_performing_videos(
                channel_id, metric="views", limit=5
            )
            duration_perf = self.get_content_performance_by_duration(channel_id)

            return {
                "channel_id": channel_id,
                "summary": summary,
                "top_videos": top_videos,
                "performance_by_duration": duration_perf,
            }
