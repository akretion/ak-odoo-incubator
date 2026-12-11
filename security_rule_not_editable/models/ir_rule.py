# Copyright 2021 Akretion (https://www.akretion.com).
# @author Sébastien BEAU <sebastien.beau@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, models
from odoo.exceptions import UserError

from ..tools.migration import is_migration_running


class IrRule(models.Model):
    _inherit = "ir.rule"

    def _ensure_editable(self):
        """A rule is only maintained by the code of the modules.

        The XML data is loaded with the ``install_mode`` context key, while a
        script of a ``migrations/`` folder builds its own environment, without
        any key: only the runner it goes through can tell it apart.
        """
        if self.env.context.get("install_mode") or is_migration_running():
            return
        raise UserError(
            _(
                "Record rules cannot be edited from the user interface, "
                "define them in your module."
            )
        )

    @api.model_create_multi
    def create(self, vals_list):
        self._ensure_editable()
        return super().create(vals_list)

    def _is_useless_write_on_active(self, vals):
        """Return True if we try to only write the field 'active' and the
        records already have the same value"""
        return set(vals.keys()) == {"active"} and set(self.mapped("active")) == {
            vals["active"]
        }

    def write(self, vals):
        if self._is_useless_write_on_active(vals):
            return True
        self._ensure_editable()
        return super().write(vals)
