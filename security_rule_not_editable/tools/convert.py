# Copyright 2021 Akretion (https://www.akretion.com).
# @author Sébastien BEAU <sebastien.beau@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).


from odoo.tools.convert import xml_import

ori_tag_record = xml_import._tag_record


def _tag_record(self, rec, extra_vals=None):
    if rec.get("model") != "ir.rule":
        return ori_tag_record(self, rec, extra_vals=extra_vals)
    # Force the rule to be loaded even when it is declared inside a
    # <data noupdate="1"/> section, and store an updatable xmlid for it.
    noupdate = self._noupdate
    self._noupdate = [False]
    try:
        return ori_tag_record(self, rec, extra_vals=extra_vals)
    finally:
        self._noupdate = noupdate


xml_import._tag_record = _tag_record
