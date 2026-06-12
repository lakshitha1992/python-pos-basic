import sqlite3
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import os
import time

DB_NAME = 'shop.db'
RECEIPT_DIR = 'receipts'

class POSDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Village Shop POS Dashboard")
        self.root.geometry("1050x700")
        
        self.cart = []
        
        if not os.path.exists(RECEIPT_DIR):
            os.makedirs(RECEIPT_DIR)
            
        self.init_db()
        self.load_settings()
        
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass
            
        self.bg_color = "#f4f6f9"
        self.sidebar_bg = "#343a40"
        self.sidebar_fg = "#ffffff"
        
        self.root.configure(bg=self.bg_color)
        
        # --- Sidebar ---
        self.sidebar_frame = tk.Frame(self.root, bg=self.sidebar_bg, width=200)
        self.sidebar_frame.pack(side="left", fill="y")
        self.sidebar_frame.pack_propagate(False)
        
        self.lbl_shop_title = tk.Label(self.sidebar_frame, text=f"🏪 {self.settings.get('shop_name', 'POS')}", 
                                       font=("Helvetica", 14, "bold"), bg=self.sidebar_bg, fg=self.sidebar_fg)
        self.lbl_shop_title.pack(pady=20)
                 
        # --- Main Content Area ---
        self.main_frame = tk.Frame(self.root, bg=self.bg_color)
        self.main_frame.pack(side="right", fill="both", expand=True)
        
        self.views = {}
        for view_name in ['dashboard', 'billing', 'inventory', 'sales', 'settings']:
            frame = tk.Frame(self.main_frame, bg=self.bg_color)
            self.views[view_name] = frame
            
        self.setup_sidebar()
        self.setup_dashboard_view()
        self.setup_billing_view()
        self.setup_inventory_view()
        self.setup_sales_view()
        self.setup_settings_view()
        
        self.show_view('dashboard')

    def init_db(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        cursor.execute('''CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, price REAL NOT NULL, stock INTEGER NOT NULL)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT, product_id TEXT NOT NULL, quantity INTEGER NOT NULL, 
            total_price REAL NOT NULL, sale_date TEXT NOT NULL, FOREIGN KEY (product_id) REFERENCES products(id))''')
            
        try:
            cursor.execute("ALTER TABLE products ADD COLUMN discount REAL DEFAULT 0.0")
        except sqlite3.OperationalError:
            pass
            
        cursor.execute('''CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL)''')
            
        defaults = [
            ('currency_symbol', '$'),
            ('shop_name', 'Village Shop'),
            ('receipt_footer', 'Thank you for shopping!'),
            ('print_enabled', 'true')
        ]
        cursor.execute("SELECT COUNT(*) FROM settings")
        if cursor.fetchone()[0] == 0:
            cursor.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", defaults)
            
        conn.commit()
        conn.close()

    def load_settings(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM settings")
        self.settings = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        self.currency = self.settings.get('currency_symbol', '$')

    def setup_sidebar(self):
        buttons = [
            ("📊 Dashboard", 'dashboard'),
            ("🛒 POS Billing", 'billing'),
            ("📦 Inventory", 'inventory'),
            ("📋 Sales History", 'sales'),
            ("⚙️ Settings", 'settings')
        ]
        
        for text, view_name in buttons:
            btn = tk.Button(self.sidebar_frame, text=text, font=("Helvetica", 12),
                            bg=self.sidebar_bg, fg=self.sidebar_fg, bd=0, anchor="w", padx=20,
                            activebackground="#495057", activeforeground="white",
                            command=lambda v=view_name: self.show_view(v))
            btn.pack(fill="x", pady=5)

    def show_view(self, view_name):
        for frame in self.views.values():
            frame.pack_forget()
        self.views[view_name].pack(fill="both", expand=True)
        
        if view_name == 'dashboard': self.refresh_dashboard()
        elif view_name == 'inventory': self.refresh_inventory()
        elif view_name == 'sales': self.refresh_sales()
        elif view_name == 'billing': 
            self.refresh_billing_products()
            self.entry_barcode.focus() 
        elif view_name == 'settings': self.refresh_settings_view()

    # --- Dashboard View ---
    def setup_dashboard_view(self):
        frame = self.views['dashboard']
        tk.Label(frame, text="Dashboard Overview", font=("Helvetica", 20, "bold"), bg=self.bg_color).pack(pady=20, padx=20, anchor='w')
        self.cards_frame = tk.Frame(frame, bg=self.bg_color)
        self.cards_frame.pack(fill="x", padx=20)
        
        self.lbl_total_products = self.create_card(self.cards_frame, "Total Products", "0", "📦", 0)
        self.lbl_total_sales = self.create_card(self.cards_frame, "Today's Revenue", f"{self.currency}0.00", "💰", 1)
        self.lbl_low_stock = self.create_card(self.cards_frame, "Low Stock Alerts", "0", "⚠️", 2)

    def create_card(self, parent, title, value, icon, col):
        card = tk.Frame(parent, bg="white", relief="ridge", bd=1, padx=20, pady=20)
        card.grid(row=0, column=col, padx=10, sticky="nsew")
        parent.columnconfigure(col, weight=1)
        
        tk.Label(card, text=icon, font=("Helvetica", 30), bg="white").pack(side="left", padx=(0, 10))
        text_frame = tk.Frame(card, bg="white")
        text_frame.pack(side="left", fill="both", expand=True)
        tk.Label(text_frame, text=title, font=("Helvetica", 10), fg="gray", bg="white").pack(anchor="w")
        val_label = tk.Label(text_frame, text=value, font=("Helvetica", 18, "bold"), bg="white")
        val_label.pack(anchor="w")
        return val_label

    def refresh_dashboard(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM products")
        self.lbl_total_products.config(text=str(cursor.fetchone()[0]))
        cursor.execute("SELECT COUNT(*) FROM products WHERE stock < 10")
        self.lbl_low_stock.config(text=str(cursor.fetchone()[0]))
        
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        cursor.execute("SELECT SUM(total_price) FROM sales WHERE sale_date LIKE ?", (f"{today}%",))
        revenue = cursor.fetchone()[0] or 0.0
        self.lbl_total_sales.config(text=f"{self.currency}{revenue:.2f}")
        conn.close()

    # --- POS Billing View ---
    def setup_billing_view(self):
        frame = self.views['billing']
        tk.Label(frame, text="POS Billing", font=("Helvetica", 20, "bold"), bg=self.bg_color).pack(pady=10, padx=20, anchor='w')
        content = tk.Frame(frame, bg=self.bg_color)
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        left_pane = tk.Frame(content, bg=self.bg_color)
        left_pane.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        barcode_frame = tk.Frame(left_pane, bg=self.bg_color)
        barcode_frame.pack(fill="x", pady=(0, 10))
        tk.Label(barcode_frame, text="|||| Barcode Scan:", bg=self.bg_color, font=("Helvetica", 12, "bold")).pack(side="left")
        self.barcode_var = tk.StringVar()
        self.entry_barcode = tk.Entry(barcode_frame, textvariable=self.barcode_var, font=("Helvetica", 16))
        self.entry_barcode.pack(side="left", fill="x", expand=True, padx=10)
        
        self.entry_barcode.bind("<Return>", self.on_barcode_scan)
        self.entry_barcode.bind("<KP_Enter>", self.on_barcode_scan)
        
        search_frame = tk.Frame(left_pane, bg=self.bg_color)
        search_frame.pack(fill="x", pady=(0, 10))
        tk.Label(search_frame, text="🔍 Search:", bg=self.bg_color).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', self.on_search)
        tk.Entry(search_frame, textvariable=self.search_var, font=("Helvetica", 12)).pack(side="left", fill="x", expand=True, padx=10)
        
        columns = ("ID", "Name", "Price", "Stock", "Discount")
        self.billing_tree = ttk.Treeview(left_pane, columns=columns, show='headings', height=15)
        for col in columns:
            self.billing_tree.heading(col, text=col)
            self.billing_tree.column(col, width=80)
        self.billing_tree.pack(fill="both", expand=True)
        self.billing_tree.bind("<Double-1>", self.on_billing_tree_double_click)
        tk.Label(left_pane, text="* Double click an item to add 1 to cart", bg=self.bg_color, fg="gray").pack(anchor="w", pady=5)
        
        right_pane = tk.Frame(content, bg="white", relief="ridge", bd=1, width=350)
        right_pane.pack(side="right", fill="y")
        right_pane.pack_propagate(False)
        tk.Label(right_pane, text="Current Cart", font=("Helvetica", 14, "bold"), bg="white").pack(pady=10)
        
        cart_cols = ("Name", "Qty", "Price", "Total")
        self.cart_tree = ttk.Treeview(right_pane, columns=cart_cols, show='headings', height=10)
        for col in cart_cols: self.cart_tree.heading(col, text=col)
        self.cart_tree.column("Name", width=120)
        self.cart_tree.column("Qty", width=40)
        self.cart_tree.column("Price", width=60)
        self.cart_tree.column("Total", width=70)
        self.cart_tree.pack(fill="both", expand=True, padx=10)
        
        totals_frame = tk.Frame(right_pane, bg="white")
        totals_frame.pack(fill="x", padx=10, pady=10)
        self.lbl_subtotal = tk.Label(totals_frame, text="Subtotal: $0.00", font=("Helvetica", 10), bg="white")
        self.lbl_subtotal.pack(anchor="e")
        self.lbl_discount = tk.Label(totals_frame, text="Discount: -$0.00", font=("Helvetica", 10), fg="red", bg="white")
        self.lbl_discount.pack(anchor="e")
        self.lbl_grand_total = tk.Label(totals_frame, text="Total: $0.00", font=("Helvetica", 18, "bold"), fg="green", bg="white")
        self.lbl_grand_total.pack(anchor="e", pady=5)
        
        btn_frame = tk.Frame(right_pane, bg="white")
        btn_frame.pack(fill="x", padx=10, pady=10)
        tk.Button(btn_frame, text="🗑️ Clear Cart", bg="#dc3545", fg="white", bd=0, padx=10, pady=10, 
                  command=self.clear_cart).pack(side="left", expand=True, fill="x", padx=(0, 5))
        tk.Button(btn_frame, text="💵 Pay & Print", bg="#28a745", fg="white", bd=0, padx=10, pady=10, font=("Helvetica", 10, "bold"),
                  command=self.complete_checkout).pack(side="right", expand=True, fill="x", padx=(5, 0))

    def on_barcode_scan(self, event=None):
        barcode = self.barcode_var.get().strip()
        if not barcode: return
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, price, stock, discount FROM products WHERE id = ?", (barcode,))
        product = cursor.fetchone()
        conn.close()
        
        self.barcode_var.set("") 
        
        if product:
            price = float(product[2])
            stock = int(product[3])
            discount = float(product[4] if product[4] else 0.0)
            self.add_to_cart(product[0], product[1], price, stock, discount, qty=1)
        else:
            messagebox.showwarning("Not Found", f"Barcode {barcode} not found.")
            
        self.entry_barcode.focus()

    def refresh_billing_products(self, search_term=""):
        for item in self.billing_tree.get_children(): self.billing_tree.delete(item)
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        if search_term:
            query = "SELECT id, name, price, stock, discount FROM products WHERE id LIKE ? OR name LIKE ? COLLATE NOCASE"
            term = f"%{search_term}%"
            cursor.execute(query, (term, term))
        else:
            cursor.execute("SELECT id, name, price, stock, discount FROM products")
            
        for p in cursor.fetchall():
            discount_str = f"{self.currency}{p[4]:.2f}" if p[4] else f"{self.currency}0.00"
            self.billing_tree.insert("", "end", values=(p[0], p[1], f"{self.currency}{p[2]:.2f}", p[3], discount_str))
        conn.close()
        self.refresh_cart_ui() 

    def on_search(self, *args):
        self.refresh_billing_products(self.search_var.get())

    def on_billing_tree_double_click(self, event):
        selected = self.billing_tree.selection()
        if not selected: return
        item = self.billing_tree.item(selected[0])['values']
        
        price = float(str(item[2]).replace(self.currency, ''))
        discount = float(str(item[4]).replace(self.currency, ''))
        self.add_to_cart(str(item[0]), item[1], price, int(item[3]), discount, qty=1)

    def add_to_cart(self, prod_id, name, price, stock, discount, qty):
        cart_qty = sum(item['qty'] for item in self.cart if item['id'] == prod_id)
        if qty > (stock - cart_qty):
            messagebox.showerror("Stock Error", f"Not enough stock!")
            return
            
        found = False
        for item in self.cart:
            if item['id'] == prod_id:
                item['qty'] += qty
                item['gross_total'] = item['qty'] * price
                item['total_discount'] = item['qty'] * discount
                item['net_total'] = item['gross_total'] - item['total_discount']
                found = True
                break
        if not found:
            gross = price * qty
            tot_disc = discount * qty
            self.cart.append({'id': prod_id, 'name': name, 'price': price, 'qty': qty,
                              'discount': discount, 'gross_total': gross, 'total_discount': tot_disc, 'net_total': gross - tot_disc})
        self.refresh_cart_ui()

    def refresh_cart_ui(self):
        for item in self.cart_tree.get_children(): self.cart_tree.delete(item)
        subtotal, total_discount, grand_total = 0, 0, 0
        
        for item in self.cart:
            self.cart_tree.insert("", "end", values=(item['name'], item['qty'], f"{self.currency}{item['price']:.2f}", f"{self.currency}{item['net_total']:.2f}"))
            subtotal += item['gross_total']
            total_discount += item['total_discount']
            grand_total += item['net_total']
            
        self.lbl_subtotal.config(text=f"Subtotal: {self.currency}{subtotal:.2f}")
        self.lbl_discount.config(text=f"Discount: -{self.currency}{total_discount:.2f}")
        self.lbl_grand_total.config(text=f"Total: {self.currency}{grand_total:.2f}")

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart_ui()
        self.entry_barcode.focus()

    def generate_receipt(self, sale_date, subtotal, discount, total):
        import xml.etree.ElementTree as ET
        from xml.dom import minidom
        
        root = ET.Element("Receipt")
        
        ET.SubElement(root, "ShopName").text = self.settings.get('shop_name', 'Village Shop')
        ET.SubElement(root, "Date").text = sale_date
        
        items_el = ET.SubElement(root, "Items")
        for item in self.cart:
            item_el = ET.SubElement(items_el, "Item")
            ET.SubElement(item_el, "Name").text = item['name']
            ET.SubElement(item_el, "Quantity").text = str(item['qty'])
            ET.SubElement(item_el, "UnitPrice").text = f"{self.currency}{item['price']:.2f}"
            ET.SubElement(item_el, "NetTotal").text = f"{self.currency}{item['net_total']:.2f}"
            
        totals_el = ET.SubElement(root, "Totals")
        ET.SubElement(totals_el, "Subtotal").text = f"{self.currency}{subtotal:.2f}"
        ET.SubElement(totals_el, "Discount").text = f"{self.currency}{discount:.2f}"
        ET.SubElement(totals_el, "GrandTotal").text = f"{self.currency}{total:.2f}"
        
        ET.SubElement(root, "Footer").text = self.settings.get('receipt_footer', 'Thank you!')
        
        xmlstr = minidom.parseString(ET.tostring(root)).toprettyxml(indent="    ")
        
        filename = f"receipt_{int(time.time())}.xml"
        filepath = os.path.join(RECEIPT_DIR, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(xmlstr)
            
        return filepath

    def complete_checkout(self):
        if not self.cart: return
        if not messagebox.askyesno("Confirm", "Complete checkout process?"): return
            
        sale_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        subtotal, total_discount, grand_total = 0, 0, 0
        try:
            for item in self.cart:
                cursor.execute('INSERT INTO sales (product_id, quantity, total_price, sale_date) VALUES (?, ?, ?, ?)',
                               (item['id'], item['qty'], item['net_total'], sale_date))
                cursor.execute('UPDATE products SET stock = stock - ? WHERE id = ?', (item['qty'], item['id']))
                subtotal += item['gross_total']
                total_discount += item['total_discount']
                grand_total += item['net_total']
                
            conn.commit()
            
            if self.settings.get('print_enabled') == 'true':
                receipt_path = self.generate_receipt(sale_date, subtotal, total_discount, grand_total)
                try:
                    os.startfile(os.path.abspath(receipt_path)) 
                except AttributeError: 
                    os.system(f"open {receipt_path}")
                except Exception:
                    pass
                    
            messagebox.showinfo("Success", "Checkout Complete! 🎉")
            self.clear_cart()
            self.refresh_billing_products(self.search_var.get())
        except Exception as e:
            conn.rollback()
            messagebox.showerror("Database Error", str(e))
        finally:
            conn.close()

    # --- Inventory Management View ---
    def setup_inventory_view(self):
        frame = self.views['inventory']
        tk.Label(frame, text="Inventory Management", font=("Helvetica", 20, "bold"), bg=self.bg_color).pack(pady=10, padx=20, anchor='w')
        
        form_frame = tk.Frame(frame, bg="white", relief="ridge", bd=1)
        form_frame.pack(fill="x", padx=20, pady=10)
        
        self.inv_vars = {}
        
        tk.Label(form_frame, text="Product ID/Barcode:", bg="white").grid(row=0, column=0, padx=10, pady=10, sticky='e')
        self.inv_vars["inv_id"] = tk.StringVar()
        entry_id = tk.Entry(form_frame, textvariable=self.inv_vars["inv_id"])
        entry_id.grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(form_frame, text="Product Name:", bg="white").grid(row=0, column=2, padx=10, pady=10, sticky='e')
        self.inv_vars["inv_name"] = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.inv_vars["inv_name"]).grid(row=0, column=3, padx=10, pady=10)
        
        tk.Label(form_frame, text="Price:", bg="white").grid(row=1, column=0, padx=10, pady=10, sticky='e')
        self.inv_vars["inv_price"] = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.inv_vars["inv_price"]).grid(row=1, column=1, padx=10, pady=10)
        
        tk.Label(form_frame, text="Stock Qty:", bg="white").grid(row=1, column=2, padx=10, pady=10, sticky='e')
        self.inv_vars["inv_stock"] = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.inv_vars["inv_stock"]).grid(row=1, column=3, padx=10, pady=10)
        
        tk.Label(form_frame, text="Discount:", bg="white").grid(row=2, column=0, padx=10, pady=10, sticky='e')
        self.inv_vars["inv_disc"] = tk.StringVar()
        self.inv_vars["inv_disc"].set("0.0")
        tk.Entry(form_frame, textvariable=self.inv_vars["inv_disc"]).grid(row=2, column=1, padx=10, pady=10)
            
        btn_frame = tk.Frame(form_frame, bg="white")
        btn_frame.grid(row=2, column=2, columnspan=2, pady=10)
        tk.Button(btn_frame, text="Clear (New Item)", command=self.clear_inv_form, bg="#6c757d", fg="white", bd=0, padx=15).pack(side="left", padx=5)
        tk.Button(btn_frame, text="💾 Save Item", command=self.save_product, bg="#007bff", fg="white", bd=0, padx=15).pack(side="left")

        columns = ("ID", "Name", "Price", "Stock", "Discount")
        self.inv_tree = ttk.Treeview(frame, columns=columns, show='headings')
        for col in columns: self.inv_tree.heading(col, text=col)
        self.inv_tree.pack(fill="both", expand=True, padx=20, pady=10)
        self.inv_tree.bind('<<TreeviewSelect>>', self.on_inv_select)

    def clear_inv_form(self):
        for var in self.inv_vars.values(): var.set("")
        self.inv_vars["inv_disc"].set("0.0")
        
    def refresh_inventory(self):
        for item in self.inv_tree.get_children(): self.inv_tree.delete(item)
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, price, stock, discount FROM products")
        for p in cursor.fetchall():
            self.inv_tree.insert("", "end", values=(p[0], p[1], f"{self.currency}{p[2]:.2f}", p[3], f"{self.currency}{p[4]:.2f}" if p[4] else f"{self.currency}0.00"))
        conn.close()

    def on_inv_select(self, event):
        selected = self.inv_tree.selection()
        if not selected: return
        item = self.inv_tree.item(selected[0])['values']
        
        self.inv_vars["inv_id"].set(item[0])
        self.inv_vars["inv_name"].set(item[1])
        self.inv_vars["inv_price"].set(str(item[2]).replace(self.currency, ''))
        self.inv_vars["inv_stock"].set(item[3])
        self.inv_vars["inv_disc"].set(str(item[4]).replace(self.currency, ''))

    def generate_product_id(self, cursor):
        cursor.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        while True:
            count += 1
            new_id = f"PRD-{count:04d}"
            cursor.execute("SELECT id FROM products WHERE id=?", (new_id,))
            if not cursor.fetchone():
                return new_id

    def save_product(self):
        try:
            prod_id = self.inv_vars["inv_id"].get().strip()
            name = self.inv_vars["inv_name"].get().strip()
            price = float(self.inv_vars["inv_price"].get())
            stock = int(self.inv_vars["inv_stock"].get())
            discount = float(self.inv_vars["inv_disc"].get().strip() or "0.0")
            if not name: raise ValueError("Name is required.")
        except Exception:
            messagebox.showerror("Error", "Check inputs. Numbers required for Price, Stock, Discount.")
            return
            
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        if prod_id:
            cursor.execute("SELECT id FROM products WHERE id=?", (prod_id,))
            if cursor.fetchone():
                cursor.execute("UPDATE products SET name=?, price=?, stock=?, discount=? WHERE id=?", 
                               (name, price, stock, discount, prod_id))
                msg = "Product Updated!"
            else:
                cursor.execute("INSERT INTO products (id, name, price, stock, discount) VALUES (?, ?, ?, ?, ?)",
                               (prod_id, name, price, stock, discount))
                msg = f"Added Product with Custom Barcode: {prod_id}"
        else:
            prod_id = self.generate_product_id(cursor)
            cursor.execute("INSERT INTO products (id, name, price, stock, discount) VALUES (?, ?, ?, ?, ?)",
                           (prod_id, name, price, stock, discount))
            msg = f"Added! New Auto ID: {prod_id}"
            
        conn.commit()
        conn.close()
        
        self.refresh_inventory()
        self.clear_inv_form()
        messagebox.showinfo("Success", msg)

    # --- Sales History View ---
    def setup_sales_view(self):
        frame = self.views['sales']
        tk.Label(frame, text="Sales History", font=("Helvetica", 20, "bold"), bg=self.bg_color).pack(pady=10, padx=20, anchor='w')
        self.sales_tree = ttk.Treeview(frame, columns=("ID", "Product", "Qty", "Total", "Date"), show='headings')
        for col in self.sales_tree["columns"]: self.sales_tree.heading(col, text=col)
        self.sales_tree.pack(fill="both", expand=True, padx=20, pady=10)

    def refresh_sales(self):
        for item in self.sales_tree.get_children(): self.sales_tree.delete(item)
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('''SELECT s.id, p.name, s.quantity, s.total_price, s.sale_date FROM sales s JOIN products p ON s.product_id = p.id ORDER BY s.sale_date DESC''')
        for s in cursor.fetchall():
            self.sales_tree.insert("", "end", values=(s[0], s[1], s[2], f"{self.currency}{s[3]:.2f}", s[4]))
        conn.close()

    # --- Settings View ---
    def setup_settings_view(self):
        frame = self.views['settings']
        tk.Label(frame, text="Settings & Print Setup", font=("Helvetica", 20, "bold"), bg=self.bg_color).pack(pady=10, padx=20, anchor='w')
        
        form_frame = tk.Frame(frame, bg="white", relief="ridge", bd=1)
        form_frame.pack(fill="x", padx=20, pady=10)
        
        self.set_vars = {}
        
        tk.Label(form_frame, text="Shop Name:", bg="white").grid(row=0, column=0, padx=10, pady=10, sticky='e')
        self.set_vars['shop_name'] = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.set_vars['shop_name'], width=30).grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(form_frame, text="Currency Symbol:", bg="white").grid(row=1, column=0, padx=10, pady=10, sticky='e')
        self.set_vars['currency_symbol'] = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.set_vars['currency_symbol'], width=10).grid(row=1, column=1, padx=10, pady=10, sticky='w')
        
        tk.Label(form_frame, text="Receipt Footer Text:", bg="white").grid(row=2, column=0, padx=10, pady=10, sticky='e')
        self.set_vars['receipt_footer'] = tk.StringVar()
        tk.Entry(form_frame, textvariable=self.set_vars['receipt_footer'], width=40).grid(row=2, column=1, padx=10, pady=10)
        
        tk.Label(form_frame, text="Enable Printing:", bg="white").grid(row=3, column=0, padx=10, pady=10, sticky='e')
        self.set_vars['print_enabled'] = tk.StringVar()
        ttk.Combobox(form_frame, textvariable=self.set_vars['print_enabled'], values=["true", "false"], state="readonly", width=8).grid(row=3, column=1, padx=10, pady=10, sticky='w')
        
        tk.Button(form_frame, text="💾 Save Settings", command=self.save_settings, bg="#007bff", fg="white", bd=0, padx=15).grid(row=4, column=1, pady=20, sticky='w')

        # Master Reset Zone
        reset_frame = tk.Frame(frame, bg="#f8d7da", relief="ridge", bd=1)
        reset_frame.pack(fill="x", padx=20, pady=20)
        tk.Label(reset_frame, text="Danger Zone", bg="#f8d7da", fg="#721c24", font=("Helvetica", 14, "bold")).pack(pady=(10, 0))
        tk.Button(reset_frame, text="⚠️ Master Reset System", command=self.master_reset, bg="#dc3545", fg="white", bd=0, padx=15, pady=10).pack(pady=10)

    def refresh_settings_view(self):
        self.load_settings()
        for key, var in self.set_vars.items():
            var.set(self.settings.get(key, ""))

    def save_settings(self):
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        for key, var in self.set_vars.items():
            cursor.execute("UPDATE settings SET value=? WHERE key=?", (var.get().strip(), key))
            if cursor.rowcount == 0:
                cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, var.get().strip()))
        conn.commit()
        conn.close()
        
        self.load_settings()
        self.lbl_shop_title.config(text=f"🏪 {self.settings.get('shop_name', 'POS')}")
        messagebox.showinfo("Success", "Settings saved successfully!")

    def master_reset(self):
        pwd = simpledialog.askstring("Master Reset", "Enter Master Password:", show='*')
        if pwd == 'admin':
            confirm = messagebox.askyesno("WARNING", "This will permanently delete ALL products and sales data. Are you sure you want to proceed?")
            if confirm:
                try:
                    conn = sqlite3.connect(DB_NAME)
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM sales")
                    cursor.execute("DELETE FROM products")
                    cursor.execute("DELETE FROM settings")
                    
                    # Reset sqlite_sequence to reset AUTOINCREMENT IDs
                    cursor.execute("DELETE FROM sqlite_sequence WHERE name='sales'")
                    
                    conn.commit()
                    conn.close()
                    
                    # Re-initialize empty state
                    self.init_db()
                    self.load_settings()
                    
                    # Refresh entire UI
                    self.refresh_dashboard()
                    self.refresh_inventory()
                    self.refresh_sales()
                    self.refresh_billing_products()
                    self.refresh_settings_view()
                    
                    messagebox.showinfo("Reset Complete", "All data has been destroyed and system is fully reset.")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to reset: {str(e)}")
        elif pwd is not None:
            messagebox.showerror("Access Denied", "Incorrect Password.")


if __name__ == "__main__":
    root = tk.Tk()
    app = POSDashboard(root)
    root.mainloop()
