"""_exit_mode_a: an exit on the last bar must differ from "no exit yet" (paper trades closed a day late)."""
import os
import unittest
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django  # noqa: E402
django.setup()
from api.tasks import _exit_mode_a  # noqa: E402


class ExitModeATest(unittest.TestCase):
    def test_exit_on_last_bar_vs_open(self):
        close = [100, 110, 120]
        self.assertEqual(_exit_mode_a([0, 0, -1], close, 0, 3), 2)   # distribution flip today
        self.assertEqual(_exit_mode_a([0, 0, 0], close, 0, 3), 3)    # still open


if __name__ == "__main__":
    unittest.main()
