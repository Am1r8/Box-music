"""Which card plays which song. Everything lives in cards.txt, one card per line."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

TRACK_LINK = re.compile(
    r"(?:https?://open\.spotify\.com/(?:intl-[a-z-]+/)?track/|spotify:track:)([A-Za-z0-9]{22})(?![A-Za-z0-9])"
)


class CardFileError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Song:
    track_id: str
    name: str = ""

    @property
    def link(self) -> str:
        return f"https://open.spotify.com/track/{self.track_id}"

    @property
    def uri(self) -> str:
        return f"spotify:track:{self.track_id}"

    def __str__(self) -> str:
        return self.name or self.link


def song_from_link(link: str, name: str = "") -> Song | None:
    match = TRACK_LINK.match(link.strip())
    return Song(match[1], name.strip()) if match else None


def is_card_number(text: str) -> bool:
    return text.isascii() and text.isdigit()


def load_cards(path: Path) -> dict[str, Song]:
    if not path.exists():
        return {}
    cards = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        card, link, name = (line.split(maxsplit=2) + ["", ""])[:3]
        song = song_from_link(link, name)
        if not is_card_number(card) or song is None:
            raise CardFileError(
                f"{path.name}, line {line_number}: I can't read this line.\n"
                "It should be a card number, a Spotify song link, then a name:\n"
                "5 https://open.spotify.com/track/58ge6dfP91o9oXMzq3XkIS 505"
            )
        cards[card] = song
    return cards


def save_card(path: Path, card: str, song: Song) -> None:
    """Add the card, or give it a new song. Other lines and comments stay as they are."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    kept = [line for line in lines if line.split(maxsplit=1)[:1] != [card]]
    kept.append(f"{card} {song.link} {song.name}".rstrip())

    # Write a copy first, so pulling the plug halfway can't eat the card list.
    unfinished = path.with_suffix(".tmp")
    with unfinished.open("w", encoding="utf-8") as file:
        file.write("\n".join(kept) + "\n")
        file.flush()
        os.fsync(file.fileno())  # the SD card may otherwise swap the names before the text is on it
    unfinished.replace(path)
