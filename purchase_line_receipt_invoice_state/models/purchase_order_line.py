# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.tools.float_utils import float_compare


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    receipt_invoice_order_date = fields.Datetime(
        related="order_id.date_order",
        string="Order Date",
    )
    receipt_invoice_state = fields.Selection(
        selection=[
            ("invoiced_not_received", "Invoiced but Not Received"),
            ("received_not_invoiced", "Received but Not Invoiced"),
            ("balanced", "Balanced"),
        ],
        compute="_compute_receipt_invoice_state",
        string="Receipt / Invoicing Status",
        store=True,
    )

    @api.depends(
        "qty_received",
        "qty_invoiced",
        "order_id.force_invoiced",
        "order_id.state",
    )
    def _compute_receipt_invoice_state(self):
        for line in self:
            if not line.product_id or line.order_id.state not in ("purchase", "done"):
                line.receipt_invoice_state = False
                continue
            comparison = float_compare(
                line.qty_invoiced,
                line.qty_received,
                precision_rounding=line.product_uom.rounding,
            )
            if comparison > 0 and not line.order_id.force_invoiced:
                line.receipt_invoice_state = "invoiced_not_received"
            elif comparison < 0 and not line.order_id.force_invoiced:
                line.receipt_invoice_state = "received_not_invoiced"
            else:
                line.receipt_invoice_state = "balanced"
