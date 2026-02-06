import time
from utils import Downloader
from static_ffmpeg import add_paths

def measure(label, func, *args, **kwargs):
    t0 = time.time()
    res = func(*args, **kwargs)
    dt = time.time() - t0
    print(f"{label}: {dt:.2f}s")
    return res, dt

def main():
    add_paths()
    d = Downloader()
    yt_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
    print("=== Performance Test ===")
    # Info extraction
    _, info_dt = measure("YouTube info", d.get_info, yt_url)
    # Audio download first time
    (path_title_first, _), audio_dt_1 = measure("YouTube audio first", lambda: d.download_audio(yt_url))
    # Audio download from cache
    (path_title_cache, _), audio_dt_2 = measure("YouTube audio cache", lambda: d.download_audio(yt_url))
    print(f"First vs Cache speedup: {(audio_dt_1 / max(audio_dt_2, 1e-6)):.2f}x")
    # Clean (not removing cached to see reuse)
    print("Done.")

if __name__ == "__main__":
    main()
