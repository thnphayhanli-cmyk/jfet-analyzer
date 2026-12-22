"""Unit tests for the Lab 06 analyzer: EE01–EE09, cutoff, region, and input validation."""
import sys
import unittest

sys.path.insert(0, r'C:\Users\B6827526\Projects\jfet-analyzer')

from fetlab import analyze
from fetlab.models import ALLOWED_PAIRS
from fetlab.validation import ValidationError


CASES = [
    ("EE01", "jfet", "fixed", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"vg_v":-2},
     {"idq":2.0,"vgs":-2.0,"vds":11.0,"vg":-2.0,"vs":0.0,"vd":11.0,"status":"SATURATED","region":"SATURATION"}),
    ("EE02", "jfet", "self", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"rs_kohm":1},
     {"idq":2.0,"vgs":-2.0,"vds":9.0,"vg":0.0,"vs":2.0,"vd":11.0,"status":"SATURATED","region":"SATURATION"}),
    ("EE03", "jfet", "divider", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":1,"rs_kohm":1,"r1_kohm":400,"r2_kohm":100},
     {"idq":4.127016653792583,"vgs":-1.127016653792583,"vds":6.745966692414833,"vg":3.0,"vs":4.127016653792583,"vd":10.872983346207416,"status":"SATURATED","region":"SATURATION"}),
    ("EE04", "dmosfet", "fixed", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":0.5,"vg_v":1},
     {"idq":12.5,"vgs":1.0,"vds":8.75,"vg":1.0,"vs":0.0,"vd":8.75,"status":"SATURATED","region":"SATURATION"}),
    ("EE05", "dmosfet", "self", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"rs_kohm":1},
     {"idq":2.0,"vgs":-2.0,"vds":9.0,"vg":0.0,"vs":2.0,"vd":11.0,"status":"SATURATED","region":"SATURATION"}),
    ("EE06", "dmosfet", "divider", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":0.5,"rs_kohm":0.2,"r1_kohm":400,"r2_kohm":100},
     {"idq":11.266028275955177,"vgs":0.7467943448089644,"vds":7.113780206831375,"vg":3.0,"vs":2.2532056551910356,"vd":9.36698586202241,"status":"SATURATED","region":"SATURATION"}),
    ("EE07", "emosfet", "fixed", {"vt_v":2,"k_ma_v2":1,"vdd_v":15,"rd_kohm":2,"vg_v":4},
     {"idq":4.0,"vgs":4.0,"vds":7.0,"vg":4.0,"vs":0.0,"vd":7.0,"status":"SATURATED","region":"SATURATION"}),
    ("EE08", "emosfet", "divider", {"vt_v":2,"k_ma_v2":0.5,"vdd_v":15,"rd_kohm":2,"rs_kohm":0.5,"r1_kohm":200,"r2_kohm":100},
     {"idq":2.0,"vgs":4.0,"vds":10.0,"vg":5.0,"vs":1.0,"vd":11.0,"status":"SATURATED","region":"SATURATION"}),
    ("EE09", "emosfet", "feedback", {"vt_v":2,"k_ma_v2":1,"vdd_v":12,"rd_kohm":2},
     {"idq":4.0,"vgs":4.0,"vds":4.0,"vg":4.0,"vs":0.0,"vd":4.0,"status":"SATURATED","region":"SATURATION"}),
]

EXPECTED_PAIRS = {("jfet","fixed"),("jfet","self"),("jfet","divider"),
                   ("dmosfet","fixed"),("dmosfet","self"),("dmosfet","divider"),
                   ("emosfet","fixed"),("emosfet","divider"),("emosfet","feedback")}


