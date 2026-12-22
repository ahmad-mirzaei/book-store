from django.test import TestCase

from .services import LEVEL_THRESHOLDS


class ThresholdTests(TestCase):
    def test_thresholds(self):
        self.assertEqual(
            LEVEL_THRESHOLDS,
            {"beginner": 200, "intermediate": 400, "advanced": 600},
        )
