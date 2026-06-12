import csv
import json
import os
import tkinter as tk
from tkinter import messagebox, ttk


DATA_FILE = "inventory_data.json"
BACKUP_FILE = "inventory_data_backup.json"
REPORT_FILE = "inventory_report.csv"

products = []
current_view_products = []
current_view_mode = "all"
sort_state = {"column": None, "reverse": False}


# This function loads product data from a JSON file.
def load_data():
    if not os.path.exists(DATA_FILE):
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, list):
                return data
            return []
    except json.JSONDecodeError:
        messagebox.showerror("Error", "inventory_data.json is corrupted.")
        return []


# This function saves product data to a JSON file.
def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(products, file, indent=2)

    # Keep a backup copy to reduce risk of data loss.
    with open(BACKUP_FILE, "w", encoding="utf-8") as backup_file:
        json.dump(products, backup_file, indent=2)


# This function builds a unique product ID suggestion.
def get_next_product_id():
    max_number = 0
    for item in products:
        product_id = str(item.get("product_id", "")).strip()
        if product_id.startswith("P") and product_id[1:].isdigit():
            value = int(product_id[1:])
            if value > max_number:
                max_number = value
    return f"P{max_number + 1:04d}"


# This function validates form values and returns a normalized product dict.
def validate_product_inputs(check_unique_id=True):
    product_id = entry_product_id.get().strip()
    product_name = entry_product_name.get().strip()
    category = combo_category.get().strip()
    quantity_text = entry_quantity.get().strip()
    price_text = entry_price.get().strip()
    low_stock_text = entry_low_stock_limit.get().strip()
    supplier_name = entry_supplier_name.get().strip()
    notes = entry_notes.get().strip()

    if not product_id:
        messagebox.showerror("Validation Error", "Product ID cannot be empty.")
        return None

    if not product_name:
        messagebox.showerror("Validation Error", "Product name cannot be empty.")
        return None

    if check_unique_id and any(item["product_id"] == product_id for item in products):
        messagebox.showerror("Validation Error", "Product ID should be unique.")
        return None

    try:
        quantity = int(quantity_text)
        if quantity < 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Validation Error", "Quantity must be a non-negative number.")
        return None

    try:
        price = float(price_text)
        if price < 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Validation Error", "Price must be a non-negative number.")
        return None

    try:
        low_stock_limit = int(low_stock_text)
        if low_stock_limit < 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Validation Error", "Low stock limit must be a non-negative number.")
        return None

    return {
        "product_id": product_id,
        "product_name": product_name,
        "category": category,
        "quantity": quantity,
        "price": price,
        "low_stock_limit": low_stock_limit,
        "supplier_name": supplier_name,
        "notes": notes,
    }


# This function adds a new product after validation.
def add_product():
    product = validate_product_inputs(check_unique_id=True)
    if product is None:
        return

    products.append(product)
    save_data()
    refresh_current_view()
    clear_inputs()
    status_var.set(f"Added product {product['product_name']} ({product['product_id']}).")
    messagebox.showinfo("Success", "Product added successfully.")


# This function saves edited fields for the selected product.
def save_selected_product():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Error", "Please select a product from the table.")
        return

    selected_item_values = tree.item(selected[0], "values")
    original_product_id = selected_item_values[0]

    updated_product = validate_product_inputs(check_unique_id=False)
    if updated_product is None:
        return

    new_product_id = updated_product["product_id"]
    if new_product_id != original_product_id and any(
        item["product_id"] == new_product_id for item in products
    ):
        messagebox.showerror("Validation Error", "Product ID should be unique.")
        return

    for index, item in enumerate(products):
        if item["product_id"] == original_product_id:
            products[index] = updated_product
            save_data()
            refresh_current_view()
            status_var.set(
                f"Saved changes for {updated_product['product_name']} ({updated_product['product_id']})."
            )
            messagebox.showinfo("Success", "Product updated successfully.")
            return


# This function updates quantity for the selected product.
def update_quantity():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Error", "Please select a product from the table.")
        return

    new_quantity_text = entry_new_quantity.get().strip()
    try:
        new_quantity = int(new_quantity_text)
        if new_quantity < 0:
            raise ValueError
    except ValueError:
        messagebox.showerror("Validation Error", "New quantity must be a non-negative number.")
        return

    selected_item_values = tree.item(selected[0], "values")
    selected_product_id = selected_item_values[0]

    for product in products:
        if product["product_id"] == selected_product_id:
            product["quantity"] = new_quantity
            status_var.set(f"Updated quantity for {product['product_name']} to {new_quantity}.")
            break

    save_data()
    refresh_current_view()
    entry_new_quantity.delete(0, tk.END)
    messagebox.showinfo("Success", "Quantity updated successfully.")


