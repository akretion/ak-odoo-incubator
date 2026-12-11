# Copyright 2021 Akretion (https://www.akretion.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from lxml import etree

from odoo.exceptions import UserError
from odoo.tests import TransactionCase
from odoo.tools.convert import xml_import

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
            # drop the install mode so that the tests face a regular user
            .with_env(cls.env)
        )

    def _import_rule(self, xml_id, domain, mode):
        parser = xml_import(self.env, MODULE, None, mode=mode)
        parser.parse(
            etree.fromstring(RULE_XML.format(xml_id=xml_id, domain=domain).encode())
        )
        return self.env["ir.rule"].browse(parser.idref[xml_id])

    def test_create_forbidden(self):
        """A rule can not be created outside of the install mode."""
        with self.assertRaises(UserError):
            self.env["ir.rule"].create(
                {
                    "name": "Rule created from the user interface",
                    "model_id": self.partner_model.id,
                    "domain_force": "[('id', '>', 0)]",
                }
            )

    def test_write_forbidden(self):
        """A rule can not be modified outside of the install mode."""
        with self.assertRaises(UserError):
            self.rule.write({"domain_force": "[('id', '>', 1)]"})
        self.assertEqual(self.rule.domain_force, "[('id', '>', 0)]")

    def test_write_allowed_in_install_mode(self):
        self.rule.with_context(install_mode=True).write(
            {"domain_force": "[('id', '>', 1)]"}
        )
        self.assertEqual(self.rule.domain_force, "[('id', '>', 1)]")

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
