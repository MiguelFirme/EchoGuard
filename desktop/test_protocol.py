import unittest

from protocol import Reading, parse_data_line


class ProtocolTests(unittest.TestCase):
    def test_valid_readings(self):
        self.assertEqual(
            parse_data_line("DATA,84,-1.0,SCAN,-1\r\n"),
            Reading(84, -1.0, "SCAN", -1),
        )
        self.assertEqual(
            parse_data_line("DATA,96,35.2,TRACK,93"),
            Reading(96, 35.2, "TRACK", 93),
        )

    def test_ignores_human_output_and_invalid_data(self):
        for line in (
            "Sentinela iniciado | Alcance do alvo: 50 cm",
            "DATA,181,35.2,TRACK,90",
            "DATA,84,nan,TRACK,90",
            "DATA,84,35.2,SCAN,90",
            "DATA,84,35.2,TRACK,-1",
            "DATA,84,35.2,SCAN,-1,extra",
        ):
            with self.subTest(line=line):
                self.assertIsNone(parse_data_line(line))


if __name__ == "__main__":
    unittest.main()