# This function deletes the selected product after confirmation.
def delete_product():
    selected = tree.selection()
    if not selected:
        messagebox.showerror("Error", "Please select a product from the table.")
        return

    selected_item_values = tree.item(selected[0], "values")
    selected_product_id = selected_item_values[0]
    selected_product_name = selected_item_values[1]

    should_delete = messagebox.askyesno(
        "Confirm Delete",
        f"Delete product '{selected_product_name}' (ID: {selected_product_id})?",
    )
    if not should_delete:
        return

    global products
    products = [item for item in products if item["product_id"] != selected_product_id]
    save_data()
    refresh_current_view()
    clear_inputs()
    status_var.set(f"Deleted product {selected_product_name} ({selected_product_id}).")
    messagebox.showinfo("Success", "Product deleted successfully.")


# This function searches products by name or category.
def search_products():
    global current_view_mode
    current_view_mode = "search"
    query = entry_search.get().strip().lower()

    if not query:
        show_all_products()
        return

    filtered = [
        item
        for item in products
        if query in item["product_name"].lower() or query in item["category"].lower()
    ]

    update_table(filtered)
    status_var.set(f"Showing {len(filtered)} matching product(s).")


# This function displays only low-stock products.
def show_low_stock():
    global current_view_mode
    current_view_mode = "low_stock"
    low_stock_items = [
        item for item in products if item["quantity"] <= item["low_stock_limit"]
    ]
    update_table(low_stock_items)
    status_var.set(f"Showing {len(low_stock_items)} low-stock product(s).")


# This function displays all products in the table.
def show_all_products():
    global current_view_mode
    current_view_mode = "all"
    update_table(products)
    status_var.set(f"Showing all {len(products)} product(s).")


# This function refreshes the table using the currently selected view mode.
def refresh_current_view():
    if current_view_mode == "low_stock":
        show_low_stock()
    elif current_view_mode == "search":
        search_products()
    else:
        show_all_products()


