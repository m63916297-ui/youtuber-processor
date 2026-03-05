# YouTube Data Processor

Biblioteca Python para procesar datos de la API de YouTube, incluyendo transcripciones y analítica de videos.

## Instalación

```bash
pip install google-api-python-client youtube-transcript-api isodate httpx pytest
```

O instala las dependencias del proyecto:

```bash
pip install -r requirements.txt
```

## Requisitos

- Python 3.8+
- YouTube Data API v3 key

## Arquitectura

```
youtube_processor/
├── __init__.py          # Punto de entrada del paquete
├── client.py            # Capa de acceso a YouTube Data API
├── video.py            # Procesamiento de metadatos de videos
├── transcript.py       # Manejo de transcripciones
├── analytics.py        # Análisis y métricas
├── requirements.txt    # Dependencias
├── example.py          # Ejemplo de uso
└── tests/              # Tests unitarios
```

## Uso Básico

```python
from youtube_processor import YouTubeClient, VideoProcessor, TranscriptProcessor, AnalyticsProcessor

# Inicializar cliente
client = YouTubeClient("TU_API_KEY")

# Instanciar procesadores
video_proc = VideoProcessor(client)
transcript_proc = TranscriptProcessor(client)
analytics_proc = AnalyticsProcessor(client, video_proc)

# Obtener datos de un video
video = video_proc.get_video("dQw4w9WgXcQ")
print(video["title"], video["view_count"])
```

---

## Componentes

### 1. YouTubeClient (`client.py`)

Capa de abstracción sobre la YouTube Data API v3. Maneja autenticación y paginación.

**Métodos:**

| Método | Descripción |
|--------|-------------|
| `get_video_details(video_id)` | Obtiene detalles de un video |
| `get_videos_details(video_ids)` | Obtiene detalles de múltiples videos |
| `get_channel_videos(channel_id, max_results, max_pages)` | Lista videos de un canal |
| `get_playlist_items(playlist_id, max_results)` | Lista items de una playlist |
| `get_comments(video_id, max_results, max_pages)` | Obtiene comentarios de un video |
| `get_caption_tracks(video_id)` | Lista tracks de subtítulos disponibles |

**Paginación:** Los métodos que retornan listas manejan paginación automáticamente.

---

### 2. VideoProcessor (`video.py`)

Procesa y transforma datos crudos de videos en estructuras utiles.

**Métodos:**

| Método | Descripción |
|--------|-------------|
| `get_video(video_id)` | Obtiene video procesado |
| `get_multiple_videos(video_ids)` | Obtiene múltiples videos |
| `get_channel_videos(channel_id, max_results)` | Lista videos de canal |
| `get_playlist_videos(playlist_id, max_results)` | Lista videos de playlist |
| `search_videos(channel_id, query, max_results)` | Busca videos en canal |
| `parse_duration(iso_duration)` | Convierte ISO 8601 a segundos |
| `format_duration(seconds)` | Formatea segundos a string legible |

**Datos extraídos:**

```python
{
    "video_id": str,
    "title": str,
    "description": str,
    "published_at": str,
    "channel_id": str,
    "channel_title": str,
    "thumbnail_url": str,
    "tags": List[str],
    "category_id": str,
    "duration": str,        # ISO 8601
    "view_count": int,
    "like_count": int,
    "comment_count": int,
}
```

---

### 3. TranscriptProcessor (`transcript.py`)

Maneja transcripciones de videos usando `youtube-transcript-api`.

**Métodos:**

| Método | Descripción |
|--------|-------------|
| `get_transcript_from_video(video_id)` | Obtiene transcripción completa |
| `get_transcript_segments(video_id, max_duration)` | Obtiene segmentos agrupados |
| `search_in_transcript(video_id, query)` | Busca texto en transcripción |
| `extract_keywords(video_id, top_n)` | Extrae palabras clave |
| `get_transcript_summary(video_id, max_sentences)` | Resume transcripción |
| `export_transcript(video_id, output_path, format)` | Exporta a TXT/SRT/VTT |
| `format_transcript(transcript, include_timestamps)` | Formatea transcripción |

**Formatos de exportación:** `txt`, `srt`, `vtt`

---

### 4. AnalyticsProcessor (`analytics.py`)

Calcula métricas y genera reportes de rendimiento.

**Métodos:**

