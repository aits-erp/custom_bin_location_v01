import frappe
from frappe.utils import flt

def on_submit(doc, method):
    bin_location = doc.get("to_bin_location")

    if not bin_location:
        return

    for item in doc.items:
        qty = flt(item.qty)

        if doc.stock_entry_type == "Material Issue":
            qty = -qty

        warehouse = item.t_warehouse or item.s_warehouse

        create_or_update_bin(
            item.item_code,
            warehouse,
            bin_location,
            qty
        )

def on_cancel(doc, method):
    bin_location = doc.get("to_bin_location")

    if not bin_location:
        return

    for item in doc.items:
        qty = flt(item.qty)

        if doc.stock_entry_type == "Material Issue":
            qty = qty
        else:
            qty = -qty

        warehouse = item.t_warehouse or item.s_warehouse

        create_or_update_bin(
            item.item_code,
            warehouse,
            bin_location,
            qty
        )

def create_or_update_bin(item, warehouse, bin_location, qty):
    name = frappe.db.get_value(
        "Bin Stock Ledger",
        {
            "item_code": item,
            "warehouse": warehouse,
            "bin_location": bin_location
        },
        "name"
    )

    if name:
        doc = frappe.get_doc("Bin Stock Ledger", name)
        doc.actual_qty += qty
        doc.save(ignore_permissions=True)
    else:
        frappe.get_doc({
            "doctype": "Bin Stock Ledger",
            "item_code": item,
            "warehouse": warehouse,
            "bin_location": bin_location,
            "actual_qty": qty
        }).insert(ignore_permissions=True)
