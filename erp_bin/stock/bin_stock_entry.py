import frappe
from frappe.utils import flt

# =================================================
# VALIDATION (BEFORE SUBMIT)
# =================================================
def validate_stock_entry(doc, method):

    if doc.stock_entry_type not in (
        "Material Issue",
        "Material Receipt",
        "Material Transfer",
    ):
        return

    for item in doc.items:

        if not item.item_code:
            continue

        qty = flt(item.qty)
        if qty <= 0:
            continue

        # -------------------------------------------------
        # BIN RESOLUTION (ITEM > HEADER)
        # -------------------------------------------------
        from_bin = (
            item.custom_bins_location
            or doc.custom_from_bin_location
        )

        to_bin = (
            item.custom_to_bin_location
            or doc.custom_to_bin_location
        )

        # -------------------------------------------------
        # MATERIAL ISSUE
        # -------------------------------------------------
        if doc.stock_entry_type == "Material Issue":

            if not item.s_warehouse:
                frappe.throw(f"Row {item.idx}: Source Warehouse is required")

            if not from_bin:
                frappe.throw(f"Row {item.idx}: From Bin Location is required")

            if not item.batch_no:
                frappe.throw(f"Row {item.idx}: Batch No is required")

            available = flt(
                frappe.db.get_value(
                    "Bins Stock Ledger",
                    {
                        "item_code": item.item_code,
                        "warehouse": item.s_warehouse,
                        "bin_location": from_bin,
                        "batch_no": item.batch_no,
                    },
                    "actual_qty"
                ) or 0
            )

            if qty > available:
                frappe.throw(
                    f"""
                    Row {item.idx}:<br>
                    Bin <b>{from_bin}</b><br>
                    Batch <b>{item.batch_no}</b><br>
                    Available Qty: <b>{available}</b>
                    """
                )

        # -------------------------------------------------
        # MATERIAL RECEIPT
        # -------------------------------------------------
        elif doc.stock_entry_type == "Material Receipt":

            if not item.t_warehouse:
                frappe.throw(f"Row {item.idx}: Target Warehouse is required")

            if not to_bin:
                frappe.throw(f"Row {item.idx}: To Bin Location is required")

            if not item.batch_no:
                frappe.throw(f"Row {item.idx}: Batch No is required")

        # -------------------------------------------------
        # MATERIAL TRANSFER (BIN → BIN / MAIN → BIN / BIN → MAIN)
        # -------------------------------------------------
        elif doc.stock_entry_type == "Material Transfer":

            if not item.s_warehouse or not item.t_warehouse:
                frappe.throw(f"Row {item.idx}: Source & Target Warehouse required")

            if not from_bin:
                frappe.throw(f"Row {item.idx}: From Bin Location is required")

            if not to_bin:
                frappe.throw(f"Row {item.idx}: To Bin Location is required")

            if not item.batch_no:
                frappe.throw(f"Row {item.idx}: Batch No is required")

            available = flt(
                frappe.db.get_value(
                    "Bins Stock Ledger",
                    {
                        "item_code": item.item_code,
                        "warehouse": item.s_warehouse,
                        "bin_location": from_bin,
                        "batch_no": item.batch_no,
                    },
                    "actual_qty"
                ) or 0
            )

            if qty > available:
                frappe.throw(
                    f"""
                    Row {item.idx}:<br>
                    Bin <b>{from_bin}</b><br>
                    Batch <b>{item.batch_no}</b><br>
                    Available Qty: <b>{available}</b>
                    """
                )


# =================================================
# SUBMIT / CANCEL HOOKS
# =================================================
def on_submit_stock_entry(doc, method):
    process_bin_stock(doc, cancel=False)


def on_cancel_stock_entry(doc, method):
    process_bin_stock(doc, cancel=True)


# =================================================
# CORE BIN PROCESSING
# =================================================
def process_bin_stock(doc, cancel=False):

    for item in doc.items:

        qty = flt(item.qty)
        if qty <= 0:
            continue

        if cancel:
            qty = -qty

        from_bin = (
            item.custom_bins_location
            or doc.custom_from_bin_location
        )

        to_bin = (
            item.custom_to_bin_location
            or doc.custom_to_bin_location
        )

        # -----------------------------
        # MATERIAL ISSUE
        # -----------------------------
        if doc.stock_entry_type == "Material Issue":

            update_bin_stock(
                item_code=item.item_code,
                warehouse=item.s_warehouse,
                bin_location=from_bin,
                batch_no=item.batch_no,
                qty=-qty
            )

        # -----------------------------
        # MATERIAL RECEIPT
        # -----------------------------
        elif doc.stock_entry_type == "Material Receipt":

            update_bin_stock(
                item_code=item.item_code,
                warehouse=item.t_warehouse,
                bin_location=to_bin,
                batch_no=item.batch_no,
                qty=qty
            )

        # -----------------------------
        # MATERIAL TRANSFER
        # -----------------------------
        elif doc.stock_entry_type == "Material Transfer":

            # OUT
            update_bin_stock(
                item_code=item.item_code,
                warehouse=item.s_warehouse,
                bin_location=from_bin,
                batch_no=item.batch_no,
                qty=-qty
            )

            # IN
            update_bin_stock(
                item_code=item.item_code,
                warehouse=item.t_warehouse,
                bin_location=to_bin,
                batch_no=item.batch_no,
                qty=qty
            )


# =================================================
# BIN LEDGER UPDATE (STRICT BIN + BATCH)
# =================================================
def update_bin_stock(item_code, warehouse, bin_location, batch_no, qty):

    if not all([item_code, warehouse, bin_location, batch_no]):
        return

    name = frappe.db.exists(
        "Bins Stock Ledger",
        {
            "item_code": item_code,
            "warehouse": warehouse,
            "bin_location": bin_location,
            "batch_no": batch_no
        }
    )

    if name:
        doc = frappe.get_doc("Bins Stock Ledger", name)
        doc.actual_qty = flt(doc.actual_qty) + flt(qty)
        doc.available_qty = doc.actual_qty
        doc.save(ignore_permissions=True)

    else:
        frappe.get_doc({
            "doctype": "Bins Stock Ledger",
            "item_code": item_code,
            "warehouse": warehouse,
            "bin_location": bin_location,
            "batch_no": batch_no,
            "actual_qty": qty,
            "available_qty": qty
        }).insert(ignore_permissions=True)
