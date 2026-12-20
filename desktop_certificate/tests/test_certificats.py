# Copyright 2024 Akretion (https://www.akretion.com).
# @author Pierrick Brun <pierrick.brun@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import datetime
from unittest.mock import MagicMock, patch

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestCertificateApi(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.contact = cls.env["res.partner"].create(
            {
                "name": "Jhon Doe",
                "email": "jhon.doe@akretion.com",
                "phone": "+336****9999",
            }
        )
        cls.address = cls.env["res.partner"].create(
            {
                "name": "Bureau",
                "city": "Villeurbanne",
                "zip": "69100",
                "country_id": cls.env.ref("base.fr").id,
            }
        )
        cls.desktop = cls.env["desktop"].create(
            {
                "address_id": cls.address.id,
                "name": "TEST",
                "certificate_partner_id": cls.contact.id,
            }
        )
        ir_config_model = cls.env["ir.config_parameter"].sudo()
        ir_config_model.set_str("mpki_api_url", "http://mpki.test/certs")
        ir_config_model.set_str("mpki_api_user", "abilis")
        ir_config_model.set_str("mpki_api_password", "TESTTESTTESTTEST")

    def _response(self, status_code=200, payload=None, text=""):
        response = MagicMock()
        response.status_code = status_code
        response.json.return_value = payload or {}
        response.text = text
        return response

    def _create_response(self, name="TEST", serial="SERIAL1"):
        return self._response(
            payload={
                "valid": True,
                "name": name,
                "serial": serial,
                "valid_until": "2035-01-01T00:00:00",
            }
        )

    def test_generate_certificate(self):
        self.assertEqual(len(self.desktop.certificate_ids), 0)
        with patch("requests.post") as post:
            post.side_effect = [
                self._create_response(),
                self._create_response(serial="SERIAL2"),
            ]
            self.desktop.generate_certificate()
            certificate1 = self.desktop.certificate_ids
            self.desktop.generate_certificate()
        self.assertEqual(post.call_count, 2)
        self.assertEqual(len(self.desktop.certificate_ids), 2)
        self.assertEqual(self.desktop.certificate_state, "3_long")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "http://mpki.test/certs")
        self.assertEqual(kwargs["auth"], ("abilis", "TESTTESTTESTTEST"))
        self.assertEqual(kwargs["json"]["location"]["country"], "FR")
        self.assertEqual(kwargs["json"]["partner"]["phone"], "+336****9999")
        self.assertEqual(kwargs["timeout"], 30)
        for cert in self.desktop.certificate_ids:
            self.assertEqual(cert.sent_to_email, "jhon.doe@akretion.com")
            self.assertEqual(cert.sent_to_phone, "+336****9999")
            self.assertEqual(cert.revoked, False)

        with patch("requests.delete") as delete:
            delete.return_value = self._response(
                payload={"serial": "SERIAL1", "valid": False}
            )
            certificate1.action_archive()
        delete.assert_called_once_with(
            "http://mpki.test/certs/SERIAL1",
            auth=("abilis", "TESTTESTTESTTEST"),
            timeout=30,
        )
        self.assertEqual(certificate1.revoked, True)
        self.assertEqual(certificate1.active, False)
        with self.assertRaises(UserError):
            certificate1.action_unarchive()
        self.assertEqual(len(self.desktop.certificate_ids), 1)

    def test_cron_send_email_certificate_expiration(self):
        self.env["desktop.certificate"].create(
            {
                "name": "Expiring certificate",
                "serial": "SERIAL3",
                "expiration_date": fields.Datetime.now() + datetime.timedelta(days=5),
                "desktop_id": self.desktop.id,
            }
        )
        messages_before = len(self.desktop.message_ids)
        self.desktop.cron_send_email_certificate_expiration()
        self.assertEqual(len(self.desktop.message_ids), messages_before + 1)
        self.assertIn("Expiring certificate", self.desktop.message_ids[0].body)
