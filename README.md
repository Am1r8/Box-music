# Box music

Put a card on the reader and its song starts playing on Spotify. It's a Raspberry Pi, a cheap RFID reader and a bit of Python, inspired by the record player: you pick a song by picking something up.

<a href="https://cdn.jsdelivr.net/gh/Am1r8/Box-music@1981ba9/film-2022.mp4"><img src="card.webp" width="800" alt="A hand holds a white card to the RFID reader on a Raspberry Pi, and the song changes from Just the Two of Us to 505"></a>

That's the one I built in 2022. [Watch it with sound](https://cdn.jsdelivr.net/gh/Am1r8/Box-music@1981ba9/film-2022.mp4).

## Try it without a Pi

You need git and Python 3.10 or newer, nothing else.

```bash
git clone https://github.com/Am1r8/Box-music.git
python3 Box-music/boxmusic.py
```

On Windows, write `py` instead of `python3`. On a Mac, the Python that comes with the system is too old, so install one from [python.org](https://www.python.org/downloads/) first.

With no reader connected, you type a card number instead. With no Spotify keys, it only pretends to play. Cards 1 to 9 are the songs I had on my own cards in 2022, so type 5 and press Enter:

```
Card: 5
Pretending to play: 505
https://open.spotify.com/track/58ge6dfP91o9oXMzq3XkIS
```

To hear the real song from a laptop, make a virtual environment, run `pip install -r Box-music/requirements.txt` in it and do [Connect Spotify](#connect-spotify) below. Cards you teach on a laptop go into the same `cards.txt` as the ones from your Pi, so take the typed numbers out again when you're done.

## What you need

- A Raspberry Pi with the 40-pin header, running Raspberry Pi OS Bookworm or newer
- An RC522 RFID reader. It usually comes with a white card and a blue key fob, and you can use both
- More 13.56 MHz MIFARE Classic cards, one per song. The 125 kHz kind won't read
- Seven female-to-female jumper wires
- A soldering iron, if your reader's pins come loose in the bag
- Spotify Premium, because Spotify doesn't let apps control free accounts

The Pi is only the remote. The music comes out of whatever has Spotify open: your phone, your laptop, a speaker.

## Wire the reader

Turn the Pi off first. The numbers are positions on the header, not GPIO numbers.

| RC522 | Pi pin | Name on the Pi |
|---|---|---|
| SDA | 24 | GPIO 8 (CE0) |
| SCK | 23 | GPIO 11 (SCLK) |
| MOSI | 19 | GPIO 10 (MOSI) |
| MISO | 21 | GPIO 9 (MISO) |
| IRQ | not connected | |
| GND | 6 | Ground |
| RST | 22 | GPIO 25 |
| 3.3V | 1 | 3.3V, never 5V |

## Install

Turn on SPI, which is how the Pi talks to the reader: run `sudo raspi-config`, choose Interface Options, then SPI, then reboot.

Then, from your home folder on the Pi:

```bash
sudo apt update
sudo apt install git python3-venv python3-rpi-lgpio python3-spidev
git clone https://github.com/Am1r8/Box-music.git
python3 -m venv --system-site-packages Box-music/env
source Box-music/env/bin/activate
pip install -r Box-music/requirements.txt
pip install --no-deps mfrc522==0.0.7
python3 Box-music/boxmusic.py
```

Keep the `--no-deps`. Without it, pip also installs the old RPi.GPIO, which doesn't work on a Pi 5.

Touch a card. If it says it doesn't know that card yet, your wiring is right. Every time you open a new terminal, run the `source` line again before you start it.

## Connect Spotify

1. Go to the [Spotify developer dashboard](https://developer.spotify.com/dashboard) and create an app. Any name works.
2. Set its redirect URI to exactly `http://127.0.0.1:8888/callback`.
3. Add these two lines to the end of `~/.bashrc` on the Pi, with the Client ID and Client Secret from the dashboard. Then open a new terminal.

```bash
export SPOTIPY_CLIENT_ID="your client id"
export SPOTIPY_CLIENT_SECRET="your client secret"
```

The first time you run it, it prints a link. Open it on any computer and say yes. The page it sends you to won't load, and that's expected: copy its address from the browser and paste it into the terminal. After that it remembers you.

Keep the two keys out of `cards.txt` and out of git.

## Teach it a card

```bash
python3 Box-music/boxmusic.py teach
```

```
Hold a card to the reader.
New card: 123456789012
Paste a Spotify song link: https://open.spotify.com/track/58ge6dfP91o9oXMzq3XkIS
What should I call it? 505
Done. Card 123456789012 now plays 505.
```

In Spotify, the link is under Share, then Copy Song Link. Everything is saved in `cards.txt`, one card per line, so you can also edit it by hand. Press Ctrl+C when you're done, then start it without `teach` and play your cards.

## Start it when the Pi turns on

Do this once everything above works and you've logged in to Spotify, because a service can't ask you to log in. It can't read `~/.bashrc` either, so the two keys go into a file of their own:

```bash
mkdir -p ~/.config/box-music ~/.config/systemd/user
nano ~/.config/box-music/keys
```

Write the same two lines as before, without the word `export`:

```
SPOTIPY_CLIENT_ID="your client id"
SPOTIPY_CLIENT_SECRET="your client secret"
```

Then turn the service on:

```bash
chmod 600 ~/.config/box-music/keys
cp ~/Box-music/box-music.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now box-music
sudo loginctl enable-linger $USER
```

The last line lets it start before anyone logs in to the Pi. To see what it's doing, run `journalctl --user-unit box-music -f`. Before you teach it a card, run `systemctl --user stop box-music`, and `start` it again afterwards, because only one program can use the reader at a time.

## When it doesn't work

**"Spotify isn't active on any device."** Open Spotify on your phone or laptop, play anything for a second, then try the card again. This is the one you'll see most, because Spotify stops counting a device as active when it's been quiet for a while.

**"The reader isn't answering."** Look for a loose wire, or header pins pushed through the reader but not soldered. They look connected and they aren't.

**"The Pi's SPI port is off."** Turn it on in `raspi-config` and reboot.

**It asks you to type a card number, on the Pi.** The Python you're using doesn't have the reader library. Run the `source` line, then the `mfrc522` line from the install.

**"Spotify said no."** The app's owner and the person logged in both need Premium. If a friend logs in, add them under User Management in the dashboard first.

**Nothing happens when you touch a card.** Hold it flat against the reader for a second. If it still does nothing, it's probably a 125 kHz card.

## Tests

Inside the `Box-music` folder, run `python3 -m unittest`. The tests need no Pi, no reader and no internet.

I rewrote this in 2026 and tested it with a pretend reader. The reader and the start-up service haven't run on a real Pi yet. My original script is in [2022/main.py](2022/main.py), as I left it, except that the card numbers are now 1 to 9.

Amir Soleimanian
