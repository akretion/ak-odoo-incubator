# Copyright 2021 Akretion (https://www.akretion.com).
# @author Sébastien BEAU <sebastien.beau@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import threading

from odoo.modules import migration

_running = threading.local()

ori_exec_script = migration.exec_script


def is_migration_running():
    """Return True while Odoo executes a script of a ``migrations/`` folder."""
    return getattr(_running, "value", False)


def exec_script(cr, installed_version, pyfile, addon, stage, version=None):
    """Everything the migration scripts do goes through this function."""
    previous = is_migration_running()
    _running.value = True
    try:
        return ori_exec_script(cr, installed_version, pyfile, addon, stage, version)
    finally:
        _running.value = previous


migration.exec_script = exec_script
