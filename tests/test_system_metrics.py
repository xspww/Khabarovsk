import unittest
from unittest import mock

from services.performance import system_metrics


class CpuPercentTest(unittest.TestCase):
    def setUp(self):
        self._saved = (system_metrics._last_value, system_metrics._last_at)
        system_metrics._last_value = 0.0
        system_metrics._last_at = 0.0
        self.now = 100.0
        self.samples = []

    def tearDown(self):
        system_metrics._last_value, system_metrics._last_at = self._saved

    def _patch(self):
        def sample():
            if not self.samples:
                raise AssertionError("_sample called more often than expected")
            return self.samples.pop(0)

        return mock.patch.multiple(
            system_metrics, _now=lambda: self.now, _sample=sample
        )

    def test_reuses_sample_within_min_interval(self):
        self.samples = [12.5, 30.0]
        with self._patch():
            self.assertEqual(system_metrics.cpu_percent(), 12.5)
            self.now += 0.5  # second poller calls right after the first
            self.assertEqual(system_metrics.cpu_percent(), 12.5)
            self.now += system_metrics._MIN_INTERVAL
            self.assertEqual(system_metrics.cpu_percent(), 30.0)

    def test_clamps_to_percent_range(self):
        self.samples = [140.0, -5.0]
        with self._patch():
            self.assertEqual(system_metrics.cpu_percent(), 100.0)
            self.now += system_metrics._MIN_INTERVAL
            self.assertEqual(system_metrics.cpu_percent(), 0.0)

    def test_sample_failure_keeps_last_value_and_retries(self):
        self.samples = [20.0]
        with self._patch():
            self.assertEqual(system_metrics.cpu_percent(), 20.0)
            self.now += system_metrics._MIN_INTERVAL
            # No sample queued: _sample raises, last value is kept.
            self.assertEqual(system_metrics.cpu_percent(), 20.0)
            self.samples = [42.0]
            self.assertEqual(system_metrics.cpu_percent(), 42.0)


if __name__ == "__main__":
    unittest.main()
