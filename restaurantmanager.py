
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

# ==================================
# DATABASE
# ==================================

DB_NAME = "restaurant.db"

def db():
    return sqlite3.connect(DB_NAME)

def setup_database():
    con = db()
    cur = con.cursor()

    # Menu table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL DEFAULT 0
        )
    """)

    # Orders table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT DEFAULT '',
            food TEXT DEFAULT '',
            quantity INTEGER DEFAULT 1,
            total REAL DEFAULT 0,
            status TEXT DEFAULT 'Pending'
        )
    """)

    # Fix old database: add missing columns
    cur.execute("PRAGMA table_info(orders)")
    columns = [row[1] for row in cur.fetchall()]

    required = {
        "customer": "TEXT DEFAULT ''",
        "food": "TEXT DEFAULT ''",
        "quantity": "INTEGER DEFAULT 1",
        "total": "REAL DEFAULT 0",
        "status": "TEXT DEFAULT 'Pending'"
    }

    for column, definition in required.items():
        if column not in columns:
            cur.execute(
                f"ALTER TABLE orders ADD COLUMN {column} {definition}"
            )

    con.commit()
    con.close()


# ==================================
# MAIN WINDOW
# ==================================

root = tk.Tk()
root.title("Restaurant Management System")
root.configure(bg="#f1f3f7")

screen_w = root.winfo_screenwidth()
screen_h = root.winfo_screenheight()

root.geometry(f"{screen_w}x{screen_h}+0+0")
root.minsize(280, 400)

BG = "#f1f3f7"
NAVY = "#17324d"
BLUE = "#2874a6"
GREEN = "#218c55"
WHITE = "#ffffff"

style = ttk.Style()
style.configure("TButton", font=("Arial", 11), padding=8)
style.configure("TEntry", padding=7)
style.configure("TCombobox", padding=7)

# ==================================
# HEADER
# ==================================

header = tk.Frame(root, bg=NAVY)
header.pack(fill="x")

tk.Label(
    header,
    text="RESTAURANT MANAGEMENT",
    font=("Arial", 14, "bold"),
    bg=NAVY,
    fg=WHITE,
    pady=15
).pack()

# ==================================
# NAVIGATION
# ==================================

nav = tk.Frame(root, bg="#dce6f0")
nav.pack(fill="x")

content = tk.Frame(root, bg=BG)
content.pack(fill="both", expand=True, padx=10, pady=8)

pages = {}

def show_page(name):
    for page in pages.values():
        page.pack_forget()

    pages[name].pack(fill="both", expand=True)

# ==================================
# MENU FUNCTIONS
# ==================================

def load_menu():
    menu_list.delete(0, tk.END)

    con = db()
    rows = con.execute(
        "SELECT id, name, price FROM menu ORDER BY id DESC"
    ).fetchall()
    con.close()

    food_select["values"] = [
        f"{r[0]} - {r[1]} (Rs.{r[2]:.2f})"
        for r in rows
    ]

    for row in rows:
        menu_list.insert(
            tk.END,
            f"{row[1]}  |  Rs.{row[2]:.2f}"
        )


def add_food():
    name = food_name.get().strip()

    try:
        price = float(food_price.get())

        if not name or price <= 0:
            raise ValueError

    except ValueError:
        messagebox.showerror(
            "Error",
            "Enter valid food name and price"
        )
        return

    con = db()
    con.execute(
        "INSERT INTO menu(name, price) VALUES (?, ?)",
        (name, price)
    )
    con.commit()
    con.close()

    food_name.delete(0, tk.END)
    food_price.delete(0, tk.END)

    load_menu()

    messagebox.showinfo(
        "Success",
        "Food added successfully!"
    )


# ==================================
# ORDER FUNCTIONS
# ==================================

def place_order():
    customer = customer_name.get().strip()
    selected = food_select.get().strip()

    try:
        qty = int(quantity.get())

        if not customer or not selected or qty <= 0:
            raise ValueError

        food_id = int(selected.split(" - ")[0])

        con = db()
        cur = con.cursor()

        food = cur.execute(
            "SELECT name, price FROM menu WHERE id = ?",
            (food_id,)
        ).fetchone()

        if food is None:
            con.close()
            raise ValueError

        food_name_value = food[0]
        price = float(food[1])
        total = price * qty

        cur.execute("""
            INSERT INTO orders
            (customer, food, quantity, total, status)
            VALUES (?, ?, ?, ?, 'Pending')
        """, (
            customer,
            food_name_value,
            qty,
            total
        ))

        con.commit()
        con.close()

        messagebox.showinfo(
            "Order Bill",
            f"Customer: {customer}\n"
            f"Food: {food_name_value}\n"
            f"Quantity: {qty}\n"
            f"Total: Rs.{total:.2f}"
        )

        customer_name.delete(0, tk.END)
        quantity.delete(0, tk.END)
        food_select.set("")

        load_orders()

    except ValueError:
        messagebox.showerror(
            "Error",
            "Enter valid customer, food and quantity"
        )

    except sqlite3.Error as e:
        messagebox.showerror("Database Error", str(e))


# ==================================
# KITCHEN FUNCTIONS
# ==================================

order_ids = []

