import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("body_calc", ROOT/"scripts"/"body_calc.py")
body = importlib.util.module_from_spec(spec); spec.loader.exec_module(body)

class CalculatorTests(unittest.TestCase):
    def test_bmi(self):
        self.assertAlmostEqual(body.bmi(70,175),22.857142857,places=5)
    def test_bmr_male(self):
        self.assertAlmostEqual(body.bmr(70,175,35,"male"),1623.75,places=2)
    def test_tdee(self):
        self.assertAlmostEqual(body.tdee(70,175,35,"male",1.2),1948.5,places=0)
    def test_1rm(self):
        self.assertAlmostEqual(body.one_rm(60,8,"epley"),76,places=5)
    def test_invalid_reps(self):
        with self.assertRaises(ValueError): body.one_rm(60,20,"epley")

if __name__ == "__main__": unittest.main()
