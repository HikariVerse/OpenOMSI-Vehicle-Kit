"""Offline tests for production.frames. Only tiny synthetic captures are used."""
import math
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from production.frames import measure, wheel_residuals


class WheelResiduals(unittest.TestCase):
    def setUp(self):
        self.ref = dict(rear=(100, 100), front=(120, 100), roof=(108, 94), door=(115, 98))

    def test_signed_offsets_and_normalization(self):
        result = wheel_residuals(self.ref, dict(self.ref, door=(118, 94)))
        self.assertEqual(set(result['points']), {'roof', 'door'})
        self.assertEqual(result['worst'], 'door')
        self.assertEqual(result['points']['door'],
                         dict(dx_px=3, dy_px=-4, distance_px=5, per_1000=250))

    def test_rotated_scaled_and_translated(self):
        # A (20, 0) wheelbase becomes (8, 6), with the rear at (10, 20).
        model = dict(rear=[10, 20], front=[18, 26], roof=[15, 20], door=[16.6, 23.7])
        result = wheel_residuals(self.ref, model)
        self.assertAlmostEqual(result['scale'], 2)
        self.assertAlmostEqual(result['rotation_deg'], -math.degrees(math.atan2(3, 4)))
        for point in result['points'].values():
            self.assertAlmostEqual(point['distance_px'], 0)

    def test_bad_wheel_centres(self):
        for front in [(100, 100), (100.5, 100), (80, 100)]:
            with self.subTest(front=front), self.assertRaises(ValueError):
                wheel_residuals(self.ref, dict(self.ref, front=front))
        wheels = dict(front=(20, 0), rear=(0, 0))
        with self.assertRaises(ValueError):
            wheel_residuals(wheels, wheels)

    def test_invalid_points(self):
        for xy in [(1,), (1, 2, 3), (True, 0), ('x', 1), (math.nan, 2), (1, math.inf)]:
            with self.subTest(xy=xy), self.assertRaises(ValueError):
                wheel_residuals(self.ref, dict(self.ref, roof=xy))
        with self.assertRaises(ValueError):
            wheel_residuals(self.ref, dict(self.ref, extra=(0, 0)))


class RegionDelta(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.old, self.new = Path(tmp.name) / 'old', Path(tmp.name) / 'new'
        for root in (self.old, self.new):
            capture = root / 'S04' / 'capture'
            capture.mkdir(parents=True)
            (capture / 'result.json').write_text('{"exit":0}', encoding='utf8')
            (capture / 'engine.log').write_text('', encoding='utf8')
            with Image.new('RGB', (4, 3)) as image:
                if root == self.new:
                    image.putpixel((1, 0), (18, 0, 0))
                image.save(capture / 'frame.png')

    def test_local_change_and_unchanged_neighbour(self):
        regions = {'S04': {'meter': (1, 0, 2, 1), 'pillar': [2, 0, 4, 3]}}
        pair = measure(self.old, self.new, regions=regions)['pairs']['S04']
        self.assertEqual(pair['regions']['meter'],
                         dict(box=[1, 0, 2, 1], changed_pct=100, mae=6,
                              chg_over_16_pct=100, pixel_max=18))
        self.assertEqual(pair['regions']['pillar']['pixel_max'], 0)
        self.assertEqual(pair['mae'], 0.5)

    def test_invalid_regions(self):
        for box in [(-1, 0, 1, 1), (0, 0, 5, 1), (0, 0, 1, 4), (1, 0, 1, 2),
                    (0, 2, 3, 1), (0, 0, 1.5, 1)]:
            with self.subTest(box=box), self.assertRaises(ValueError):
                measure(self.old, self.new, regions={'S04': {'meter': box}})
        with self.assertRaises(ValueError):
            measure(self.old, self.new, regions={'unknown': {'meter': (0, 0, 1, 1)}})

    def test_legacy_result(self):
        pair = dict(original={}, updated={}, changed_pct=8.33333, mae=0.5,
                    chg_over_16_pct=8.33333, pixel_max=18)
        self.assertEqual(measure(self.old, self.new),
                         dict(count=1, before='old', after='new', worst='S04',
                              pairs={'S04': pair}))


if __name__ == '__main__':
    unittest.main(verbosity=2)
