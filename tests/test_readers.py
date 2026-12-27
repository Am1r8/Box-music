from __future__ import annotations

import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from readers import MISSES_UNTIL_LIFTED, Rc522Reader, ReaderError, TypedReader, open_reader

LIFTED = [None] * MISSES_UNTIL_LIFTED


class FakeChip:
    def __init__(self, reads=(), version=0x92):
        self._reads = iter(reads)
        self.READER = SimpleNamespace(Read_MFRC522=lambda register: version)

    def read_id_no_block(self):
        return next(self._reads)


def fake_library(make_chip) -> dict[str, ModuleType]:
    library = ModuleType("mfrc522")
    library.SimpleMFRC522 = make_chip
    return {"mfrc522": library}


@patch("readers.time.sleep", lambda seconds: None)
class TouchingCards(unittest.TestCase):
    def test_card_left_on_the_reader_counts_once(self):
        reader = Rc522Reader(FakeChip([111, None, 111, None, 111, 222]))
        self.assertEqual([reader.wait_for_card(), reader.wait_for_card()], ["111", "222"])

    def test_same_card_counts_again_after_it_is_lifted(self):
        reader = Rc522Reader(FakeChip([111, *LIFTED, 111]))
        self.assertEqual([reader.wait_for_card(), reader.wait_for_card()], ["111", "111"])


class TypingCards(unittest.TestCase):
    @patch("builtins.print")
    def test_asks_again_until_it_gets_a_number(self, _print):
        with patch("builtins.input", side_effect=["hello", "", " 5 "]):
            self.assertEqual(TypedReader().wait_for_card(), "5")


class FindingAReader(unittest.TestCase):
    def test_types_when_the_reader_library_is_missing(self):
        with patch.dict(sys.modules), patch.object(sys, "path", []):
            sys.modules.pop("mfrc522", None)
            self.assertIsInstance(open_reader(), TypedReader)

    def test_uses_the_rc522_when_it_answers(self):
        with patch.dict(sys.modules, fake_library(FakeChip)):
            self.assertIsInstance(open_reader(), Rc522Reader)

    def test_says_when_spi_is_off(self):
        def no_spi():
            raise FileNotFoundError(2, "No such file or directory")

        with patch.dict(sys.modules, fake_library(no_spi)), self.assertRaisesRegex(ReaderError, "SPI"):
            open_reader()

    def test_says_when_a_wire_is_loose(self):
        for silence in (0x00, 0xFF):
            with self.subTest(silence), patch.dict(sys.modules, fake_library(lambda: FakeChip(version=silence))):
                with self.assertRaisesRegex(ReaderError, "wires"):
                    open_reader()
