# PULSEWAVE

A Windows desktop music-player interface built with Python and Tkinter. Audio playback for imported local files uses the Windows Multimedia Control Interface (MCI) through Python's standard-library `ctypes` module.

## Requirements

- Windows (required for the current MCI audio backend)
- Python 3.10 or newer recommended
- No third-party Python packages required

## Run

```powershell
python main.py
```

## Project layout

```text
pulsewave/
├── pulsewave/
│   ├── __init__.py
│   ├── config.py
│   ├── player.py
│   └── widgets.py
├── main.py
└── README.md
```

## Current behaviour and limitations

- The six built-in entries are sample track metadata; they do not include audio files. Import local audio files to play sound.
- Imported formats are WAV, MP3, WMA and MIDI, subject to Windows MCI decoder support. Standard PCM WAV is the recommended format.
- The visualizer is an animated UI element, not a real-time audio-spectrum analyser.
- Playlists, liked-song state and recent history are currently held in memory and reset when the application closes.
- The current implementation has been separated into configuration, reusable slider widget, application/player logic and the entry point. The main player class remains together for now to minimize behavioural changes; views and playback services can be separated further in a later refactor.
