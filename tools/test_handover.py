"""Run from any working directory with Python 3.11+."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.handover import Entries, Display, plate, needle, blade_angle, PROVINCES


class Rows(unittest.TestCase):
    def setUp(self):
        self.b = Entries({1: ["A", "Pier1", "Pier1 arr", "B"], 2: ["B", "A"]}, target=4)

    def test_press_release(self):
        b = self.b
        self.assertEqual(b.frame(4, True), ["Pier1"])
        for _ in range(80):
            self.assertEqual(b.frame(4, True), [])
        b.frame(4)
        self.assertEqual(b.frame(4, True), ["Pier1 arr"])

    def test_back_then_follow(self):
        b = self.b
        b.panel("silent")
        b.panel("silent")
        b.frame(8)
        self.assertTrue(b.pending)
        self.assertEqual(b.panel("back"), [])
        self.assertEqual(b.panel("repeat"), ["Pier1"])
        self.assertEqual(b.frame(8), [])
        self.assertEqual(b.frame(17), [])
        self.assertEqual(b.frame(17), ["Pier1 arr"])

    def test_two_independent_events(self):
        self.b.frame(6)
        self.assertEqual(self.b.frame(6, True), ["Pier1", "Pier1 arr"])

    def test_unknown_and_first(self):
        b = Entries({1: ["A", "B"]})
        for _ in range(4):
            self.assertEqual(b.frame(-1), [])
        b.panel("back")
        self.assertEqual((b.pos, b.replay()), (0, []))
        self.assertEqual(b.frame(None, True, False), [])

    def test_reverse(self):
        b = self.b
        for _ in range(2):
            b.panel("silent")
        self.assertEqual(b.panel("forward"), ["B_#terminus"])
        self.assertEqual(b.panel("forward"), [])
        self.assertEqual((b.route, b.pos), (2, 0))

    def test_no_valid_opposite(self):
        for route in (1, 3):
            b = Entries({route: ["A", "B_#terminus"]}, route)
            self.assertEqual(b.panel("forward"), ["B_#terminus"])
            b.panel("forward")
            self.assertEqual((b.route, b.pos), (route, 0))
        self.assertRaises(ValueError, Entries, {1: []})


class Cab(unittest.TestCase):
    def test_handover(self):
        for dim in range(3):
            d = Display()
            self.assertEqual(d.frame(20, .016, dim, True, False), (True, False, True))
            self.assertEqual(d.frame(20.016, .016, dim, True, True), (True, True, False))
            d.frame(20.032, .016, dim, True, True, ai=True)
            self.assertEqual(d.frame(20.048, .016, dim, True, True), (True, True, True))
            self.assertTrue(d.frame(25, .016, dim, True, True)[2])
            self.assertEqual(d.level, dim)
            self.assertEqual(d.frame(26, .016, dim, False, True), (False, False, False))

    def test_dials(self):
        self.assertEqual([needle(t, 8) for t in (0, .25, .5, 1)], [0, 4, 8, 8])
        self.assertEqual(needle(.5, 6), 6)

    def test_projection(self):
        self.assertAlmostEqual(blade_angle(-.02, 1), 88.8542, places=4)
        self.assertEqual(blade_angle(0, -1), 90)
        self.assertRaises(ValueError, blade_angle, 0, 0)

    def test_number(self):
        for raw, expected in [("粤B·00123", "粤B00123"), ("B12345", "粤B12345"),
                              ("D12345", "粤BD12345"), ("粤D12345", "粤D12345"),
                              ("12345f", "粤B12345F"), (",B.T7041", "粤BT7041"),
                              ("沪a·7-7258", "沪A77258"), ("样车EV2001", "样车EV2001")]:
            self.assertEqual("".join(plate(raw, "")), expected)
        for province in PROVINCES:
            self.assertEqual(plate(province + "a00123", ""), (province + "A", "00123"))
        self.assertEqual(plate("bad!", "00123"), ("粤B", "00123"))
        self.assertIsNone(plate("", "??"))


if __name__ == "__main__":
    unittest.main()
