import os
import re
import unittest
from pathlib import Path


GUIDE = Path(__file__).resolve().parents[1] / "guide"
OPEN_ERP = Path(os.environ.get("OPEN_ERP_SOURCE", Path(__file__).resolve().parents[2] / "Open-ERP-DEV"))
BOLD = re.compile(r"\*\*((?:\\.|[^*\\])+?)\*\*")


def guide_labels():
    for page in sorted(GUIDE.glob("*.md")):
        if page.name.startswith("_"):
            continue
        text = page.read_text(encoding="utf-8")
        for match in BOLD.finditer(text):
            number = text.count("\n", 0, match.start()) + 1
            # "**Database** > **Agent API...**" and "**A > B**" both name separate labels.
            for label in match.group(1).split(" > "):
                yield page.name, number, " ".join(label.replace("\\*", "*").split())


@unittest.skipUnless((OPEN_ERP / "packages").is_dir(), "Open ERP source not found; set OPEN_ERP_SOURCE")
class ScreenGuideTests(unittest.TestCase):
    def test_every_bold_label_starts_a_string_in_open_erp(self):
        source = "\n".join(
            path.read_text(encoding="utf-8", errors="ignore")
            for folder in ("packages", "libs")
            for path in (OPEN_ERP / folder).rglob("*.py")
            if "tests" not in path.parts
        )
        missing = [
            f"{page}:{number}: {label}"
            for page, number, label in guide_labels()
            if f'"{label}' not in source and f"'{label}" not in source
        ]
        self.assertEqual(missing, [], "Guide labels that are not on-screen text in Open ERP")


if __name__ == "__main__":
    unittest.main()
