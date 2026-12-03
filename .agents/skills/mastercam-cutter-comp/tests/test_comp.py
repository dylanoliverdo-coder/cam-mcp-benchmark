"""Regression examples from the public bracket. Pass a benchmark checkout as the sole argument."""

from copy import deepcopy
from pathlib import Path
import sys
import json
from tempfile import TemporaryDirectory
from unittest import TestCase, main

BENCH = Path(sys.argv.pop(1))
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from chain_side import load, resolve, match_readback
from posted_comp import run, SLOT, REST


class Checks(TestCase):
    section = load(ROOT / "references/bracket-section.json")
    plan = load(ROOT / "references/bracket-chains.json")
    nc = ROOT / "references/bracket-mastercam.nc"
    folder = BENCH / "results/demo_bracket/standard_inch"
    setup = folder / "mastercam-shop-finish-threaded/setup.json"

    def test_original_input_and_observed_travel(self):
        for c in self.plan["chains"]:
            r = resolve(c, self.section)
            self.assertEqual(r["action"], "reverse")
            self.assertEqual(
                r["recommended_vertices_uv_mm"],
                [tuple(p) for p in reversed(c["vertices_uv_mm"])],
            )
        with self.assertRaisesRegex(ValueError, "travel differs"):
            match_readback(
                self.plan["chains"],
                dict(self.plan, observed_via="chain_manager"),
                self.section,
            )
        good = deepcopy(self.plan)
        good["observed_via"] = "chain_manager"
        for c in good["chains"]:
            c["vertices_uv_mm"].reverse()
        match_readback(self.plan["chains"], good, self.section)
        for key, val in (
            ("register", 3),
            ("side", "right"),
            ("mode", "off"),
            ("diameter_mm", 6.35),
        ):
            bad = deepcopy(good)
            bad["chains"][1][key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                match_readback(self.plan["chains"], bad, self.section)
        good["tool_z_world"] = [0, 0, -1]
        with self.assertRaisesRegex(ValueError, "coordinate frame"):
            match_readback(self.plan["chains"], good, self.section)

    def test_pocket_outside_and_ambiguous(self):
        c = deepcopy(self.plan["chains"][0])
        c.update(closed=True, vertices_uv_mm=[[0, 0], [120, 0], [120, 80], [0, 80]])
        c["clear_gaps_uv_mm"] = [[[120, 36], [120, 44]]]
        self.assertEqual(resolve(c, self.section)["action"], "reverse")
        ring = next(r for r in self.section["rings_uv_mm"] if len(r) > 100)
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
        c["vertices_uv_mm"] = ring if area > 0 else ring[::-1]
        self.assertEqual(resolve(c, self.section)["action"], "keep")
        c["side"] = "right"
        self.assertEqual(resolve(c, self.section)["action"], "reverse")
        c.update(closed=False, vertices_uv_mm=[[130, 50], [135, 50]])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            resolve(c, self.section)

    def test_short_penetration_and_wrong_frame(self):
        c = deepcopy(self.plan["chains"][0])
        c["vertices_uv_mm"] = [[131, 44], [94.6, 44]]
        with self.assertRaisesRegex(ValueError, "protected material"):
            resolve(c, self.section)
        setup = load(self.setup)
        setup["translation_mm"] = [1, 0, 0]
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / "shifted.json"
            f.write_text(json.dumps(setup))
            with self.assertRaisesRegex(ValueError, "zero translation"):
                run(self.nc, self.nc, [SLOT, REST], True, f)

    def test_two_mastercam_posts(self):
        for name in ("mastercam-shop-finish", "mastercam-shop-finish-threaded"):
            with self.subTest(name=name):
                result = run(
                    self.folder / name / "program.nc",
                    self.nc,
                    [SLOT, REST],
                    True,
                    self.folder / name / "setup.json",
                )
                self.assertEqual(len(result["matched"]), 2)

    def test_first_post_controls(self):
        variants = [
            ("N2640 G41 D3", "N2640 G42 D3"),
            ("N3080 G41 D8", "N3080 G41 D3"),
            ("N2660 G1 X3.8652", "N2660 G1 X5.4600"),
            ("N3090 X3.8027", "N3090 X3.5027"),
            ("N3120 G40 Y1.5586", "N3120 G40 Y1.8000"),
            ("N2650 G3", "N2650 G2"),
            ("N2670 Y1.5423", "N2670 Y1.7923"),
            ("N2640 G41 D3", "N2640 G40"),
            ("N2640 G41 D3", "N2640 G41 D3 G68"),
            ("N3050 Y1.591", "N3050 X999 Y1.591"),
        ]
        raw = self.nc.read_text()
        with TemporaryDirectory() as d:
            f = Path(d) / "trial.nc"
            for before, after in variants:
                self.assertEqual(raw.count(before), 1)
                f.write_text(raw.replace(before, after))
                with self.subTest(after=after), self.assertRaises(ValueError):
                    run(f, self.nc, [SLOT, REST], True, self.setup)


if __name__ == "__main__":
    main()