def load_orders():
    order_list.delete(0, tk.END)
    order_ids.clear()

    con = db()

    rows = con.execute("""
        SELECT id, customer, food, quantity, total, status
        FROM orders
        ORDER BY id DESC
    """).fetchall()

    con.close()

    for row in rows:
        order_ids.append(row[0])

        order_list.insert(
            tk.END,
            f"#{row[0]} | {row[1]} | {row[2]} | "
            f"Qty: {row[3]} | Rs.{row[4]:.2f} | {row[5]}"
        )


def complete_order():
    selected = order_list.curselection()

    if not selected:
        messagebox.showwarning(
            "Select Order",
            "Please select an order first"
        )
        return

    order_id = order_ids[selected[0]]

    con = db()
    con.execute(
        "UPDATE orders SET status = 'Completed' WHERE id = ?",
        (order_id,)
    )
    con.commit()
    con.close()

    load_orders()

    messagebox.showinfo(
        "Success",
        "Order completed!"
    )


# ==================================
# MENU PAGE
# ==================================

menu_page = tk.Frame(content, bg=BG)
pages["Menu"] = menu_page

tk.Label(
    menu_page,
    text="FOOD MENU",
    font=("Arial", 16, "bold"),
    bg=BG,
    fg=NAVY
).pack(pady=10)

tk.Label(
    menu_page,
    text="Food Name",
    bg=BG,
    font=("Arial", 11)
).pack(anchor="w")

food_name = ttk.Entry(
    menu_page,
    font=("Arial", 12)
)
food_name.pack(fill="x", pady=5)

tk.Label(
    menu_page,
    text="Price (Rs.)",
    bg=BG,
    font=("Arial", 11)
).pack(anchor="w")

food_price = ttk.Entry(
    menu_page,
    font=("Arial", 12)
)
food_price.pack(fill="x", pady=5)

tk.Button(
    menu_page,
    text="ADD FOOD",
    command=add_food,
    bg=BLUE,
    fg=WHITE,
    font=("Arial", 11, "bold"),
    relief="flat",
    pady=10
).pack(fill="x", pady=10)

tk.Label(
    menu_page,
    text="AVAILABLE FOOD",
    font=("Arial", 12, "bold"),
    bg=BG,
    fg=NAVY
).pack(anchor="w", pady=5)

menu_list = tk.Listbox(
    menu_page,
    font=("Arial", 11),
    height=8,
    bg=WHITE,
    selectbackground=BLUE
)
menu_list.pack(fill="both", expand=True, pady=5)


# ==================================
# ORDER PAGE
# ==================================

order_page = tk.Frame(content, bg=BG)
pages["Order"] = order_page

tk.Label(
    order_page,
    text="PLACE ORDER",
    font=("Arial", 16, "bold"),
    bg=BG,
    fg=NAVY
).pack(pady=12)

tk.Label(
    order_page,
    text="Customer Name",
    bg=BG
).pack(anchor="w")

customer_name = ttk.Entry(
    order_page,
    font=("Arial", 12)
)
customer_name.pack(fill="x", pady=6)

tk.Label(
    order_page,
    text="Select Food",
    bg=BG
).pack(anchor="w")

food_select = ttk.Combobox(
    order_page,
    state="readonly",
    font=("Arial", 11)
)
food_select.pack(fill="x", pady=6)

tk.Label(
    order_page,
    text="Quantity",
    bg=BG
).pack(anchor="w")

quantity = ttk.Entry(
    order_page,
    font=("Arial", 12)
)
quantity.pack(fill="x", pady=6)

tk.Button(
    order_page,
    text="PLACE ORDER",
    command=place_order,
    bg=GREEN,
    fg=WHITE,
    font=("Arial", 11, "bold"),
    relief="flat",
    pady=11
).pack(fill="x", pady=15)


# ==================================
# KITCHEN PAGE
# ==================================

kitchen_page = tk.Frame(content, bg=BG)
pages["Kitchen"] = kitchen_page

tk.Label(
    kitchen_page,
    text="KITCHEN ORDERS",
    font=("Arial", 16, "bold"),
    bg=BG,
    fg=NAVY
).pack(pady=10)

order_list = tk.Listbox(
    kitchen_page,
    font=("Arial", 10),
    height=10,
    bg=WHITE,
    selectbackground=BLUE
)
order_list.pack(fill="both", expand=True, pady=8)

tk.Button(
    kitchen_page,
    text="REFRESH ORDERS",
    command=load_orders,
    bg=BLUE,
    fg=WHITE,
    relief="flat",
    pady=10
).pack(fill="x", pady=5)

tk.Button(
    kitchen_page,
    text="MARK COMPLETED",
    command=complete_order,
    bg=GREEN,
    fg=WHITE,
    relief="flat",
    pady=10
).pack(fill="x", pady=5)


# ==================================
# BOTTOM NAVIGATION
# ==================================

for name in ["Menu", "Order", "Kitchen"]:
    tk.Button(
        nav,
        text=name,
        command=lambda n=name: show_page(n),
        font=("Arial", 10, "bold"),
        bg="#dce6f0",
        fg=NAVY,
        relief="flat",
        pady=11
    ).pack(side="left", fill="x", expand=True)


# ==================================
# START APPLICATION
# ==================================

try:
    setup_database()
    load_menu()
    load_orders()
    show_page("Menu")

except Exception as e:
    messagebox.showerror("Startup Error", str(e))
    root.destroy()

root.mainloop()
