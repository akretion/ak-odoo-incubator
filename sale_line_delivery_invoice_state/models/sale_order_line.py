# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    delivery_invoice_order_date = fields.Datetime(
        related="order_id.date_order",
        string="Order Date",
    )
    delivery_invoice_state = fields.Selection(
        selection=[
            ("invoiced_not_delivered", "Invoiced but Not Delivered"),
            ("delivered_not_invoiced", "Delivered but Not Invoiced"),
            ("balanced", "Invoiced & Delivered"),
        ],
        compute="_compute_delivery_invoice_state",
        string="Delivery / Invoicing Status",
        store=True,
    )

    @api.depends(
        "qty_delivered",
        "qty_invoiced",
        "product_id.type",
        "order_id.force_delivery_state",
        "order_id.force_invoiced",
    )
    def _compute_delivery_invoice_state(self):
        for line in self:
            if line.product_id.type == "service":
                line.delivery_invoice_state = False
                continue
            if (
                line.qty_invoiced > line.qty_delivered
                and not line.order_id.force_delivery_state
            ):
                line.delivery_invoice_state = "invoiced_not_delivered"
            elif (
                line.qty_delivered > line.qty_invoiced
                and not line.order_id.force_invoiced
            ):
                line.delivery_invoice_state = "delivered_not_invoiced"
            else:
                line.delivery_invoice_state = "balanced"

    def action_force_delivery_from_discrepancy(self):
        orders = self._orders_for_discrepancy("invoiced_not_delivered")
        orders.action_force_delivery_state()

    def action_force_invoice_from_discrepancy(self):
        orders = self._orders_for_discrepancy("delivered_not_invoiced")
        orders.write({"force_invoiced": True})

    def _orders_for_discrepancy(self, expected_state):
        if any(line.delivery_invoice_state != expected_state for line in self):
            raise UserError(
                _(
                    "Select only lines with the discrepancy corresponding to this action."
                )
            )
        orders = self.order_id
        if any(order.state not in ("sale", "done") for order in orders):
            raise UserError(_("Select only confirmed sales orders."))
        return orders
