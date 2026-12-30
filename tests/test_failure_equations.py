# SPDX-License-Identifier: CC0-1.0
"""Unittest suite for failure-physics and coupled-media equations."""
from __future__ import annotations

import copy
import unittest

from rosetta_shape_core import failure_equations as fe

EXPECTED_CATEGORIES = {
    "crack_growth",
    "creep_and_damage",
    "friction_and_wear",
    "pore_freezing",
    "breakdown_growth",
    "load_sharing",
    "coupled_two_media",
}

EXPECTED_EQUATION_IDS = {
    "EQ.FAIL.GRIFFITH_ENERGY_RELEASE",
    "EQ.FAIL.PARIS_FATIGUE_CRACK_GROWTH",
    "EQ.FAIL.VOIGHT_ACCELERATING_FAILURE",
    "EQ.FAIL.NORTON_POWER_LAW_CREEP",
    "EQ.FAIL.KACHANOV_RABOTNOV_CREEP_DAMAGE",
    "EQ.FAIL.DIETERICH_RUINA_RATE_STATE_FRICTION",
    "EQ.FAIL.ARCHARD_WEAR",
    "EQ.FAIL.COUSSY_POROMECHANICAL_CRYOSUCTION",
    "EQ.FAIL.PORE_ICE_CRACKING_BALANCE",
    "EQ.FAIL.NPW_DIELECTRIC_BREAKDOWN",
    "EQ.FAIL.ELECTRO_THERMAL_BREAKDOWN_COUPLING",
    "EQ.FAIL.FIBER_BUNDLE_LOAD_SHARING",
    "EQ.COUPLED.BOULANGER_CHRYSOCHOOS_HEAT",
    "EQ.COUPLED.DEGRADATION_ENTROPY_THEOREM",
    "EQ.COUPLED.BOND_GRAPH_THERMAL_PORT_HAMILTONIAN",
    "EQ.COUPLED.CHEMICAL_AFFINITY_MOLAR_RATE",
    "EQ.COUPLED.CHEMO_MECHANICAL_COUPLING",
    "EQ.COUPLED.ELECTRO_THERMO_MECHANICAL_COUPLING",
    "EQ.COUPLED.POSITIVE_FEEDBACK_DAMAGE_LOOP",
}


class TestFailureEquationsCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = fe.load_catalog()
        cls.equations = fe.load_equations()

    def test_catalog_passes_full_validation(self) -> None:
        self.assertEqual(fe.validate_catalog(self.catalog), [])

    def test_all_expected_categories_and_equations_present(self) -> None:
        self.assertEqual(set(self.catalog["categories"]), EXPECTED_CATEGORIES)
        found_ids = {eq["id"] for eq in self.equations}
        self.assertEqual(found_ids, EXPECTED_EQUATION_IDS)
        self.assertEqual(len(self.equations), 19)

    def test_every_equation_has_required_fields_and_rate_form(self) -> None:
        rate_markers = ("/dt", "/dN", "d/dt", "d(", "nabla", "P_i =", "d^2")
        for eq in self.equations:
            with self.subTest(eq_id=eq["id"]):
                for field in fe.REQUIRED_EQUATION_FIELDS:
                    self.assertIn(field, eq)
                self.assertTrue(
                    any(m in eq["state_equation"] for m in rate_markers),
                    f"{eq['id']} state_equation does not appear to be in rate/evolution form",
                )
                self.assertGreaterEqual(len(eq["media_coupled"]), 2)
                self.assertGreaterEqual(len(eq["environment_inputs"]), 2)
                self.assertTrue(eq["primary_source"]["url"].startswith("https://"))

    def test_dimensions_and_sign_loops_pass_for_all_equations(self) -> None:
        for eq in self.equations:
            with self.subTest(eq_id=eq["id"]):
                self.assertEqual(fe.check_dimensions(eq), [])
                self.assertEqual(fe.check_sign_loops(eq), [])

    def test_dimensional_checker_catches_mismatch(self) -> None:
        archard = copy.deepcopy(fe.get_equation("EQ.FAIL.ARCHARD_WEAR", self.equations))
        self.assertIsNotNone(archard)
        # Corrupt hardness H dimension from Pa to N
        for v in archard["variables_with_SI_units"]:
            if v["symbol"] == "H":
                v["dimension"] = {"M": 1, "L": 1, "T": -2}
        errs = fe.check_dimensions(archard)
        self.assertTrue(any("dimensional mismatch" in e for e in errs))

    def test_sign_loop_checker_catches_inconsistency(self) -> None:
        creep = copy.deepcopy(fe.get_equation("EQ.FAIL.KACHANOV_RABOTNOV_CREEP_DAMAGE", self.equations))
        self.assertIsNotNone(creep)
        creep["feedback_loop"]["has_positive_feedback"] = False
        errs = fe.check_sign_loops(creep)
        self.assertTrue(any("has_positive_feedback=True" in e for e in errs))

    def test_validator_catches_missing_required_field(self) -> None:
        griffith = copy.deepcopy(fe.get_equation("EQ.FAIL.GRIFFITH_ENERGY_RELEASE", self.equations))
        del griffith["breaks_when"]
        errs = fe.validate_equation(griffith, valid_categories=EXPECTED_CATEGORIES)
        self.assertTrue(any("breaks_when" in e for e in errs))

    def test_lookups_by_mechanism_media_and_loop(self) -> None:
        crack = fe.lookup_by_mechanism("crack_growth", self.equations)
        self.assertEqual(len(crack), 3)

        thermal = fe.lookup_by_media("thermal", self.equations)
        self.assertGreaterEqual(len(thermal), 8)

        pos = fe.lookup_by_loop(positive_feedback_only=True, equations=self.equations)
        pos_ids = {eq["id"] for eq in pos}
        for must_have in (
            "EQ.FAIL.GRIFFITH_ENERGY_RELEASE",
            "EQ.FAIL.PARIS_FATIGUE_CRACK_GROWTH",
            "EQ.FAIL.VOIGHT_ACCELERATING_FAILURE",
            "EQ.FAIL.KACHANOV_RABOTNOV_CREEP_DAMAGE",
            "EQ.FAIL.NPW_DIELECTRIC_BREAKDOWN",
            "EQ.FAIL.ELECTRO_THERMAL_BREAKDOWN_COUPLING",
            "EQ.FAIL.FIBER_BUNDLE_LOAD_SHARING",
            "EQ.COUPLED.POSITIVE_FEEDBACK_DAMAGE_LOOP",
        ):
            self.assertIn(must_have, pos_ids)

    def test_environment_and_limits_reporting_is_plain_text(self) -> None:
        report = fe.report_environment_and_limits(self.equations)
        for eq_id in EXPECTED_EQUATION_IDS:
            self.assertIn(eq_id, report)
        self.assertIn("Environment inputs:", report)
        self.assertIn("Validity limits:", report)
        self.assertIn("Breaks when:", report)
        self.assertNotIn("| --- |", report)

    def test_selftest_and_cli_audit_clean(self) -> None:
        self.assertEqual(fe.selftest(), [])
        self.assertEqual(fe.main(["--selftest"]), 0)
        self.assertEqual(fe.main(["--audit"]), 0)

    def test_planted_norton_creep_flipped_sign_fails_audit(self) -> None:
        # R4 planted error 1: Norton creep balance with its sign flipped
        bad = copy.deepcopy(fe.get_equation("EQ.FAIL.NORTON_POWER_LAW_CREEP", self.equations))
        bad["power_or_entropy_balance"] = (
            "T * dS_gen/dt = -sigma * d(eps)/dt = -A * sigma^(n+1) * exp(-Q / (R * T)) >= 0"
        )
        errs = fe.validate_equation(bad, valid_categories=self.catalog["categories"])
        self.assertTrue(errs, "Planted sign flip on Norton creep balance must fail audit")

    def test_planted_archard_wear_multiplied_hardness_fails_audit(self) -> None:
        # R4 planted error 2: Archard wear with hardness multiplied instead of divided
        bad = copy.deepcopy(fe.get_equation("EQ.FAIL.ARCHARD_WEAR", self.equations))
        bad["state_equation"] = "dV_w/dt = K * F_N * V * H"
        errs = fe.validate_equation(bad, valid_categories=self.catalog["categories"])
        self.assertTrue(errs, "Planted Archard wear H multiplication must fail audit")

    def test_planted_r1_coussy_negative_entropy_and_r2_archard_bw_fail_audit(self) -> None:
        # R1 regression: negative sign on Coussy cryosuction dissipation
        bad_r1 = copy.deepcopy(fe.get_equation("EQ.FAIL.COUSSY_POROMECHANICAL_CRYOSUCTION", self.equations))
        bad_r1["power_or_entropy_balance"] = (
            "T * dS_gen/dt = -(k_perm / eta_l) * |nabla p_l|^2 >= 0"
        )
        self.assertTrue(fe.validate_equation(bad_r1, valid_categories=self.catalog["categories"]))

        # R2 regression: Archard B_w missing temperature T
        bad_r2 = copy.deepcopy(fe.get_equation("EQ.FAIL.ARCHARD_WEAR", self.equations))
        bad_r2["power_or_entropy_balance"] = (
            "T * dS_gen/dt = mu * F_N * V - gamma_s * dA_debris/dt >= 0; B_w = K / (mu * H)"
        )
        self.assertTrue(fe.validate_equation(bad_r2, valid_categories=self.catalog["categories"]))

    def test_audit_catalog_lists_checked_and_unchecked_ids(self) -> None:
        report = fe.audit_catalog(self.catalog)
        self.assertTrue(report["clean"])
        all_ids = {eq["id"] for eq in self.equations}
        state_covered = set(report["checked_state_equations"]) | {x["id"] for x in report["unchecked_state_equations"]}
        bal_covered = set(report["checked_balances"]) | {x["id"] for x in report["unchecked_balances"]}
        self.assertEqual(state_covered, all_ids)
        self.assertEqual(bal_covered, all_ids)
        self.assertIn("EQ.FAIL.ARCHARD_WEAR", report["checked_state_equations"])
        self.assertIn("EQ.FAIL.NORTON_POWER_LAW_CREEP", report["checked_balances"])


if __name__ == "__main__":
    unittest.main()
