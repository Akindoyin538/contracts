import unittest

import check_errors


class VersionGrammarTest(unittest.TestCase):
    def test_ascii_version_accepted(self):
        self.assertTrue(check_errors.VERSION.fullmatch("1.2.3"))

    def test_fullwidth_digit_version_rejected(self):
        self.assertFalse(check_errors.VERSION.fullmatch("１.２.３"))

    def test_fullwidth_timestamp_rejected(self):
        self.assertFalse(check_errors.TIMESTAMP.fullmatch("２026-01-01T00:00:00Z"))


if __name__ == "__main__":
    unittest.main()