| Método | Descripción |
|--------|-------------|
| `get_video_analytics(video_id)` | Obtiene métricas de un video |
| `compare_videos(video_ids)` | Compara múltiples videos |
| `get_top_performing_videos(channel_id, metric, limit)` | Videos mejor rankeados |
| `get_engagement_summary(channel_id, days)` | Resumen de engagement |
| `analyze_comments(video_id)` | Analiza comentarios |
| `get_video_health_score(video_id, channel_avg_views)` | Score de salud del video |
| `get_content_performance_by_duration(channel_id)` | Rendimiento por duración |
| `generate_performance_report(channel_id, video_id)` | Reporte completo |

**Métricas calculadas:**

- **Engagement Rate:** `((likes + comments) / views) * 100`
- **Likes per View:** `likes / views`
- **Comments per View:** `comments / views`
- **Health Score:** Score 0-100 basado en engagement y vistas

---

## Ejemplos

### Obtener información de video

```python
from youtube_processor import YouTubeClient, VideoProcessor

client = YouTubeClient("API_KEY")
processor = VideoProcessor(client)

video = processor.get_video("dQw4w9WgXcQ")
print(f"Título: {video['title']}")
print(f"Vistas: {video['view_count']:,}")
print(f"Duración: {processor.format_duration(processor.parse_duration(video['duration']))}")
```

### Obtener transcripción

```python
from youtube_processor import YouTubeClient, TranscriptProcessor

client = YouTubeClient("API_KEY")
transcript_proc = TranscriptProcessor(client)

transcript = transcript_proc.get_transcript_from_video("VIDEO_ID")
keywords = transcript_proc.extract_keywords("VIDEO_ID", top_n=10)

transcript_proc.export_transcript("VIDEO_ID", "transcript.txt", format="txt")
transcript_proc.export_transcript("VIDEO_ID", "subtitles.srt", format="srt")
```

### Analítica de canal

```python
from youtube_processor import YouTubeClient, VideoProcessor, AnalyticsProcessor

client = YouTubeClient("API_KEY")
video_proc = VideoProcessor(client)
analytics_proc = AnalyticsProcessor(client, video_proc)

# Resumen de engagement
summary = analytics_proc.get_engagement_summary("CHANNEL_ID", days=30)
print(f"Videos: {summary['total_videos']}")
print(f"Vistas totales: {summary['total_views']:,}")
print(f"Engagement: {summary['overall_engagement_rate']}%")

# Top videos por vistas
top = analytics_proc.get_top_performing_videos("CHANNEL_ID", metric="views", limit=5)

# Reporte completo
report = analytics_proc.generate_performance_report(channel_id="CHANNEL_ID")
```

### Análisis de comentarios

```python
from youtube_processor import YouTubeClient, VideoProcessor, AnalyticsProcessor

client = YouTubeClient("API_KEY")
video_proc = VideoProcessor(client)
analytics_proc = AnalyticsProcessor(client, video_proc)

comments_analysis = analytics_proc.analyze_comments("VIDEO_ID")
print(f"Total comentarios: {comments_analysis['total_comments']}")
print(f"Comentarios con respuestas: {comments_analysis['comments_with_replies']}")
```

### Comparar videos

```python
from youtube_processor import YouTubeClient, VideoProcessor, AnalyticsProcessor

client = YouTubeClient("API_KEY")
video_proc = VideoProcessor(client)
analytics_proc = AnalyticsProcessor(client, video_proc)

comparison = analytics_proc.compare_videos(["video1", "video2", "video3"])
for video in comparison:
    print(f"{video['title']}: {video['views']} vistas, {video['engagement_rate']}% engagement")
```

---

## Tests

```bash
pytest youtube_processor/tests/ -v
```

**Coverage:**

- VideoProcessor: Extracción de datos, parsing de duración
- TranscriptProcessor: Formateo, búsqueda, keywords
- AnalyticsProcessor: Métricas, engagement, health score
- YouTubeClient: Inicialización, respuestas de API

---

## Errores Comunes

| Error | Causa | Solución |
|-------|-------|----------|
| `HttpError 403` | API key inválida o quota excedida | Verificar API key en Google Cloud Console |
| `HttpError 404` | Video no existe | Verificar ID del video |
| `YouTubeTranscriptApiError` | Sin transcripción | Video no tiene subtítulos disponibles |
| `isodate.ParseError` | Formato de duración inválido | El video tiene duración unknown |

---

## Licencia

MIT
