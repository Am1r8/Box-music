"""Two ways to get a card number: the RC522 on a Pi, or the keyboard on anything else."""
from __future__ import annotations

import time
from typing import Protocol

from cards import is_card_number

# A card lying still can miss every other read, so one miss doesn't mean it's gone.
MISSES_UNTIL_LIFTED = 10
VERSION_REGISTER = 0x37


class ReaderError(Exception):
    pass


class Reader(Protocol):
    invitation: str

    def wait_for_card(self) -> str: ...


class TypedReader:
    invitation = "No card reader here, so type a card number and press Enter."

    def wait_for_card(self) -> str:
        while True:
            typed = input("Card: ").strip()
            if is_card_number(typed):
                return typed
            print("A card is just a number, like 5.")


class Rc522Reader:
    invitation = "Hold a card to the reader."

    def __init__(self, chip) -> None:
        self._chip = chip
        self._resting_card: int | None = None

    def wait_for_card(self) -> str:
        """Return the next card. One left on the reader counts once, until it's lifted."""
        misses = 0
        while True:
            card = self._chip.read_id_no_block()
            if card is None:
                misses += 1
                if misses >= MISSES_UNTIL_LIFTED:
                    self._resting_card = None
            else:
                misses = 0
                if card != self._resting_card:
                    self._resting_card = card
                    return str(card)
            time.sleep(0.05)


def open_reader() -> Reader:
    try:
        from mfrc522 import SimpleMFRC522
    except ModuleNotFoundError as error:
        if error.name == "mfrc522":
            return TypedReader()
        raise ReaderError(
            f"The card reader needs {error.name}, which isn't installed.\n"
            "Run: sudo apt install python3-rpi-lgpio python3-spidev\n"
            "Then make the env folder again with --system-site-packages, as in the README."
        ) from error
    except RuntimeError as error:
        raise _pins_error(error) from error

    try:
        chip = SimpleMFRC522()
    except FileNotFoundError as error:
        raise ReaderError(
            "The Pi's SPI port is off, so I can't talk to the reader.\n"
            "Run sudo raspi-config, turn on Interface Options > SPI, then reboot."
        ) from error
    except RuntimeError as error:
        raise _pins_error(error) from error

    # With a wire loose, the chip's answers tend to be all zeros or all ones.
    if chip.READER.Read_MFRC522(VERSION_REGISTER) in (0x00, 0xFF):
        raise ReaderError(
            "The reader isn't answering. Check the seven wires against the README,\n"
            "and check that the pins are soldered to the reader, not just pushed through."
        )
    return Rc522Reader(chip)


def _pins_error(error: RuntimeError) -> ReaderError:
    return ReaderError(
        f"I can't use the Pi's pins: {error}\n"
        "On a Pi 5 this usually means the old RPi.GPIO is installed.\n"
        "Run: pip uninstall RPi.GPIO, then sudo apt install python3-rpi-lgpio"
    )
