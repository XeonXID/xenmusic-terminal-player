# XenMusic Terminal

A terminal-based music player powered by XenMusic API and MPV.

## Features

- Music search
- Trending music
- Personal recommendations
- Continue listening
- Favorites
- Listening history
- MPV audio playback
- XenAuth listener access token
- Responsive terminal interface
- Termux support
- Windows, Linux and macOS support

## Requirements

- Python 3.10+
- MPV
- XenMusic Developer API Key

## Installation

### Termux Android

Update packages:

    pkg update && pkg upgrade

Install dependencies:

    pkg install python mpv

Install XenMusic:

    pip install -r requirements.txt
    pip install .

Run:

    python -m xenmusic

### Windows

Install Python and MPV.

Install dependencies:

    py -m pip install -r requirements.txt
    py -m pip install .

Run:

    py -m xenmusic

### Linux

Install MPV:

    sudo apt install mpv

Install XenMusic:

    python3 -m pip install -r requirements.txt
    python3 -m pip install .

Run:

    python3 -m xenmusic

### macOS

Install MPV:

    brew install mpv

Install XenMusic:

    python3 -m pip install -r requirements.txt
    python3 -m pip install .

Run:

    python3 -m xenmusic

## Configuration

Open Settings from the application.

Configure:

- API Base URL
- Developer API Key
- XenAuth Access Token
- Audio Quality
- MPV executable

The Developer API Key is required.

The XenAuth Access Token is optional for ordinary search and
trending requests, but required for personal features.

## Keyboard shortcuts

| Key | Action |
|---|---|
| / | Search |
| Ctrl + K | Search |
| H | Home |
| T | Trending |
| P | For You |
| C | Continue listening |
| L | Library |
| F | Favorites |
| Space | Play / Pause |
| N | Next |
| S | Stop |
| E | Settings |
| R | Refresh |
| Q | Quit |

## Configuration location

The configuration is stored in the user's application
configuration directory using platformdirs.

The API key and listener token are stored locally.
On POSIX systems, the configuration file is restricted
to owner permissions where supported.

## Notes

- MPV must be installed and accessible through PATH,
  or configured manually in Settings.
- Personal recommendations require a valid XenAuth token.
- MPV IPC pause/resume controls are available on
  platforms where Unix domain sockets are supported.
- This application does not provide its own OAuth server.
- Users provide their own API credentials.

## License

MIT