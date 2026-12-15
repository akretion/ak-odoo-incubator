# Copyright 2021 Akretion (https://www.akretion.com).
# @author Sébastien BEAU <sebastien.beau@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, models
from odoo.exceptions import UserError

from ..tools.migration import is_migration_running

# Rules that Odoo toggles at runtime and the fields it may write on them.
# They are declared in the XML of the module owning them and switched on by a
# native feature: project sharing activates them when the first collaborator
# is added to a project and deactivates them when the last one is removed
# (project/models/project_collaborator.py and
# hr_timesheet/models/project_collaborator.py).
DATA_DRIVEN_RULES = {
    "project.project_task_rule_portal_project_sharing": {"active"},
    "hr_timesheet.timesheet_line_rule_portal_user": {"active"},
}


class IrRule(models.Model):
    _inherit = "ir.rule"

    def _written_by_code(self):
        """Return True when the write can only come from code.

        Three moments qualify: Odoo imports the XML data (``install_mode``),
        runs a script of a ``migrations/`` folder, or is still loading the
        registry, which is where the installation and uninstallation hooks
        execute. A user interface request always runs against a ready registry.
        """
        return (
            self.env.context.get("install_mode")
            or is_migration_running()
            or not self.env.registry.ready
        )

    def _written_by_data_driven_feature(self, vals):
        """Return True when a native feature may write these values.

        Only the rules listed in ``DATA_DRIVEN_RULES`` are concerned, and only
        on the fields declared there.
        """
        if not vals:
            return False
        for xml_ids in self._get_external_ids().values():
            allowed = set()
            for xml_id in xml_ids:
                allowed |= DATA_DRIVEN_RULES.get(xml_id, set())
            if not vals.keys() <= allowed:
                return False
        return True

    def _ensure_editable(self, vals=None):
        """A rule is only maintained by the code of the modules."""
        if self._written_by_code():
            return
        if vals is not None and self._written_by_data_driven_feature(vals):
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
        self._ensure_editable(vals)
        return super().write(vals)
