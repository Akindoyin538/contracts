import re
import unittest

import check_errors

DOC = """## demo
### Errors
| 1 | `Alpha` | x |
#### Limits
| 7 | `Other` | y |
"""


class TableBoundsTest(unittest.TestCase):
    def test_table_stops_at_subheading(self):
        section = re.search(r"^## demo\s*$([\s\S]*?)(?=^## |\Z)", DOC, re.MULTILINE)
        import inspect
        src = inspect.getsource(check_errors.check_error_tables)
        pat = re.search(r're\.search\(r"(\^###\[.*?)", section', src).group(1)
        table = re.search(pat, section.group(1), re.MULTILINE)
        names = [n for _, n in check_errors.ROW.findall(table.group(1))]
        self.assertEqual(names, ["Alpha"])


if __name__ == "__main__":
    unittest.main()
