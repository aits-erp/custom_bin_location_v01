import frappe

@frappe.whitelist()
def get_batches_for_bin(doctype, txt, searchfield, start, page_len, filters):
    """
    Return batches ONLY for:
    - selected item
    - selected warehouse
    - selected bin
    """

    item_code = filters.get("item_code")
    warehouse = filters.get("warehouse")
    bin_location = filters.get("bin_location")

    if not item_code or not warehouse or not bin_location:
        return []

    return frappe.db.sql(
        """
        SELECT
            bsl.batch_no
        FROM `tabBins Stock Ledger` bsl
        WHERE
            bsl.item_code = %s
            AND bsl.warehouse = %s
            AND bsl.bin_location = %s
            AND bsl.actual_qty > 0
            AND bsl.batch_no LIKE %s
        ORDER BY bsl.batch_no
        LIMIT %s OFFSET %s
        """,
        (
            item_code,
            warehouse,
            bin_location,
            f"%{txt}%",
            page_len,
            start
        )
    )
