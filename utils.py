import yt_dlp
import os
import uuid
import subprocess
import time
import hashlib
import json
from static_ffmpeg import add_paths
from config import DOWNLOAD_PATH, MAX_FILE_SIZE_MB, CACHE_TTL_SECONDS, MAX_CACHE_ITEMS

class Downloader:
    def __init__(self):
        self.download_path = DOWNLOAD_PATH
        self.info_cache = {}  # url -> (ts, info)
        self.file_cache = {}  # url -> { 'audio': (path, title, ts), 'video': (...), 'muted': (...) }
        self.cache_index_path = os.path.join(self.download_path, "cache_index.json")
        self.cache_index = self._load_index()
        try:
            add_paths()
        except Exception:
            pass

    def _hash_url(self, url: str) -> str:
        return hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]

    def _load_index(self):
        if os.path.exists(self.cache_index_path):
            try:
                with open(self.cache_index_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_index(self):
        try:
            with open(self.cache_index_path, "w", encoding="utf-8") as f:
                json.dump(self.cache_index, f)
        except Exception:
            pass

    def get_info(self, url):
        # Cache hit
        cached = self.info_cache.get(url)
        now = time.time()
        if cached and (now - cached[0] < CACHE_TTL_SECONDS):
            return cached[1]
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(url, download=False)
                # Cache store with eviction
                if len(self.info_cache) >= MAX_CACHE_ITEMS:
                    # Evict oldest
                    oldest_url = min(self.info_cache.items(), key=lambda kv: kv[1][0])[0]
                    self.info_cache.pop(oldest_url, None)
                self.info_cache[url] = (now, info)
                return info
            except Exception:
                return None

    def download_audio(self, url, progress_callback=None):
        # Check file cache
        cached_audio = self.file_cache.get(url, {}).get('audio')
        if cached_audio:
            path, title, ts = cached_audio
            if os.path.exists(path) and (time.time() - ts < CACHE_TTL_SECONDS):
                return path, title, True
            else:
                # stale
                self.file_cache.get(url, {}).pop('audio', None)
        # Persistent index check
        idx = self.cache_index.get(url, {})
        if idx.get("audio_path") and os.path.exists(idx["audio_path"]):
            if time.time() - idx.get("ts", 0) < CACHE_TTL_SECONDS:
                return idx["audio_path"], idx.get("title", "audio"), True
        unique_id = str(uuid.uuid4())
        output_template = os.path.join(self.download_path, f"{unique_id}.%(ext)s")
        
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': output_template,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'quiet': True,
            'no_warnings': True,
            'nocheckcertificate': True, # Useful for some platforms
            'noplaylist': True,
            'max_filesize': MAX_FILE_SIZE_MB * 1024 * 1024,
            'concurrent_fragment_downloads': 4,
            'retries': 3,
            'fragment_retries': 3,
            'socket_timeout': 15,
        }

        # Check file size before downloading if possible
        try:
            info = self.get_info(url)
            if not info:
                return None, "invalid_url"
                
            filesize = info.get('filesize') or info.get('filesize_approx')
            if filesize and filesize > MAX_FILE_SIZE_MB * 1024 * 1024:
                return None, "size_limit"
        except Exception as e:
            print(f"Info extraction error: {e}")
            return None, "invalid_url"

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                ydl.download([url])
                file_path = os.path.join(self.download_path, f"{unique_id}.mp3")
                
                if os.path.exists(file_path):
                    title = info.get('title', 'audio')
                    # Persist with deterministic name
                    key = self._hash_url(url)
                    final_path = os.path.join(self.download_path, f"{key}.mp3")
                    try:
                        if os.path.exists(final_path):
                            os.remove(final_path)
                        os.replace(file_path, final_path)
                        file_path = final_path
                    except Exception:
                        pass
                    # Cache store
                    entry = self.file_cache.get(url) or {}
                    entry['audio'] = (file_path, title, time.time())
                    self.file_cache[url] = entry
                    # Index persist
                    self.cache_index[url] = {"audio_path": file_path, "title": title, "ts": time.time()}
                    self._save_index()
                    return file_path, title, False
                else:
                    return None, "error"
            except Exception as e:
                print(f"Download Error: {e}")
                return None, "error"

    def is_instagram_url(self, url: str) -> bool:
        return "instagram.com" in url

    def download_instagram_video(self, url: str):
        # Cache check
        cached_vid = self.file_cache.get(url, {}).get('video')
        if cached_vid:
            path, title, ts = cached_vid
            if os.path.exists(path) and (time.time() - ts < CACHE_TTL_SECONDS):
                return path, title, True
            else:
                self.file_cache.get(url, {}).pop('video', None)
        # Persistent index check
        idx = self.cache_index.get(url, {})
        if idx.get("video_path") and os.path.exists(idx["video_path"]):
            if time.time() - idx.get("ts", 0) < CACHE_TTL_SECONDS:
                return idx["video_path"], idx.get("title", "video"), True
        unique_id = str(uuid.uuid4())
        base_output = os.path.join(self.download_path, f"{unique_id}.%(ext)s")
        final_mp4_tmp = os.path.join(self.download_path, f"{unique_id}.mp4")

        # Try to fetch info first
        info = self.get_info(url)
        if not info:
            return None, "insta_invalid_url"

        # File size check
        filesize = info.get('filesize') or info.get('filesize_approx')
        if filesize and filesize > MAX_FILE_SIZE_MB * 1024 * 1024:
            return None, "size_limit"

        ydl_opts = {
            'format': 'best[ext=mp4]/best',
            'outtmpl': base_output,
            'merge_output_format': 'mp4',
            'quiet': True,
            'no_warnings': True,
            'nocheckcertificate': True,
            'noplaylist': True,
            'max_filesize': MAX_FILE_SIZE_MB * 1024 * 1024,
            'concurrent_fragment_downloads': 4,
            'retries': 3,
            'fragment_retries': 3,
            'socket_timeout': 15,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            # Resolve actual downloaded filename (could be mp4 already)
            # If not mp4, try to remux to mp4
            downloaded = None
            for fname in os.listdir(self.download_path):
                if unique_id in fname:
                    downloaded = os.path.join(self.download_path, fname)
                    break
            if not downloaded:
                return None, "error"
            # If already mp4, keep path
            if downloaded.endswith(".mp4"):
                title = info.get('title', 'video')
                # Move to deterministic
                key = self._hash_url(url)
                final_path = os.path.join(self.download_path, f"{key}.mp4")
                try:
                    if os.path.exists(final_path):
                        os.remove(final_path)
                    os.replace(downloaded, final_path)
                    downloaded = final_path
                except Exception:
                    pass
                entry = self.file_cache.get(url) or {}
                entry['video'] = (downloaded, title, time.time())
                self.file_cache[url] = entry
                self.cache_index[url] = {"video_path": downloaded, "title": title, "ts": time.time()}
                self._save_index()
                return downloaded, title, False
            # Remux to mp4 (copy codecs)
            try:
                add_paths()
            except Exception:
                pass
            cmd = ["ffmpeg", "-y", "-i", downloaded, "-c:v", "copy", "-c:a", "copy", final_mp4_tmp]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(final_mp4_tmp):
                title = info.get('title', 'video')
                key = self._hash_url(url)
                final_path = os.path.join(self.download_path, f"{key}.mp4")
                try:
                    if os.path.exists(final_path):
                        os.remove(final_path)
                    os.replace(final_mp4_tmp, final_path)
                except Exception:
                    final_path = final_mp4_tmp
                entry = self.file_cache.get(url) or {}
                entry['video'] = (final_path, title, time.time())
                self.file_cache[url] = entry
                self.cache_index[url] = {"video_path": final_path, "title": title, "ts": time.time()}
                self._save_index()
                return final_path, title, False
            return None, "error"
        except Exception as e:
            print(f"Instagram download error: {e}")
            return None, "insta_private_or_unavailable"

    def mute_video(self, input_path: str):
        unique_id = str(uuid.uuid4())
        output_path = os.path.join(self.download_path, f"{unique_id}_muted.mp4")
        try:
            add_paths()
        except Exception:
            pass
        try:
            cmd = ["ffmpeg", "-y", "-i", input_path, "-c:v", "copy", "-an", output_path]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(output_path):
                return output_path
            return None
        except Exception as e:
            print(f"FFmpeg mute error: {e}")
            return None

    def instagram_muted(self, url: str):
        # Final muted cache
        cached_muted = self.file_cache.get(url, {}).get('muted')
        if cached_muted:
            path, title, ts = cached_muted
            if os.path.exists(path) and (time.time() - ts < CACHE_TTL_SECONDS):
                return path, title, True
            else:
                self.file_cache.get(url, {}).pop('muted', None)
        # Persistent index check
        idx = self.cache_index.get(url, {})
        if idx.get("muted_path") and os.path.exists(idx["muted_path"]):
            if time.time() - idx.get("ts", 0) < CACHE_TTL_SECONDS:
                return idx["muted_path"], idx.get("title", "video"), True
        # Download video first
        video_path, title_or_error, from_cache = self.download_instagram_video(url)
        if not video_path:
            return None, title_or_error, False
        muted = self.mute_video(video_path)
        # Clean original if not from cache
        if not from_cache:
            try:
                os.remove(video_path)
            except Exception:
                pass
        if muted:
            entry = self.file_cache.get(url) or {}
            entry['muted'] = (muted, title_or_error, time.time())
            self.file_cache[url] = entry
            # Persist
            key = self._hash_url(url)
            final_path = os.path.join(self.download_path, f"{key}_muted.mp4")
            try:
                if os.path.exists(final_path):
                    os.remove(final_path)
                os.replace(muted, final_path)
                muted = final_path
            except Exception:
                pass
            self.cache_index[url] = {"muted_path": muted, "title": title_or_error, "ts": time.time()}
            self._save_index()
            return muted, title_or_error, False
        return None, "error", False

def cleanup_file(file_path):
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception as e:
            print(f"Cleanup Error: {e}")
