#!/usr/bin/env python3
import os
import unittest

import pyotp

from backend import NeuralBlocksBackend
from mailer import MemoryMailer


POSTGRES_URL = os.environ.get("NBL_TEST_POSTGRES_URL")


@unittest.skipUnless(POSTGRES_URL, "NBL_TEST_POSTGRES_URL is not configured")
class PostgresBackendTest(unittest.TestCase):
    def setUp(self):
        import psycopg

        if os.environ.get("NBL_TEST_POSTGRES_RESET") == "1":
            with psycopg.connect(POSTGRES_URL, autocommit=True) as connection:
                connection.execute("DROP SCHEMA public CASCADE")
                connection.execute("CREATE SCHEMA public")
        self.backend = NeuralBlocksBackend(
            POSTGRES_URL,
            mailer=MemoryMailer(),
            mfa_key=os.environ.get("NBL_MFA_KEY"),
        )

    def test_postgres_registration_invitation_and_roster(self):
        registration = self.backend.register({
            "email": "postgres-admin@example.edu",
            "password": "postgres-admin-password",
            "displayName": "Postgres Admin",
            "createInstitution": True,
            "institutionName": "Postgres University",
            "institutionSlug": "postgres-university",
        })
        self.backend.verify_email({
            "token": registration["devVerificationToken"],
        })
        admin = self.backend.authenticate(registration["sessionToken"])
        mfa_setup = self.backend.setup_mfa(admin)
        enabled = self.backend.enable_mfa(admin, {
            "code": pyotp.TOTP(mfa_setup["secret"]).now(),
        })
        self.assertTrue(enabled["mfaEnabled"])
        login = self.backend.login({
            "email": "postgres-admin@example.edu",
            "password": "postgres-admin-password",
        })
        self.assertTrue(login["mfaRequired"])
        verified = self.backend.complete_mfa_login({
            "challengeToken": login["challengeToken"],
            "code": pyotp.TOTP(mfa_setup["secret"]).now(),
        })
        self.assertIn("sessionToken", verified)
        course = self.backend.create_course(admin, {
            "name": "Database Systems",
            "code": "DB401",
            "term": "2026-2",
        })
        invitation = self.backend.create_invitation(admin, {
            "email": "postgres-professor@example.edu",
            "role": "professor",
            "courseId": course["id"],
        })
        accepted = self.backend.accept_invitation({
            "token": invitation["devInvitationToken"],
            "displayName": "Postgres Professor",
            "password": "postgres-professor-password",
        })
        self.assertEqual(accepted["user"]["role"], "professor")
        self.assertEqual(len(self.backend.list_course_members(admin, course["id"])), 2)
        provider = self.backend.create_identity_provider(admin, {
            "kind": "lti",
            "name": "Postgres LMS",
            "issuer": "https://lms.postgres.test",
            "clientId": "postgres-tool",
            "authorizationEndpoint": "https://lms.postgres.test/authorize",
            "tokenEndpoint": "https://lms.postgres.test/token",
            "jwksUri": "https://lms.postgres.test/jwks",
            "privateKeyEnv": "NBL_POSTGRES_LTI_PRIVATE_KEY",
            "privateKeyKid": "postgres-key",
            "serviceTokenAuthMethod": "private_key_jwt",
            "deploymentId": "postgres-deployment",
            "defaultRole": "student",
        })
        updated = self.backend.update_identity_provider(admin, provider["id"], {
            "enabled": False,
        })
        self.assertEqual(updated["serviceTokenAuthMethod"], "private_key_jwt")
        self.assertEqual(updated["privateKeyKid"], "postgres-key")
        self.assertFalse(updated["enabled"])
        self.assertEqual(self.backend.database.engine, "postgres")


if __name__ == "__main__":
    unittest.main()
