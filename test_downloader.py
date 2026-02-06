from utils import Downloader, cleanup_file
import os
from static_ffmpeg import add_paths

def test_downloader():
    # add_paths()
    downloader = Downloader()
    # Using a very short youtube video for testing
    test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw" # Me at the zoo
    
    print(f"Testing info extraction for: {test_url}")
    info = downloader.get_info(test_url)
    
    if info:
        print(f"Success! Found title: {info.get('title')}")
    else:
        print(f"Failed to extract info!")

if __name__ == "__main__":
    print("Starting test...")
    test_downloader()
