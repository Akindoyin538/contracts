import shutil
import tempfile
import unittest
from pathlib import Path

import check_errors


class MissingSourceTest(unittest.TestCase):
    def test_missing_source_is_reported_and_others_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            shutil.copy(check_errors.ROOT / "docs" / "CONTRACTS.md", root / "docs")
            for slug in check_errors.CONTRACTS[1:]:
                dest = root / "contracts" / slug / "src"
                dest.mkdir(parents=True)
                shutil.copy(check_errors.ROOT / "contracts" / slug / "src" / "lib.rs", dest)
            old, check_errors.ROOT = check_errors.ROOT, root
            try:
                errors = check_errors.check_error_tables()
            finally:
                check_errors.ROOT = old
        self.assertEqual(len(errors), 1)
        self.assertIn("vault-registry", errors[0])
        self.assertIn("contracts/vault-registry/src/lib.rs", errors[0])


if __name__ == "__main__":
    unittest.main()
