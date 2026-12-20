# Copyright 2024 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import requests
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class DesktopCertificate(models.Model):
    _name = "desktop.certificate"
    _description = "Desktop Certificate"

    name = fields.Char(string="Nom")
    serial = fields.Char(string="Numéro de série")
    desktop_id = fields.Many2one(
        comodel_name="desktop",
        string="Poste",
        ondelete="cascade",
    )
    active = fields.Boolean(default=True, string="Actif")
    revoked = fields.Boolean(string="Révoqué", default=False)
    expiration_date = fields.Datetime(string="Date d'expiration")
    sent_to_email = fields.Char(string="Destinataire mail")
    sent_to_phone = fields.Char(
        string="Destinataire SMS",
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        related="desktop_id.company_id",
        store=True,
    )

    state = fields.Selection(
        selection=[
            ("obsolete", "Obsolète"),
            ("revoked", "Révoqué"),
            ("long", "> 3 mois"),
            ("medium", "< 3 mois"),
            ("short", "< 15 jours"),
        ],
        string="Etat du Certificat",
        compute="_compute_state",
        store=False,
    )

    @api.depends("revoked", "active", "expiration_date")
    def _compute_state(self):
        now = fields.Datetime.now()
        for rec in self:
            if rec.revoked or not rec.active:
                rec.state = "revoked"
            elif not rec.expiration_date or rec.expiration_date < now:
                rec.state = "obsolete"
            elif rec.expiration_date < now + relativedelta(weeks=2):
                rec.state = "short"
            elif rec.expiration_date < now + relativedelta(months=3):
                rec.state = "medium"
            else:
                rec.state = "long"

    def write(self, vals):
        if "active" in vals:
            if vals["active"]:
                raise UserError(
                    self.env._(
                        "Vous ne pouvez pas désarchiver un certificat, "
                        "veuillez en générer un nouveau."
                    )
                )
            self._revoke_valid_certificates()
        return super().write(vals)

    def _revoke_valid_certificates(self):
        now = fields.Datetime.now()
        valid_certificates = self.filtered(
            lambda certif: (
                certif.expiration_date
                and certif.expiration_date > now
                and not certif.revoked
            )
        )
        for certificate in valid_certificates:
            certificate._revoke_mpki()

    def _revoke_mpki(self):
        mpki_api = self.desktop_id._get_mpki_api()
        url = f"{mpki_api['url'].rstrip('/')}/{self.serial}"
        res = requests.delete(
            url,
            auth=(mpki_api["user"], mpki_api["password"]),
            timeout=30,
        )
        # Archive if certificate is revoked or not found (already revoked)
        if res.status_code in (requests.codes.ok, requests.codes.not_found):
            self.revoked = True
        else:
            self.desktop_id._raise_api_error(res)
