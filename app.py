import sqlite3
import datetime
import os

DB_NAME = 'shop.db'

def init_db():
    """Initialize the database and create tables if they don't exist."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create products table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    ''')
    
    # Create sales table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            sale_date TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def add_product():
    """Add a new product or update existing stock."""
    print("\n--- Add/Update Product ---")
    prod_id = input("Enter Product ID (e.g., 001): ").strip()
    if not prod_id:
        print("Product ID cannot be empty.")
        return
        
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name, price, stock FROM products WHERE id = ?", (prod_id,))
    product = cursor.fetchone()
    
    if product:
        print(f"Product found: {product[0]} (Price: ${product[1]:.2f}, Stock: {product[2]})")
        try:
            add_stock = int(input("Enter quantity to add to stock (or 0 to cancel): "))
            if add_stock > 0:
                cursor.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (add_stock, prod_id))
                conn.commit()
                print("Stock updated successfully!")
        except ValueError:
            print("Invalid quantity.")
    else:
        name = input("Enter Product Name: ").strip()
        try:
            price = float(input("Enter Price: "))
            stock = int(input("Enter Initial Stock: "))
            
            cursor.execute("INSERT INTO products (id, name, price, stock) VALUES (?, ?, ?, ?)", 
                           (prod_id, name, price, stock))
            conn.commit()
            print("New product added successfully!")
        except ValueError:
            print("Invalid price or stock amount. Must be numbers.")
            
    conn.close()

def view_inventory():
    """Display all products in the shop."""
    print("\n--- Current Inventory ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, name, price, stock FROM products")
    products = cursor.fetchall()
    
    if not products:
        print("No products in inventory yet.")
    else:
        print(f"{'ID':<10} | {'Name':<20} | {'Price':<10} | {'Stock':<10}")
        print("-" * 58)
        for prod in products:
            print(f"{prod[0]:<10} | {prod[1]:<20} | ${prod[2]:<9.2f} | {prod[3]:<10}")
            
    conn.close()

def make_sale():
    """Process a customer checkout."""
    print("\n--- New Checkout ---")
    cart = []
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    while True:
        prod_id = input("\nEnter Product ID (or 'q' to checkout): ").strip()
        if prod_id.lower() == 'q':
            break
            
        cursor.execute("SELECT name, price, stock FROM products WHERE id = ?", (prod_id,))
        product = cursor.fetchone()
        
        if not product:
            print("Product not found.")
            continue
            
        name, price, stock = product
        
        # Check current stock considering items already in cart
        cart_qty = sum(item['qty'] for item in cart if item['id'] == prod_id)
        available_stock = stock - cart_qty
        
        if available_stock <= 0:
            print(f"Sorry, {name} is out of stock!")
            continue
            
        print(f"Found: {name} - ${price:.2f} (Available: {available_stock})")
        try:
            qty = int(input("Enter quantity: "))
            if qty <= 0:
                print("Quantity must be greater than 0.")
                continue
            if qty > available_stock:
                print(f"Not enough stock! Only {available_stock} available.")
                continue
                
            cart.append({
                'id': prod_id,
                'name': name,
                'price': price,
                'qty': qty,
                'total': price * qty
            })
            print(f"Added {qty}x {name} to cart.")
        except ValueError:
            print("Invalid quantity.")

    if not cart:
        print("Cart is empty. Checkout cancelled.")
        conn.close()
        return

    # Review cart and process
    print("\n--- Cart Summary ---")
    grand_total = 0
    for item in cart:
        print(f"{item['name']} x{item['qty']} = ${item['total']:.2f}")
        grand_total += item['total']
        
    print("-" * 20)
    print(f"Total Due: ${grand_total:.2f}")
    
    confirm = input("\nComplete sale? (y/n): ").strip().lower()
    if confirm == 'y':
        sale_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for item in cart:
            # Insert into sales table
            cursor.execute('''
                INSERT INTO sales (product_id, quantity, total_price, sale_date)
                VALUES (?, ?, ?, ?)
            ''', (item['id'], item['qty'], item['total'], sale_date))
            
            # Deduct from products stock
            cursor.execute('''
                UPDATE products SET stock = stock - ? WHERE id = ?
            ''', (item['qty'], item['id']))
            
        conn.commit()
        print("\nSale completed successfully!")
    else:
        print("\nSale cancelled.")
        
    conn.close()

def view_sales():
    """Display sales history."""
    print("\n--- Sales History ---")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT s.id, p.name, s.quantity, s.total_price, s.sale_date 
        FROM sales s
        JOIN products p ON s.product_id = p.id
        ORDER BY s.sale_date DESC
    ''')
    sales = cursor.fetchall()
    
    if not sales:
        print("No sales recorded yet.")
    else:
        print(f"{'Sale ID':<8} | {'Product Name':<20} | {'Qty':<5} | {'Total':<10} | {'Date'}")
        print("-" * 75)
        total_revenue = 0
        for sale in sales:
            print(f"{sale[0]:<8} | {sale[1]:<20} | {sale[2]:<5} | ${sale[3]:<9.2f} | {sale[4]}")
            total_revenue += sale[3]
        
        print("-" * 75)
        print(f"Total Revenue: ${total_revenue:.2f}")
            
    conn.close()

def main():
    init_db()
    
    while True:
        print("\n" + "="*30)
        print("    VILLAGE SHOP POS    ")
        print("="*30)
        print("1. New Sale Checkout")
        print("2. Add/Update Product")
        print("3. View Inventory")
        print("4. View Sales History")
        print("5. Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == '1':
            make_sale()
        elif choice == '2':
            add_product()
        elif choice == '3':
            view_inventory()
        elif choice == '4':
            view_sales()
        elif choice == '5':
            print("Exiting POS... Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
