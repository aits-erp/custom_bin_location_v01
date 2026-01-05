import frappe
from frappe import _

@frappe.whitelist()
def get_batches_for_bin(doctype, txt, searchfield, start, page_len, filters):
    """
    Returns batches ONLY for:
    - selected item
    - selected warehouse
    - selected bin
    """

    if isinstance(filters, str):
        filters = frappe.parse_json(filters)

    item_code = filters.get("item_code")
    warehouse = filters.get("warehouse")
    bin_location = filters.get("bin_location")

    if not item_code or not warehouse or not bin_location:
        return []

    return frappe.db.sql(
        """
        SELECT
            batch_no
        FROM `tabBins Stock Ledger`
        WHERE
            item_code = %s
            AND warehouse = %s
            AND bin_location = %s
            AND actual_qty > 0
            AND batch_no LIKE %s
        ORDER BY batch_no
        LIMIT %s OFFSET %s
        """,
        (
            item_code,
            warehouse,
            bin_location,
            f"%{txt}%",
            page_len,
            start,
        ),
    )
