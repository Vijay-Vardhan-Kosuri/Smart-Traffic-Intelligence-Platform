"""Unit tests for RBAC role validators, matrix summary, and profile sanitizers."""
from django.test import SimpleTestCase
from apps.accounts.validators import validate_role_slug
from apps.accounts.permissions_matrix import get_rbac_matrix_summary
from apps.accounts.sanitizers import normalize_profile_payload
from apps.accounts.tokens import compute_reset_expiry


class RBACHelperUnitTests(SimpleTestCase):
    def test_role_slug_validation(self):
        self.assertTrue(validate_role_slug("super_admin"))
        self.assertTrue(validate_role_slug("data_scientist"))
        self.assertFalse(validate_role_slug("unknown_role"))

    def test_matrix_summary_and_profile_sanitizer(self):
        summary = get_rbac_matrix_summary()
        self.assertEqual(len(summary["roles"]), 6)
        cleaned = normalize_profile_payload({"full_name": "  Arjun Rao  ", "phone": " 9999999999 "})
        self.assertEqual(cleaned["full_name"], "Arjun Rao")
        self.assertIsNotNone(compute_reset_expiry())
