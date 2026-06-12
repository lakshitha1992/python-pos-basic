<div align="center">
  <img src="banner.png" alt="Village POS Banner" width="100%" />

  # 🏪 Village Shop POS

  **A lightweight, powerful, and offline-first Point of Sale dashboard built entirely in Python.**

  [![Python](https://img.shields.io/badge/Python-3.x-blue.svg?style=for-the-badge&logo=python)](https://www.python.org/)
  [![SQLite](https://img.shields.io/badge/SQLite-Database-003B57.svg?style=for-the-badge&logo=sqlite)](https://www.sqlite.org/)
  [![Tkinter](https://img.shields.io/badge/GUI-Tkinter-brightgreen.svg?style=for-the-badge)]()
  [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

  <p align="center">
    <a href="#sparkles-features">Features</a> •
    <a href="#rocket-quick-start">Quick Start</a> •
    <a href="#framed_picture-screenshots">Screenshots</a> •
    <a href="#keyboard-keyboard-shortcuts">Shortcuts</a>
  </p>
</div>

---

## :sparkles: Features

Village Shop POS is designed from the ground up to be simple, fast, and entirely standalone. No internet connection, cloud subscriptions, or heavy frameworks required.

- 📊 **Real-time Dashboard:** Instantly view your total products, today's revenue, and critical low-stock alerts.
- 🛒 **Lightning Fast Checkout:** Type or scan a barcode to instantly add products to the cart.
- 🖨️ **XML Receipt Generation:** Automatically computes sub-totals, applies custom item discounts, and spits out clean, structured XML receipts.
- 📦 **Smart Inventory:** Easily add items manually or scan barcodes to auto-assign IDs. Set custom product discounts on the fly!
- 🌍 **Dynamic Currency:** Easily change your shop's currency symbol (`$`, `€`, `₹`, `£`) globally via the Settings panel.
- ⚠️ **Master Reset System:** A secure, password-protected database wipe system for a fresh start.

---

## :rocket: Quick Start

This application requires **zero external libraries**. It runs purely on Python's standard library.

### 1. Clone the repository
```bash
git clone https://github.com/lakshitha1992/python-pos-basic.git
cd python-pos-basic
```

### 2. Run the application
```bash
python pos_gui.py
```
> **Note:** The application will automatically create an embedded SQLite database (`shop.db`) and a `receipts/` folder on its first run.

---

## :keyboard: Keyboard Shortcuts

We've optimized the billing view for lightning-fast checkouts. Keep your hands on the keyboard!

| Shortcut | Action |
| :--- | :--- |
| **`Enter`** | Add the scanned/typed Barcode to the Cart instantly. |
| **`Numpad Enter`** | Alternative add-to-cart (perfect for physical barcode scanners). |
| **`Double Click`** | Click any item in the search grid to quickly add 1 quantity to the cart. |

---

## :gear: How it Works Under the Hood

The entire architecture is housed in a single Python script (`pos_gui.py`), leveraging **Tkinter** for the visual dashboard and **SQLite3** for persistent data storage. 

- **Offline First:** Data is saved locally to `shop.db`.
- **Relational Integrity:** Utilizes Foreign Keys linking `sales` directly to `products` to accurately track stock levels upon every checkout.
- **XML Receipts:** By utilizing `xml.etree.ElementTree`, receipts are built into structured `.xml` files, ready to be parsed by accounting software or previewed in web browsers.

---

<div align="center">
  <i>Built with ❤️ for small businesses.</i>
</div>
