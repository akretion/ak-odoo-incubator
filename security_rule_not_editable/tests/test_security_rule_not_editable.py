# Copyright 2021 Akretion (https://www.akretion.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import os
import tempfile
from unittest.mock import patch

from lxml import etree

from odoo.exceptions import UserError
from odoo.modules import migration
from odoo.tests import TransactionCase, tagged
from odoo.tools.convert import xml_import

from ..models import ir_rule as ir_rule_model
from ..tools.migration import is_migration_running

MODULE = "security_rule_not_editable"

# A rule is usually declared inside a <data noupdate="1"/> section, and the
# domain matches every partner so that it does not filter anything.
RULE_XML = """<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <data noupdate="1">
        <record id="{xml_id}" model="ir.rule">
            <field name="name">Test rule</field>
            <field name="model_id" ref="base.model_res_partner"/>
            <field name="domain_force">{domain}</field>
        </record>
    </data>
</odoo>
"""

# The smallest migration script accepted by odoo.modules.migration.
MIGRATION_SCRIPT = """from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {{}})
    env["ir.rule"].browse({rule_id}).domain_force = "[('id', '>', 3)]"
"""


@tagged("post_install", "-at_install")
class TestSecurityRuleNotEditable(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.partner_model = cls.env["ir.model"]._get("res.partner")
        cls.rule = (
            cls.env["ir.rule"]
            .with_context(install_mode=True)
            .create(
                {
                    "name": "Rule created from code",
                    "model_id": cls.partner_model.id,
                    "domain_force": "[('id', '>', 0)]",
                }
            )
            # drop the install mode so that the tests face a regular call
            .with_env(cls.env)
        )

    def _import_rule(self, xml_id, domain, mode):
        parser = xml_import(self.env, MODULE, None, mode=mode)
        parser.parse(
            etree.fromstring(RULE_XML.format(xml_id=xml_id, domain=domain).encode())
        )
        return self.env["ir.rule"].browse(parser.idref[xml_id])

    def test_create_forbidden(self):
        """Even the system user can not create a rule outside of the code."""
        self.assertTrue(self.registry.ready)
        with self.assertRaises(UserError):
            self.env["ir.rule"].create(
                {
                    "name": "Rule created from the user interface",
                    "model_id": self.partner_model.id,
                    "domain_force": "[('id', '>', 0)]",
                }
            )

    def test_write_forbidden(self):
        """Even the system user can not modify a rule outside of the code."""
        self.assertTrue(self.registry.ready)
        with self.assertRaises(UserError):
            self.rule.write({"domain_force": "[('id', '>', 1)]"})
        self.assertEqual(self.rule.domain_force, "[('id', '>', 0)]")

    def test_write_allowed_in_install_mode(self):
        self.rule.with_context(install_mode=True).write(
            {"domain_force": "[('id', '>', 1)]"}
        )
        self.assertEqual(self.rule.domain_force, "[('id', '>', 1)]")

    def test_write_allowed_while_a_migration_script_runs(self):
        """Odoo runs the migrations through odoo.modules.migration.exec_script."""
        self.assertFalse(is_migration_running())
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as script:
            script.write(MIGRATION_SCRIPT.format(rule_id=self.rule.id))
        try:
            migration.exec_script(
                self.env.cr, "18.0.1.0.0", script.name, MODULE, "post", "18.0.2.0.0"
            )
        finally:
            os.unlink(script.name)
        self.assertFalse(is_migration_running())
        self.rule.invalidate_recordset(["domain_force"])
        self.assertEqual(self.rule.domain_force, "[('id', '>', 3)]")

    def test_write_allowed_while_the_registry_is_loading(self):
        """Installation and uninstallation hooks run before the registry is ready."""
        ready = self.registry.ready
        self.registry.ready = False
        try:
            self.rule.write({"domain_force": "[('id', '>', 1)]"})
        finally:
            self.registry.ready = ready
        self.assertEqual(self.rule.domain_force, "[('id', '>', 1)]")

    def test_data_driven_rule_allows_active_only(self):
        """A rule declared as data driven can only have `active` written."""
        rule = self._import_rule("rule_data_driven", "[('id', '>', 0)]", mode="init")
        allowed = {f"{MODULE}.rule_data_driven": {"active"}}
        with patch.dict(ir_rule_model.DATA_DRIVEN_RULES, allowed):
            rule.write({"active": False})
            self.assertFalse(rule.active)
            with self.assertRaises(UserError):
                rule.write({"domain_force": "[('id', '>', 1)]"})
            with self.assertRaises(UserError):
                rule.write({"active": True, "domain_force": "[('id', '>', 1)]"})
        # the exception is bound to the declared xmlid
        with self.assertRaises(UserError):
            rule.write({"active": True})

    def test_write_same_active_value_allowed(self):
        """Sharing a record writes `active` on the rules, without changing it."""
        self.assertTrue(self.rule.active)
        self.rule.write({"active": True})
        with self.assertRaises(UserError):
            self.rule.write({"active": False})

    def test_xmlid_of_rule_is_updatable(self):
        """The xmlid of a rule is always reported as updatable."""
        self._import_rule("rule_declared_in_xml", "[('id', '>', 0)]", mode="init")
        imd = self.env["ir.model.data"].search(
            [("module", "=", MODULE), ("name", "=", "rule_declared_in_xml")]
        )
        self.assertFalse(imd.noupdate)
        # Simulate a rule stored as non updatable by another module
        imd.write({"noupdate": True})
        rows = self.env["ir.model.data"]._lookup_xmlids(
            [f"{MODULE}.rule_declared_in_xml"], self.env["ir.rule"]
        )
        self.assertEqual(len(rows), 1)
        self.assertFalse(rows[0][5])

    def test_rule_declared_in_noupdate_section_is_updated(self):
        """An upgrade applies the code values of a <data noupdate="1"/> rule."""
        rule = self._import_rule("rule_updated", "[('id', '>', 0)]", mode="init")
        self.assertEqual(rule.domain_force, "[('id', '>', 0)]")
        rule = self._import_rule("rule_updated", "[('id', '>', 1)]", mode="update")
        self.assertEqual(rule.domain_force, "[('id', '>', 1)]")
