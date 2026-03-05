from typing import Dict, Any, Optional, List
from datetime import datetime
import re


class TranscriptProcessor:
    def __init__(self, client):
        self.client = client

    def get_transcript_from_video(self, video_id: str) -> Optional[str]:
        import httpx

        url = f"https://www.youtube.com/watch?v={video_id}"

        try:
            from youtube_transcript_api import YouTubeTranscriptApi

            transcript = YouTubeTranscriptApi.get_transcript(
                video_id, languages=["es", "en"]
            )
            return self.format_transcript(transcript)
        except Exception as e:
            return None

    def format_transcript(
        self, transcript: List[Dict[str, Any]], include_timestamps: bool = False
    ) -> str:
        if include_timestamps:
            lines = []
            for segment in transcript:
                start = self.format_timestamp(segment["start"])
                lines.append(f"[{start}] {segment['text']}")
            return "\n".join(lines)

        return " ".join([segment["text"] for segment in transcript])

    def format_timestamp(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
        return f"{minutes:02d}:{secs:02d}.{millis:03d}"

    def get_transcript_segments(
        self, video_id: str, max_duration: int = 30
    ) -> Optional[List[Dict[str, Any]]]:
        try:
            from youtube_transcript_api import YouTubeTranscriptApi

            transcript = YouTubeTranscriptApi.get_transcript(video_id)

            segments = []
            current_segment = {"text": "", "start": 0, "end": 0}

            for segment in transcript:
                if current_segment["text"]:
                    if segment["start"] - current_segment["start"] > max_duration:
                        segments.append(current_segment)
                        current_segment = {
                            "text": segment["text"],
                            "start": segment["start"],
                            "end": segment["start"] + segment["duration"],
                        }
                    else:
                        current_segment["text"] += " " + segment["text"]
                        current_segment["end"] = segment["start"] + segment["duration"]
                else:
                    current_segment = {
                        "text": segment["text"],
                        "start": segment["start"],
                        "end": segment["start"] + segment["duration"],
                    }

            if current_segment["text"]:
                segments.append(current_segment)

            return segments
        except Exception:
            return None

    def search_in_transcript(
        self, video_id: str, query: str, case_sensitive: bool = False
    ) -> List[Dict[str, Any]]:
        transcript = self.get_transcript_from_video(video_id)
        if not transcript:
            return []

        if not case_sensitive:
            query = query.lower()
            transcript_lower = transcript.lower()
        else:
            transcript_lower = transcript

        matches = []
        start = 0
        while True:
            pos = transcript_lower.find(query, start)
            if pos == -1:
                break

            start_context = max(0, pos - 100)
            end_context = min(len(transcript), pos + len(query) + 100)

            matches.append(
                {
                    "position": pos,
                    "context": transcript[start_context:end_context],
                }
            )
            start = pos + 1

        return matches

    def get_transcript_summary(
        self, video_id: str, max_sentences: int = 5
    ) -> Optional[str]:
        transcript = self.get_transcript_from_video(video_id)
        if not transcript:
            return None

        sentences = re.split(r"[.!?]+", transcript)
        sentences = [s.strip() for s in sentences if s.strip()]

        if len(sentences) <= max_sentences:
            return transcript

        return ". ".join(sentences[:max_sentences]) + "."

    def extract_keywords(self, video_id: str, top_n: int = 10) -> Optional[List[str]]:
        transcript = self.get_transcript_from_video(video_id)
        if not transcript:
            return None

        words = re.findall(r"\b[a-zA-Záéíóúñ]{4,}\b", transcript.lower())

        stopwords = {
            "that",
            "this",
            "with",
            "from",
            "have",
            "been",
            "will",
            "their",
            "what",
            "about",
            "would",
            "could",
            "there",
            "were",
            "when",
            "where",
            "which",
            "while",
            "than",
            "some",
            "them",
            "these",
            "those",
            "such",
            "into",
            "only",
            "also",
            "back",
            "even",
            "just",
            "more",
            "para",
            "como",
            "pero",
            "este",
            "esta",
            "son",
            "está",
            "para",
            "por",
            "con",
            "una",
            "las",
        }

        words = [w for w in words if w not in stopwords]

        from collections import Counter

        word_freq = Counter(words)

        return [word for word, _ in word_freq.most_common(top_n)]

    def export_transcript(
        self, video_id: str, output_path: str, format: str = "txt"
    ) -> bool:
        transcript = self.get_transcript_from_video(video_id)
        if not transcript:
            return False

        if format == "txt":
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(transcript)
        elif format == "srt":
            from youtube_transcript_api import YouTubeTranscriptApi

            transcript_data = YouTubeTranscriptApi.get_transcript(video_id)
            srt = self._create_srt(transcript_data)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(srt)
        elif format == "vtt":
            from youtube_transcript_api import YouTubeTranscriptApi

            transcript_data = YouTubeTranscriptApi.get_transcript(video_id)
            vtt = self._create_vtt(transcript_data)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(vtt)
        else:
            return False

        return True

    def _create_srt(self, transcript: List[Dict[str, Any]]) -> str:
        srt_lines = []
        for i, segment in enumerate(transcript, 1):
            start = self._format_srt_time(segment["start"])
            end = self._format_srt_time(segment["start"] + segment["duration"])
            srt_lines.append(f"{i}\n{start} --> {end}\n{segment['text']}\n")
        return "\n".join(srt_lines)

    def _create_vtt(self, transcript: List[Dict[str, Any]]) -> str:
        vtt_lines = ["WEBVTT", ""]
        for segment in transcript:
            start = self._format_vtt_time(segment["start"])
            end = self._format_vtt_time(segment["start"] + segment["duration"])
            vtt_lines.append(f"{start} --> {end}\n{segment['text']}\n")
        return "\n".join(vtt_lines)

    def _format_srt_time(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def _format_vtt_time(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