# This function exports all products to a CSV inventory report.
def export_report():
    headers = [
        "product_id",
        "product_name",
        "category",
        "quantity",
        "price",
        "low_stock_limit",
        "supplier_name",
        "notes",
        "total_inventory_value",
    ]

    with open(REPORT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()

        for item in products:
            row = item.copy()
            row["total_inventory_value"] = round(item["quantity"] * item["price"], 2)
            writer.writerow(row)

    report_path = os.path.abspath(REPORT_FILE)
    status_var.set(f"Exported report: {report_path}")
    messagebox.showinfo("Success", f"Report exported to:\n{report_path}")


# This function updates the product table with a given list.
def update_table(product_list):
    global current_view_products
    current_view_products = product_list[:]

    for row in tree.get_children():
        tree.delete(row)

    for item in product_list:
        tags = ()
        if item["quantity"] <= item["low_stock_limit"]:
            tags = ("low_stock",)

        tree.insert(
            "",
            tk.END,
            values=(
                item["product_id"],
                item["product_name"],
                item["category"],
                item["quantity"],
                f"{item['price']:.2f}",
                item["low_stock_limit"],
                f"{item['quantity'] * item['price']:.2f}",
                item["supplier_name"],
                item["notes"],
            ),
            tags=tags,
        )

    update_summary()


# This function updates business summary labels.
def update_summary():
    total_products = len(products)
    total_inventory_value = sum(item["quantity"] * item["price"] for item in products)
    low_stock_count = sum(
        1 for item in products if item["quantity"] <= item["low_stock_limit"]
    )
    average_unit_price = (
        sum(item["price"] for item in products) / total_products if total_products else 0
    )
    low_stock_inventory_value = sum(
        item["quantity"] * item["price"]
        for item in products
        if item["quantity"] <= item["low_stock_limit"]
    )

    label_total_products_value.config(text=str(total_products))
    label_total_value_value.config(text=f"${total_inventory_value:,.2f}")
    label_low_stock_value.config(text=str(low_stock_count))
    label_avg_price_value.config(text=f"${average_unit_price:,.2f}")
    label_low_stock_value_total_value.config(text=f"${low_stock_inventory_value:,.2f}")


# This function clears product input fields.
def clear_inputs():
    entry_product_id.delete(0, tk.END)
    entry_product_name.delete(0, tk.END)
    combo_category.set("")
    entry_quantity.delete(0, tk.END)
    entry_price.delete(0, tk.END)
    entry_low_stock_limit.delete(0, tk.END)
    entry_supplier_name.delete(0, tk.END)
    entry_notes.delete(0, tk.END)
    entry_new_quantity.delete(0, tk.END)
    entry_product_id.insert(0, get_next_product_id())


# This function loads selected table row data into the input fields.
def on_table_select(_event=None):
    selected = tree.selection()
    if not selected:
        return

    values = tree.item(selected[0], "values")
    entry_product_id.delete(0, tk.END)
    entry_product_id.insert(0, values[0])
    entry_product_name.delete(0, tk.END)
    entry_product_name.insert(0, values[1])
    combo_category.set(values[2])
    entry_quantity.delete(0, tk.END)
    entry_quantity.insert(0, values[3])
    entry_price.delete(0, tk.END)
    entry_price.insert(0, values[4])
    entry_low_stock_limit.delete(0, tk.END)
    entry_low_stock_limit.insert(0, values[5])
    entry_supplier_name.delete(0, tk.END)
    entry_supplier_name.insert(0, values[6])
    entry_notes.delete(0, tk.END)
    entry_notes.insert(0, values[7])


# This function refreshes the app by reloading products from disk.
def reload_data_from_file():
    global products
    products = load_data()
    refresh_current_view()
    clear_inputs()
    status_var.set("Reloaded products from inventory_data.json")


# This function restores data from the backup JSON file.
def restore_backup_data():
    global products

    if not os.path.exists(BACKUP_FILE):
        messagebox.showerror("Error", "No backup file found.")
        return

    should_restore = messagebox.askyesno(
        "Confirm Restore",
        "Restore data from backup file? This will replace current data.",
    )
    if not should_restore:
        return

    try:
        with open(BACKUP_FILE, "r", encoding="utf-8") as backup_file:
            restored = json.load(backup_file)
            if not isinstance(restored, list):
                raise ValueError
    except (json.JSONDecodeError, ValueError, OSError):
        messagebox.showerror("Error", "Backup file is invalid or cannot be read.")
        return

    products = restored
    save_data()
    refresh_current_view()
    clear_inputs()
    status_var.set("Backup restored successfully.")
    messagebox.showinfo("Success", "Backup restored successfully.")


# This function sorts table rows by a selected column.
def sort_table_by_column(column_name):
    rows = list(tree.get_children())
    if not rows:
        return

    previous_column = sort_state["column"]
    previous_reverse = sort_state["reverse"]
    reverse = False if previous_column != column_name else not previous_reverse

    def sort_key(row_id):
        value = tree.set(row_id, column_name)
        if column_name in ["quantity", "low_stock_limit"]:
            try:
                return int(value)
            except ValueError:
                return 0
        if column_name in ["price", "inventory_value"]:
            try:
                return float(value)
            except ValueError:
                return 0.0
        return value.lower()

    rows.sort(key=sort_key, reverse=reverse)

    for index, row_id in enumerate(rows):
        tree.move(row_id, "", index)

    sort_state["column"] = column_name
    sort_state["reverse"] = reverse


root = tk.Tk()
root.title("Inventory Manager")
root.geometry("1260x760")
root.minsize(1100, 680)

style = ttk.Style()
if "clam" in style.theme_names():
    style.theme_use("clam")
style.configure("Treeview", rowheight=27)
style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

top_header = ttk.Frame(root, padding=(14, 10, 14, 4))
top_header.pack(fill="x")
ttk.Label(top_header, text="Inventory Manager", font=("Segoe UI", 18, "bold")).pack(side="left")
ttk.Label(top_header, text="Desktop app for product and stock control", font=("Segoe UI", 10)).pack(side="left", padx=(12, 0))

frame_inputs = ttk.LabelFrame(root, text="Product Information", padding=12)
frame_inputs.pack(fill="x", padx=12, pady=8)

ttk.Label(frame_inputs, text="Product ID").grid(row=0, column=0, padx=6, pady=6, sticky="w")
entry_product_id = ttk.Entry(frame_inputs, width=24)
entry_product_id.grid(row=0, column=1, padx=6, pady=6)

ttk.Label(frame_inputs, text="Product Name").grid(row=0, column=2, padx=6, pady=6, sticky="w")
entry_product_name = ttk.Entry(frame_inputs, width=24)
entry_product_name.grid(row=0, column=3, padx=6, pady=6)

ttk.Label(frame_inputs, text="Category").grid(row=0, column=4, padx=6, pady=6, sticky="w")
combo_category = ttk.Combobox(
    frame_inputs,
    width=22,
    values=["Electronics", "Office", "Grocery", "Clothing", "Hardware", "Other"],
)
combo_category.grid(row=0, column=5, padx=6, pady=6)

ttk.Label(frame_inputs, text="Quantity").grid(row=1, column=0, padx=6, pady=6, sticky="w")
entry_quantity = ttk.Entry(frame_inputs, width=24)
entry_quantity.grid(row=1, column=1, padx=6, pady=6)

ttk.Label(frame_inputs, text="Price").grid(row=1, column=2, padx=6, pady=6, sticky="w")
entry_price = ttk.Entry(frame_inputs, width=24)
entry_price.grid(row=1, column=3, padx=6, pady=6)

ttk.Label(frame_inputs, text="Low Stock Limit").grid(row=1, column=4, padx=6, pady=6, sticky="w")
entry_low_stock_limit = ttk.Entry(frame_inputs, width=24)
entry_low_stock_limit.grid(row=1, column=5, padx=6, pady=6)

ttk.Label(frame_inputs, text="Supplier Name").grid(row=2, column=0, padx=6, pady=6, sticky="w")
entry_supplier_name = ttk.Entry(frame_inputs, width=24)
entry_supplier_name.grid(row=2, column=1, padx=6, pady=6)

ttk.Label(frame_inputs, text="Notes").grid(row=2, column=2, padx=6, pady=6, sticky="w")
entry_notes = ttk.Entry(frame_inputs, width=56)
entry_notes.grid(row=2, column=3, columnspan=3, padx=6, pady=6, sticky="we")

frame_actions = ttk.Frame(root, padding=(12, 4, 12, 4))
frame_actions.pack(fill="x")

button_add = ttk.Button(frame_actions, text="Add Product", width=16, command=add_product)
button_add.grid(row=0, column=0, padx=4, pady=4)

button_save_selected = ttk.Button(
    frame_actions,
    text="Save Selected",
    width=16,
    command=save_selected_product,
)
button_save_selected.grid(row=0, column=1, padx=4, pady=4)

ttk.Label(frame_actions, text="New Quantity").grid(row=0, column=2, padx=4, pady=4)
entry_new_quantity = ttk.Entry(frame_actions, width=12)
entry_new_quantity.grid(row=0, column=3, padx=4, pady=4)

button_update_quantity = ttk.Button(
    frame_actions,
    text="Update Quantity",
    width=16,
    command=update_quantity,
)
button_update_quantity.grid(row=0, column=4, padx=4, pady=4)

button_delete = ttk.Button(
    frame_actions,
    text="Delete Product",
    width=16,
    command=delete_product,
)
button_delete.grid(row=0, column=5, padx=4, pady=4)

button_export = ttk.Button(
    frame_actions,
    text="Export Report",
    width=16,
    command=export_report,
)
button_export.grid(row=0, column=6, padx=4, pady=4)

button_reload = ttk.Button(
    frame_actions,
    text="Reload Data",
    width=16,
    command=reload_data_from_file,
)
button_reload.grid(row=0, column=7, padx=4, pady=4)

button_restore = ttk.Button(
    frame_actions,
    text="Restore Backup",
    width=16,
    command=restore_backup_data,
)
button_restore.grid(row=0, column=8, padx=4, pady=4)

frame_search = ttk.Frame(root, padding=(12, 4, 12, 4))
frame_search.pack(fill="x")

ttk.Label(frame_search, text="Search (name/category):").grid(row=0, column=0, padx=5, pady=5)
entry_search = ttk.Entry(frame_search, width=34)
entry_search.grid(row=0, column=1, padx=5, pady=5)

button_search = ttk.Button(frame_search, text="Search", width=14, command=search_products)
button_search.grid(row=0, column=2, padx=5, pady=5)

button_low_stock = ttk.Button(
    frame_search,
    text="Show Low Stock",
    width=14,
    command=show_low_stock,
)
button_low_stock.grid(row=0, column=3, padx=5, pady=5)

button_show_all = ttk.Button(
    frame_search,
    text="Show All",
    width=14,
    command=show_all_products,
)
button_show_all.grid(row=0, column=4, padx=5, pady=5)

button_clear = ttk.Button(
    frame_search,
    text="Clear Inputs",
    width=14,
    command=clear_inputs,
)
button_clear.grid(row=0, column=5, padx=5, pady=5)

frame_table = ttk.Frame(root, padding=(12, 6, 12, 6))
frame_table.pack(fill="both", expand=True)

columns = (
    "product_id",
    "product_name",
    "category",
    "quantity",
    "price",
    "low_stock_limit",
    "inventory_value",
    "supplier_name",
    "notes",
)

tree = ttk.Treeview(frame_table, columns=columns, show="headings")
tree.tag_configure("low_stock", background="#fff2cc")

for column in columns:
    tree.heading(
        column,
        text=column.replace("_", " ").title(),
        command=lambda col=column: sort_table_by_column(col),
    )
    if column == "notes":
        tree.column(column, width=280, anchor="w")
    elif column == "inventory_value":
        tree.column(column, width=130, anchor="center")
    elif column in ["product_name", "supplier_name", "category"]:
        tree.column(column, width=160, anchor="w")
    else:
        tree.column(column, width=115, anchor="center")

scroll_y = ttk.Scrollbar(frame_table, orient="vertical", command=tree.yview)
scroll_x = ttk.Scrollbar(frame_table, orient="horizontal", command=tree.xview)
tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

tree.grid(row=0, column=0, sticky="nsew")
scroll_y.grid(row=0, column=1, sticky="ns")
scroll_x.grid(row=1, column=0, sticky="ew")

frame_table.grid_rowconfigure(0, weight=1)
frame_table.grid_columnconfigure(0, weight=1)

tree.bind("<<TreeviewSelect>>", on_table_select)
entry_search.bind("<KeyRelease>", lambda _event: search_products())

frame_summary = ttk.LabelFrame(root, text="Business Summary", padding=10)
frame_summary.pack(fill="x", padx=12, pady=(0, 8))

ttk.Label(frame_summary, text="Total Number of Products:").grid(row=0, column=0, padx=8, pady=4, sticky="w")
label_total_products_value = ttk.Label(frame_summary, text="0", font=("Segoe UI", 10, "bold"))
label_total_products_value.grid(row=0, column=1, padx=8, pady=4, sticky="w")

ttk.Label(frame_summary, text="Total Inventory Value:").grid(row=0, column=2, padx=8, pady=4, sticky="w")
label_total_value_value = ttk.Label(frame_summary, text="$0.00", font=("Segoe UI", 10, "bold"))
label_total_value_value.grid(row=0, column=3, padx=8, pady=4, sticky="w")

ttk.Label(frame_summary, text="Low-Stock Products:").grid(row=0, column=4, padx=8, pady=4, sticky="w")
label_low_stock_value = ttk.Label(frame_summary, text="0", font=("Segoe UI", 10, "bold"))
label_low_stock_value.grid(row=0, column=5, padx=8, pady=4, sticky="w")

ttk.Label(frame_summary, text="Average Unit Price:").grid(row=1, column=0, padx=8, pady=4, sticky="w")
label_avg_price_value = ttk.Label(frame_summary, text="$0.00", font=("Segoe UI", 10, "bold"))
label_avg_price_value.grid(row=1, column=1, padx=8, pady=4, sticky="w")

ttk.Label(frame_summary, text="Low-Stock Inventory Value:").grid(row=1, column=2, padx=8, pady=4, sticky="w")
label_low_stock_value_total_value = ttk.Label(frame_summary, text="$0.00", font=("Segoe UI", 10, "bold"))
label_low_stock_value_total_value.grid(row=1, column=3, padx=8, pady=4, sticky="w")

status_var = tk.StringVar(value="Ready")
status_bar = ttk.Label(root, textvariable=status_var, anchor="w", padding=(12, 6))
status_bar.pack(fill="x")

products = load_data()
show_all_products()
clear_inputs()

root.mainloop()
