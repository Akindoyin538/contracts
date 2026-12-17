import unittest

import check_errors

SRC = """
#[contracterror]
#[derive(Copy, Clone)]
pub enum OtherError { A = 1, }

#[derive(Copy, Clone)]
pub enum Error { B = 2, }
"""


class EnumAttrTest(unittest.TestCase):
    def test_plain_error_not_matched_via_other_enum_attribute(self):
        self.assertIsNone(check_errors.ENUM.search(SRC))

    def test_attributed_error_matched(self):
        src = "#[contracterror]\n#[derive(Copy)]\npub enum Error { B = 2, }"
        self.assertIsNotNone(check_errors.ENUM.search(src))


if __name__ == "__main__":
    unittest.main()
