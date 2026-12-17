import os
import tempfile
import unittest

from app import createArgumentParser, resolveMapArgument


MAPS = [
    {"name": "hk4e.map", "game": "Genshin Impact", "aliases": ["Genshin", "GI", "hk4e"]},
    {"name": "hkrpg.map", "game": "Honkai: Star Rail", "aliases": ["Honkai", "Star Rail", "HSR", "hkrpg"]},
    {"name": "nap.map", "game": "Zenless Zone Zero", "aliases": ["Zenless", "ZZZ", "nap"]},
    {"name": "beyond.map", "game": "Arknights Endfield", "aliases": ["Arknights", "Endfield", "beyond"]},
]


class CliMapArgumentTests(unittest.TestCase):
    def test_include_subfolders_option_is_available(self):
        parser = createArgumentParser(MAPS)
        args = parser.parse_args(["--input", "audio", "--include-subfolders"])
        self.assertTrue(args.include_subfolders)

    def test_game_aliases_resolve_to_builtin_maps(self):
        self.assertEqual(resolveMapArgument("genshin", MAPS), ("builtin", 0))
        self.assertEqual(resolveMapArgument("Honkai: Star Rail", MAPS), ("builtin", 1))
        self.assertEqual(resolveMapArgument("zzz", MAPS), ("builtin", 2))
        self.assertEqual(resolveMapArgument("beyond.map", MAPS), ("builtin", 3))

    def test_custom_map_path_is_resolved(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping = os.path.join(directory, "custom.tsv")
            with open(mapping, "w", encoding="utf-8") as mapping_file:
                mapping_file.write("hash\tpath\n")
            self.assertEqual(resolveMapArgument(mapping, MAPS), ("custom", mapping))

    def test_unknown_map_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown map"):
            resolveMapArgument("unknown-game", MAPS)


if __name__ == "__main__":
    unittest.main()