class TestEE01toEE09(unittest.TestCase):
    def test_allowed_pairs(self):
        self.assertEqual(set(ALLOWED_PAIRS), EXPECTED_PAIRS)

    def test_reference_cases(self):
        for tag, dev, bias, params, exp in CASES:
            with self.subTest(tag=tag):
                r = analyze(dev, bias, params)
                self.assertAlmostEqual(r["idq_ma"], exp["idq"], delta=1e-4, msg=tag)
                self.assertAlmostEqual(r["vgsq_v"], exp["vgs"], delta=1e-4, msg=tag)
                self.assertAlmostEqual(r["vdsq_v"], exp["vds"], delta=1e-4, msg=tag)
                self.assertAlmostEqual(r["vg_v"], exp["vg"], delta=1e-6, msg=tag)
                self.assertAlmostEqual(r["vs_v"], exp["vs"], delta=1e-4, msg=tag)
                self.assertAlmostEqual(r["vd_v"], exp["vd"], delta=1e-4, msg=tag)
                self.assertEqual(r["status"], exp["status"], msg=tag)
                self.assertEqual(r["region"], exp["region"], msg=tag)
                self.assertTrue(r["model_valid"], msg=tag)
                self.assertEqual(r["device_id"], dev, msg=tag)
                self.assertEqual(r["bias_id"], bias, msg=tag)
                # residuals should be ~0 for these reference cases
                self.assertLess(r["residuals"]["max_abs"], 1e-6, msg=tag)


class TestCutoff(unittest.TestCase):
    def test_emosfet_fixed_below_threshold(self):
        r = analyze("emosfet", "fixed", {"vt_v":2,"k_ma_v2":1,"vdd_v":15,"rd_kohm":2,"vg_v":1})
        self.assertEqual(r["status"], "CUTOFF")
        self.assertEqual(r["idq_ma"], 0.0)
        self.assertEqual(r["region"], "CUTOFF")
        self.assertTrue(r["model_valid"])

    def test_dmosfet_fixed_below_vp(self):
        r = analyze("dmosfet", "fixed", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"vg_v":-5})
        self.assertEqual(r["status"], "CUTOFF")
        self.assertEqual(r["idq_ma"], 0.0)

    def test_jfet_fixed_vgs_positive_rejected(self):
        with self.assertRaises(ValidationError):
            analyze("jfet", "fixed", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"vg_v":1})


class TestOutOfSaturation(unittest.TestCase):
    def test_ee02_low_vdd(self):
        r = analyze("jfet", "self", {"idss_ma":8,"vp_v":-4,"vdd_v":6,"rd_kohm":2,"rs_kohm":1})
        self.assertFalse(r["model_valid"])
        self.assertNotEqual(r["status"], "SATURATED")
        self.assertIn(r["status"], ("OUT_OF_SATURATION",))
        self.assertIn(r["region"], ("TRIODE", "INVALID"))


class TestInvalidInputs(unittest.TestCase):
    def assertInvalid(self, fn):
        with self.assertRaises(ValidationError):
            fn()

    def test_nan_idss(self):
        self.assertInvalid(lambda: analyze("jfet", "self", {"idss_ma":float('nan'),"vp_v":-4,"vdd_v":15,"rd_kohm":2,"rs_kohm":1}))

    def test_bool_idss(self):
        self.assertInvalid(lambda: analyze("jfet", "self", {"idss_ma":True,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"rs_kohm":1}))

    def test_missing_rs(self):
        self.assertInvalid(lambda: analyze("jfet", "self", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2}))

    def test_extra_param(self):
        self.assertInvalid(lambda: analyze("jfet", "self", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"rs_kohm":1,"r1_kohm":400}))

    def test_unsupported_pair(self):
        self.assertInvalid(lambda: analyze("jfet", "feedback", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2}))

    def test_unknown_device(self):
        self.assertInvalid(lambda: analyze("mosfet", "fixed", {"idss_ma":8,"vp_v":-4,"vdd_v":15,"rd_kohm":2,"vg_v":-2}))

    def test_invalid_vdd(self):
        self.assertInvalid(lambda: analyze("jfet", "self", {"idss_ma":8,"vp_v":-4,"vdd_v":0,"rd_kohm":2,"rs_kohm":1}))


if __name__ == '__main__':
    unittest.main()
