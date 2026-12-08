Delivery / Invoicing Discrepancies
==================================

`Version française <README.fr.rst>`_

To prepare for the accounting close, review discrepancies between delivered
and invoiced quantities on sales orders.

This module adds the Delivery / Invoicing Discrepancies dashboard under
Sales → Reporting. It shows sales order lines and lets you force the status of
the corresponding confirmed orders when the discrepancy has been reviewed.

* Use **Force Delivery** for selected lines where the invoiced quantity
  exceeds the delivered quantity.
* Use **Force Invoicing** for selected lines where the delivered quantity
  exceeds the invoiced quantity.

Select multiple lines to close the delivery or invoicing status of several
sales orders in one operation. This module uses the OCA modules
``sale_delivery_state`` for orders invoiced but not delivered and
``sale_force_invoiced`` for orders delivered but not invoiced.
