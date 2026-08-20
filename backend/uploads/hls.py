import os
import subprocess
import tempfile

from . import r2_client

# (nombre de la variante, altura objetivo, bitrate de video, bitrate de audio)
# — no se sube de escala: si el original mide menos que una variante, esa
# variante se omite (ver `_renditions_for`).
RENDITION_LADDER = [
    ('360p', 360, '800k', '96k'),
    ('480p', 480, '1400k', '128k'),
    ('720p', 720, '2800k', '128k'),
    ('1080p', 1080, '5000k', '192k'),
]


def _probe_height(source_url):
    result = subprocess.run(
        [
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=height', '-of', 'csv=p=0', source_url,
        ],
        capture_output=True, text=True, timeout=30, check=True,
    )
    return int(result.stdout.strip())


def _renditions_for(source_height):
    """Todas las variantes que no excedan la resolución original — si el
    original es más chico que la variante más baja (360p), se usa esa de
    todos modos (mejor un video de baja calidad que ninguno)."""
    fitting = [r for r in RENDITION_LADDER if r[1] <= source_height]
    return fitting or [RENDITION_LADDER[0]]


def _encode_rendition(source_url, name, height, video_bitrate, audio_bitrate, rendition_dir):
    playlist_path = os.path.join(rendition_dir, 'playlist.m3u8')
    subprocess.run(
        [
            'ffmpeg', '-y', '-i', source_url,
            '-vf', f'scale=-2:{height}',
            '-c:v', 'h264', '-b:v', video_bitrate,
            '-c:a', 'aac', '-b:a', audio_bitrate,
            '-hls_time', '6', '-hls_playlist_type', 'vod',
            '-hls_segment_filename', os.path.join(rendition_dir, 'segment_%03d.ts'),
            playlist_path,
        ],
        capture_output=True, timeout=1800, check=True,
    )


def _upload_rendition_files(bucket, upload_id, name, rendition_dir):
    for filename in os.listdir(rendition_dir):
        content_type = 'application/vnd.apple.mpegurl' if filename.endswith('.m3u8') else 'video/mp2t'
        with open(os.path.join(rendition_dir, filename), 'rb') as f:
            r2_client.put_object(bucket, f'hls/{upload_id}/{name}/{filename}', f.read(), content_type)


def _bandwidth_and_resolution(height, video_bitrate, audio_bitrate):
    bandwidth = (int(video_bitrate.rstrip('k')) + int(audio_bitrate.rstrip('k'))) * 1000
    width = (height * 16 // 9) // 2 * 2  # múltiplo de 2, requisito de h264
    return bandwidth, width


def transcode_to_hls(upload):
    """Genera un HLS adaptativo (360p/480p/720p según alcance el original)
    del video ya validado, y lo sube a `hls/<upload.id>/` en el mismo
    bucket privado que el original. Corre en Celery
    (`uploads.tasks.transcode_video_task`) — un video de varios minutos
    puede tardar bastante en procesarse. ffmpeg lee directo de una URL
    firmada temporal como input (mismo patrón que la validación de video
    en `uploads.validation`), sin necesidad de bajar el archivo a mano."""
    source_url = r2_client.generate_presigned_get(upload.bucket, upload.key, expires_in=3600)
    source_height = _probe_height(source_url)
    renditions = _renditions_for(source_height)

    variant_lines = []
    with tempfile.TemporaryDirectory() as workdir:
        for name, height, video_bitrate, audio_bitrate in renditions:
            rendition_dir = os.path.join(workdir, name)
            os.makedirs(rendition_dir, exist_ok=True)

            _encode_rendition(source_url, name, height, video_bitrate, audio_bitrate, rendition_dir)
            _upload_rendition_files(upload.bucket, upload.id, name, rendition_dir)

            bandwidth, width = _bandwidth_and_resolution(height, video_bitrate, audio_bitrate)
            variant_lines.append(
                f'#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},RESOLUTION={width}x{height}\n{name}/playlist.m3u8',
            )

    master_content = '#EXTM3U\n#EXT-X-VERSION:3\n' + '\n'.join(variant_lines) + '\n'
    r2_client.put_object(
        upload.bucket, f'hls/{upload.id}/master.m3u8', master_content.encode('utf-8'),
        'application/vnd.apple.mpegurl',
    )
