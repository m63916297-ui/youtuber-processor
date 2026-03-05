"""
YouTube Data Processor Library
Example usage
"""

from youtube_processor import (
    YouTubeClient,
    VideoProcessor,
    TranscriptProcessor,
    AnalyticsProcessor,
)


API_KEY = "YOUR_YOUTUBE_API_KEY"


def main():
    client = YouTubeClient(API_KEY)
    video_proc = VideoProcessor(client)
    transcript_proc = TranscriptProcessor(client)
    analytics_proc = AnalyticsProcessor(client, video_proc)

    video_id = "dQw4w9WgXcQ"

    video_info = video_proc.get_video(video_id)
    print(f"Video: {video_info['title']}")
    print(f"Views: {video_info['view_count']:,}")

    transcript = transcript_proc.get_transcript_from_video(video_id)
    if transcript:
        print(f"Transcript length: {len(transcript)} chars")

    analytics = analytics_proc.get_video_analytics(video_id)
    print(f"Engagement rate: {analytics['engagement_rate']}%")

    report = analytics_proc.generate_performance_report(
        channel_id="UC_x5XG1OV2P6uZZ5FSM9Ttw"
    )
    print(f"Channel videos: {report['summary']['total_videos']}")


if __name__ == "__main__":
    main()
