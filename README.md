# Export audio for Dolphin

Adds **Export audio** to the right-click menu for one local video. It saves the first audio track as an AAC `.m4a` beside the video, copying compatible AAC without re-encoding when possible. The video stays unchanged. Existing files are never replaced. Processing is local, with no uploads.

## Requirements

- Dolphin with KDE Frameworks 5.85 or newer (including KDE Frameworks 6).
- Python 3.8 or newer, FFmpeg and ffprobe with AAC support, and the standard Linux `nice` command.
- Optional: `notify-send` and an active desktop notification service for success/error messages.

## Install

1. Download and extract the release ZIP, or clone this repository.
2. Open a terminal in the folder containing `setup.py`. Run `python3 setup.py install`.
3. Close and reopen Dolphin. Right-click a supported local video and choose **Export audio**. Look under **Actions** if your Dolphin groups service menus there.

The installer does not install dependencies, need administrator access, or modify system settings.

## Uninstall

Run `python3 setup.py uninstall` from the extracted folder. Existing audio copies are kept.
