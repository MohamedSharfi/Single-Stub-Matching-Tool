"""Run with:  python -m unittest -v"""

import cmath
import math
import random
import unittest
from pathlib import Path

import stubmatch as sm

DATA = Path(__file__).parent / "data" / "ATF-35076.s2p"


class Matching(unittest.TestCase):
    def test_network_gives_the_requested_gamma(self):
        rng = random.Random(1)
        for _ in range(5000):
            gamma = sm.polar(rng.uniform(0.001, 0.99), rng.uniform(-180, 180))
            for match in sm.stub_match(gamma):
                self.assertAlmostEqual(abs(sm.network_gamma(match) - gamma), 0, 9)
                self.assertTrue(0 <= match.line < 0.5 and 0 <= match.stub < 0.5)

    def test_resistance_equal_to_z0(self):
        for x in (-80, -5, 5, 80):
            gamma = 1j * x / (100 + 1j * x)
            for match in sm.stub_match(gamma):
                self.assertAlmostEqual(abs(sm.network_gamma(match) - gamma), 0, 9)

    def test_already_matched(self):
        self.assertEqual(sm.stub_match(0), [sm.Match(0.0, 0.0)])

    def test_rejects_gamma_outside_the_smith_chart(self):
        with self.assertRaises(ValueError):
            sm.stub_match(1.0)

    def test_paper_lengths(self):
        """Lengths worked out in the original paper at 7 and 10 GHz."""
        cases = [((0.720, 107.95), (0.161, 0.178)),
                 ((0.196, -17.73), (0.3839, 0.0605)),
                 ((0.786, 147.70), (0.098, 0.190)),
                 ((0.220, -169.95), (0.0934, 0.0674))]
        for gamma, expected in cases:
            match = sm.stub_match(sm.polar(*gamma))[0]
            self.assertAlmostEqual(match.line, expected[0], delta=0.001)
            self.assertAlmostEqual(match.stub, expected[1], delta=0.001)


class Transistor(unittest.TestCase):
    def setUp(self):
        self.rows = {r[0]: r[1:] for r in sm.read_s2p(DATA)}

    def test_reads_every_row(self):
        self.assertEqual(sorted(self.rows), list(range(2, 19)))

    def test_no_conjugate_match_when_potentially_unstable(self):
        self.assertLess(sm.stability(*self.rows[10])[0], 1)
        self.assertIsNone(sm.conjugate_match(*self.rows[10]))

    def test_conjugate_match_matches_both_ports(self):
        s11, s21, s12, s22 = s = self.rows[18]
        gs, gl = sm.conjugate_match(*s)
        g_in = s11 + s12 * s21 * gl / (1 - s22 * gl)
        g_out = s22 + s12 * s21 * gs / (1 - s11 * gs)
        self.assertAlmostEqual(abs(g_in - gs.conjugate()), 0, 9)
        self.assertAlmostEqual(abs(g_out - gl.conjugate()), 0, 9)

    def test_gain_equals_the_textbook_maximum(self):
        s = self.rows[18]
        k = sm.stability(*s)[0]
        g_max = abs(s[1] / s[2]) * (k - math.sqrt(k**2 - 1))
        self.assertAlmostEqual(
            sm.transducer_gain(*s, *sm.conjugate_match(*s)), g_max, 9)


if __name__ == "__main__":
    unittest.main()
