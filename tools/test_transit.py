"""Pure Python controls for the sign, IBIS/PA and wiper chapters."""
import contextlib
import io
from itertools import product
from pathlib import Path
import sys
import tempfile
import unittest

import service_check
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import service
import signs
import wipers


def card(a=3, b=65):
    data = bytearray(256 * 64 * 4)

    def set_pixel(x, y, r=0, g=0, b=0, alpha=255):
        i = 4 * (y * 256 + x)
        data[i:i + 4] = bytes([r, g, b, alpha])

    set_pixel(255, 63, b=1)
    set_pixel(43, 55, b=a)
    set_pixel(75, 55, b=b)
    return data, set_pixel


class Signs(unittest.TestCase):
    def test_three_signs(self):
        self.assertEqual(signs.effective("auto", True, True), "k++")
        self.assertEqual(signs.effective("auto", False, True), "text")
        choices = ("text", "k++", "rd24", "off")
        for requests in product(choices, repeat=3):
            for k, rd in product((False, True), repeat=2):
                out = tuple(signs.effective(p, k, rd) for p in requests)
                allowed = {"text", "off"} | ({"k++"} if k else set()) | ({"rd24"} if rd else set())
                self.assertEqual(out, tuple(p if p in allowed else "text" for p in requests))

    def test_krueger_control_rows(self):
        data, paint = card()
        for y in (35, 36):
            for x in (50, 54, 59):
                paint(x, y, b=102)
        paint(54, 35, r=16, b=102)
        self.assertEqual(signs.krueger_rows((256, 64), data), (50, 59, [36]))
        small = bytearray(128 * 32 * 4)
        small[-2:] = b"\x80\xff"
        self.assertEqual(signs.krueger_rows((128, 32), small), (25, 29, []))
        small[-2] = 0
        self.assertRaises(ValueError, signs.krueger_rows, (128, 32), small)

    def test_rotation_crop_and_threshold(self):
        data, paint = card()
        for x, y in [(32, 0), (34, 0), (23, 0), (0, 47), (32, 24)]:
            paint(x, y, r=128)
        paint(33, 0, r=127)
        full = signs.rd_frame((256, 64), data)
        self.assertEqual(len(full), 24)
        self.assertEqual(len(full[0]), 176)
        self.assertEqual([x for x, on in enumerate(full[0]) if on], [30, 32, 64, 122])
        self.assertTrue(full[23][111])
        self.assertEqual(signs.rd_frame((256, 64), data, side=True), [r[64:] for r in full])

    def test_rd_edges(self):
        for w in (0, 1, 63, 64, 65, 220, 221, 224):
            data, paint = card(w, 1)
            for x in range(w):
                paint(32 + x, 0, r=255)
            first = signs.rd_frame((256, 64), data)
            self.assertEqual(sum(first[0]), w if w <= 64 else 54)
            self.assertEqual(first, signs.rd_frame((256, 64), data, min(w, 220) + 14))
            if w > 64:
                self.assertEqual(sum(signs.rd_frame((256, 64), data, 1)[0]), 56)
            if w > 220:
                self.assertEqual(sum(signs.rd_frame((256, 64), data, 115)[0]), 50)

    def test_invalid_material(self):
        for data, _ in (card(0, 0), card(225), card(1, 255)):
            self.assertRaises(ValueError, signs.rd_lengths, (256, 64), data)
        data, paint = card()
        paint(75, 55, r=1, b=30)
        self.assertRaises(ValueError, signs.rd_lengths, (256, 64), data)
        paint(75, 55, b=30)
        paint(255, 63, alpha=0)
        self.assertRaises(ValueError, signs.rd_lengths, (256, 64), data)
        self.assertRaises(ValueError, signs.rd_lengths, (128, 32), data)


