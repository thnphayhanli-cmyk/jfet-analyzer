"""Unit tests for the repaired Lab 05 core (jfet_transfer / jfet_selfbias)."""
import math
import sys
import unittest

sys.path.insert(0, r'C:\Users\B6827526\Projects\jfet-analyzer')

import jfet_selfbias as sb
import jfet_transfer as tf


class TestValidate(unittest.TestCase):
    def test_valid(self):
        self.assertIsNone(tf.validate(8.0, -4.0))
        self.assertIsNone(sb.validate_circuit(15.0, 2.0, 1.0))

    def test_invalid_idss(self):
        for bad in (0.0, -1.0, float('nan'), float('inf'), True, '8', None):
            with self.assertRaises(ValueError):
                tf.validate(bad, -4.0)

    def test_invalid_vp(self):
        for bad in (0.0, 4.0, float('nan'), float('inf'), True, 'x', None):
            with self.assertRaises(ValueError):
                tf.validate(8.0, bad)

    def test_nonfinite_vp_negative_inf_rejected(self):
        with self.assertRaises(ValueError):
            tf.validate(-float('inf'), -4.0)


class TestDrainCurrent(unittest.TestCase):
    def test_values(self):
        self.assertAlmostEqual(tf.drain_current(8.0, -4.0, 0.0), 8.0)
        self.assertAlmostEqual(tf.drain_current(8.0, -4.0, -2.0), 2.0)
        self.assertAlmostEqual(tf.drain_current(8.0, -4.0, -4.0), 0.0)
        self.assertAlmostEqual(tf.drain_current(8.0, -4.0, -5.0), 0.0)

    def test_jfet_vgs_must_be_nonpositive(self):
        with self.assertRaises(ValueError):
            tf.drain_current(8.0, -4.0, 1.0)

    def test_invalid_inputs(self):
        for args in [(8.0, -4.0, float('nan')), (float('nan'), -4.0, -2.0), (8.0, float('inf'), -2.0)]:
            with self.assertRaises(ValueError):
                tf.drain_current(*args)


class TestTransferCurve(unittest.TestCase):
    def test_shape_and_endpoints(self):
        vgs, ids = tf.transfer_curve(8.0, -4.0)
        self.assertEqual(len(vgs), 101)
        self.assertAlmostEqual(ids[0], 0.0)
        self.assertAlmostEqual(ids[-1], 8.0)
        self.assertLessEqual(vgs[0], 0.0)

    def test_bad_n(self):
        for n in (1, 0, -1, 1.5, True, '10', None):
            with self.assertRaises(ValueError):
                tf.transfer_curve(8.0, -4.0, n)


class TestSelfBias(unittest.TestCase):
    def test_known_root(self):
        idq, vgs = sb.solve_self_bias(8.0, -4.0, 1.0)
        self.assertAlmostEqual(idq, 2.0, places=6)
        self.assertAlmostEqual(vgs, -2.0, places=6)

    def test_invalid_rs(self):
        for rs in (0.0, -1.0, float('nan'), True, None):
            with self.assertRaises(ValueError):
                sb.solve_self_bias(8.0, -4.0, rs)

    def test_known_root_for_various_rs(self):
        for rs in (0.1, 0.5, 1.0, 2.0, 5.0, 10.0):
            idq, vgs = sb.solve_self_bias(8.0, -4.0, rs)
            self.assertGreaterEqual(idq, 0.0)
            self.assertLessEqual(idq, 8.0 + 1e-9)
            self.assertLessEqual(vgs, 0.0)
            self.assertGreaterEqual(vgs, -4.0 - 1e-9)
            residual = abs(idq - tf.drain_current(8.0, -4.0, vgs))
            self.assertLess(residual, 1e-6)

    def test_qpoint_saturation(self):
        q = sb.solve_qpoint(8.0, -4.0, 15.0, 2.0, 1.0)
        self.assertAlmostEqual(q["IDQ"], 2.0, places=6)
        self.assertAlmostEqual(q["VGSQ"], -2.0, places=6)
        self.assertAlmostEqual(q["VDSQ"], 9.0, places=6)
        self.assertTrue(q["saturated"])
        q2 = sb.solve_qpoint(8.0, -4.0, 6.0, 2.0, 1.0)
        self.assertFalse(q2["saturated"])
        self.assertAlmostEqual(q2["VDSQ"], 0.0, places=6)


if __name__ == '__main__':
    unittest.main()
