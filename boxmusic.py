"""Box music: hold a card to the reader and its song plays."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit(
        "Box music needs Python 3.10 or newer, and this is Python %d.%d.\n"
        "Get a newer one from https://www.python.org/downloads/" % sys.version_info[:2]
    )

from cards import CardFileError, Song, load_cards, save_card, song_from_link
from players import Player, PlayerError, open_player
from readers import Reader, ReaderError, open_reader

CARDS_FILE = Path(__file__).with_name("cards.txt")

TITLE = r"""
 ____    ___   __ __      ___ ___  __ __  _____ ____   __
|    \  /   \ |  |  |    |   |   ||  |  |/ ___/|    | /  ]
|  o  )|     ||  |  |    | _   _ ||  |  (   \_  |  | /  /
|     ||  O  ||_   _|    |  \_/  ||  |  |\__  | |  |/  /
|  O  ||     ||     |    |   |   ||  :  |/  \ | |  /   \_
|     ||     ||  |  |    |   |   ||     |\    | |  \     |
|_____| \___/ |__|__|    |___|___| \__,_| \___||____\____|
"""


def play_cards(reader: Reader, player: Player, cards: dict[str, Song]) -> None:
    print(f"Cards I know: {len(cards)}. {reader.invitation} Ctrl+C to stop.\n")
    while True:
        card = reader.wait_for_card()
        song = cards.get(card)
        if song is None:
            print(f"I don't know card {card} yet. To give it a song: python3 {sys.argv[0]} teach\n")
            continue
        try:
            player.play(song)
        except PlayerError as error:
            print(error)
        print()


def teach_cards(reader: Reader, cards_file: Path) -> None:
    cards = load_cards(cards_file)
    print("Let's give a card a song. Ctrl+C when you're done.\n")
    while True:
        print(reader.invitation)
        card = reader.wait_for_card()
        if card in cards:
            print(f"Card {card} plays {cards[card]} right now. Paste a new link to change it.")
        else:
            print(f"New card: {card}")
        song = _ask_for_song()
        save_card(cards_file, card, song)
        cards[card] = song
        print(f"Done. Card {card} now plays {song}.\n")


def _ask_for_song() -> Song:
    while True:
        song = song_from_link(input("Paste a Spotify song link: "))
        if song is not None:
            return Song(song.track_id, input("What should I call it? ").strip())
        print("That isn't a song link. In Spotify: Share > Copy Song Link. Albums and playlists don't work.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Hold a card to the reader and its song plays.")
    parser.add_argument("command", nargs="?", choices=["play", "teach"], default="play")
    command = parser.parse_args().command

    print(TITLE)
    print("Hello, welcome to Box music!\n")
    try:
        if command == "teach":
            teach_cards(open_reader(), CARDS_FILE)
        else:
            cards = load_cards(CARDS_FILE)
            play_cards(open_reader(), open_player(), cards)
    except (KeyboardInterrupt, EOFError):
        print("\nBye!")
    except (CardFileError, ReaderError, PlayerError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