class Service(unittest.TestCase):
    def test_teaching_depot(self):
        # Fixed exercise only. Preserve empty fields, trip direction and raw IDs.
        fixture = Path(__file__).resolve().parents[1] / "examples" / "lesson-17.hof"
        rows = fixture.read_text(encoding="utf-8-sig").splitlines()

        def blocks(tag, n):
            return [rows[i+1:i+1+n] for i, x in enumerate(rows) if x == tag]

        self.assertEqual(blocks("stringcount_terminus", 1), [["8"]])
        self.assertEqual(blocks("stringcount_busstop", 1), [["4"]])
        self.assertEqual(blocks("[global_strings]", 2), [["1", "Workshop17"]])
        terms = blocks("[addterminus]", 10)
        self.assertEqual([t[0] for t in terms], ["171", "172"])
        self.assertEqual([t[9] for t in terms], [r"Lab\17-out.png", r"Lab\17-in.png"])
        stops = blocks("[addbusstop]", 5)
        self.assertEqual(stops[1], ["Pier1", "一号码头", "Pier One", "", "一号码头"])
        order = [r[0] for r in stops]
        trips = blocks("[infosystem_trip]", 4)
        self.assertEqual([(r[0], r[2], r[3]) for r in trips],
                         [("1701", "171", "17"), ("1702", "172", "17")])
        self.assertEqual(blocks("[infosystem_busstop_list]", 4),
                         [["3", *order], ["3", *reversed(order)]])
        self.assertEqual([t[1] for t in terms], [order[-1], order[0]])

    def test_direction_and_tie(self):
        routes = [(0, 7, ["A", "C"]), (1, 7, ["B", "C"]), (2, 8, ["A", "C"])]
        self.assertEqual(service.match_route(routes, 7, ["A", "C"]), 0)
        self.assertIsNone(service.match_route(routes, 7, ["X", "C"]))
        self.assertIsNone(service.match_route(routes, 8, []))

    def test_event_pairs(self):
        ids = ["A", "start", "Gate1", "Gate11", "C", "C1"]
        self.assertEqual(service.paired_events(ids, 3),
                         [("start", None), ("Gate1", "Gate11"), ("C", "C1")])
        self.assertIsNone(service.paired_events(ids, 4))
        self.assertIsNone(service.paired_events(ids + ["D", "bad"]))
        self.assertIsNone(service.paired_events(["A", "B", "C", "C1"]))
        odd = ["A", "start", "B arr", "C", "C arr", "D", "D arr"]
        self.assertEqual(service.paired_events(odd)[1:],
                         [("B", "B arr"), ("C", "C arr"), ("D", "D arr")])

    def test_long_press_release_and_double_binding(self):
        key = service.ForwardKey()
        events = [("cp_microphone", 0), ("IBIS_vor", .02), ("cp_microphone", .5),
                  ("cp_microphone_off", .6), ("cp_microphone", .7), ("cp_microphone_off", .8)]
        self.assertEqual([key.accept(*e) for e in events], [True, False, False, False, True, False])

    def test_timetable_correction(self):
        pos = service.Cursor(5)
        pos.correct(3)
        for i in (0, 1, 2, 3):
            pos.timetable(i)
            self.assertEqual(pos.current, 3)
        self.assertIsNone(pos.manual)
        pos.correct(1)
        pos.timetable(3)
        self.assertEqual(pos.current, 1)
        pos.timetable(4)
        self.assertEqual(pos.current, 4)
        self.assertFalse(pos.advance())
        pos.timetable(0)
        self.assertTrue(pos.advance())
        pos.sync()
        self.assertEqual(pos.current, 0)
        self.assertRaises(ValueError, pos.correct, 5)
        self.assertRaises(ValueError, service.Cursor, 0)

    def test_declared_vs_convenience_vm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            bus = root / "Vehicles" / "Demo" / "main.bus"
            d = bus.parent
            d.mkdir(parents=True)
            bus.write_text("[model]\nm.cfg\n[script]\n1\nvoice.osc\n"
                           "[varnamelist]\n1\nnum.txt\n[stringvarnamelist]\n1\nstr.txt\n")
            (d / "m.cfg").touch()
            (d / "voice.osc").write_text(
                "{trigger:cp_microphone}\n(L.L.tx_pos)\n"
                + "".join(f"(S.L.txv_num{i})\n" for i in range(10))
                + "".join(f"(S.$.txv_str{i})\n" for i in range(9))
                + "\"(L.L.txv_ignored)\" ' (S.$.txv_comment)\n{end}\n")
            (d / "num.txt").write_text("tx_pos\ntxv_str0\n")
            (d / "str.txt").write_text("txv_num0\n")
            self.assertFalse(service_check.inspect_entry(root, bus, ["tx_"])["findings"])
            args = [str(root), "--vehicle", "Demo", "--prefix", "tx_", "--prefix", "txv_"]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(service_check.main(args), 1)
            row = service_check.inspect_entry(root, bus, ["tx_", "txv_"])
            codes = [f["code"] for f in row["findings"]]
            self.assertEqual(codes.count("UNDECLARED_NUM"), 10)
            self.assertEqual(codes.count("UNDECLARED_STR"), 9)
            (d / "num.txt").write_text("tx_pos\n" + "".join(f"txv_num{i}\n" for i in range(10)))
            (d / "str.txt").write_text("".join(f"txv_str{i}\n" for i in range(9)))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(service_check.main(args + ["--trigger", "cp_microphone"]), 0)
                self.assertEqual(service_check.main(args + ["--trigger", "cp_microphone_off"]), 1)
                self.assertEqual(service_check.main(args + ["--prefix", "typo_"]), 1)


class Wipers(unittest.TestCase):
    def test_phase_and_coverage(self):
        for delay in (.132, .138):
            self.assertEqual(wipers.positions(0, delay), (0, 0))
            self.assertEqual(wipers.positions(1, delay), (1, 1))
            self.assertGreater(wipers.positions(.5, delay)[0], wipers.positions(.5, delay)[1])
        areas = {"a": 1, "b": 2, "c": 3, "d": 4}
        got = wipers.coverage(areas, "abb", "bc")
        self.assertEqual(got, dict(left=3, right=5, shared=2, swept=6, untouched=4))
        self.assertRaises(ValueError, wipers.coverage, areas, "z", "a")

    def test_shared_cell_and_turnaround(self):
        hits = {"L": [.24, .24], "R": [.39]}
        self.assertEqual(wipers.crossings(0, .24, hits) + wipers.crossings(.24, 1, hits),
                         [(.24, "L"), (.39, "R")])
        self.assertEqual(wipers.crossings(1, 0, hits), [(.39, "R"), (.24, "L")])
        self.assertEqual(wipers.crossings(.24, .24, hits), [])
        self.assertEqual(wipers.crossings(0, 1, {"L": [1]}) + wipers.crossings(1, 0, {"L": [1]}),
                         [(1, "L")])

    def test_same_pose_capsules(self):
        a, b = (-1, 0, 0), (1, 0, 0)
        self.assertAlmostEqual(wipers.gap(a, b, (0, -1, .03), (0, 1, .03), .01, .01), .01)
        self.assertLess(wipers.gap(a, b, (0, -1, 0), (0, 1, 0), .01, .01), 0)
        self.assertEqual(wipers.gap(a, b, (0, 2, 0), (1, 2, 0)), 2)
        self.assertEqual(wipers.gap(a, b, (3, 0, 0), (3, 0, 0)), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
