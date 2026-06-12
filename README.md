# Inventory Manager

Inventory Manager is a desktop application for small businesses to manage products, stock levels, pricing, and low-stock risk.

Built with:
- Python
- Tkinter (desktop GUI)

## Features

- Add products with validation
- Edit selected product details and save
- Update quantity quickly
- Delete with confirmation
- Search by product name or category
- Show low-stock products
- Show all products
- Sort by clicking table column headers
- Export CSV report with inventory value per product
- Business summary dashboard
- Automatic data backup and restore

## Product Fields

- Product ID
- Product Name
- Category
- Quantity
- Price
- Low Stock Limit
- Supplier Name
- Notes

## Data Files

The app uses these files at runtime:

- `inventory_data.json` (main data)
- `inventory_data_backup.json` (backup copy)
- `inventory_report.csv` (export report)

## Run from Source

```bash
python main.py
```

If `python` is not recognized on Windows:

```bash
py main.py
```

## Desktop App (No Terminal)

The project can be packaged into an `.exe` with PyInstaller.

Example command:

```bash
uv tool run pyinstaller --noconfirm --windowed --onefile --name "InventoryManager" main.py
```

Output executable:

- `dist/InventoryManager.exe`

## Project Structure

```text
inventory-manager/
|- main.py
|- README.md
|- .gitignore
```

## Notes

- Low-stock rows are highlighted in the table.
- Use `Restore Backup` in the app to recover data from backup.
