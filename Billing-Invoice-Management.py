import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
from PIL import Image
import sqlite3
import datetime
import os
import subprocess

# --- Directories ---
if not os.path.exists("Invoices"):
    os.makedirs("Invoices")

# --- Database ---
conn = sqlite3.connect('billing.db')
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT UNIQUE NOT NULL
)
''')
conn.commit()

# --- Products ---
products = {
    "Rice (1kg)": 50,
    "Dal (1kg)": 120,
    "Milk (1L)": 60,
    "Bread (1 loaf)": 40,
    "Eggs (12pcs)": 80,
    "Oil (1L)": 150
}

# --- Globals ---
invoice_counter = 1
items_per_page = 15

# --- Functions ---
def add_customer_to_db(name, phone):
    try:
        cursor.execute("INSERT OR IGNORE INTO customers (name, phone) VALUES (?, ?)", (name, phone))
        conn.commit()
    except:
        pass

def autofill_customer(event=None):
    phone = customer_phone.get()
    cursor.execute("SELECT name FROM customers WHERE phone=?", (phone,))
    result = cursor.fetchone()
    if result:
        customer_name.delete(0, tk.END)
        customer_name.insert(0, result[0])

def add_product_to_invoice():
    item = product_name.get()
    qty = product_qty.get()
    gst = gst_percent.get()
    if not item or not qty:
        messagebox.showwarning("Warning", "Select product and quantity")
        return
    price = float(products[item])
    qty = int(qty)
    gst = float(gst) if gst else 0
    amount = price * qty
    gst_amount = round(amount * gst / 100, 2)
    total = round(amount + gst_amount, 2)
    invoice_items_tree.insert("", tk.END, values=(item, qty, price, gst_amount, total))
    clear_product_fields()
    update_summary()

def clear_product_fields():
    product_name.set("")
    product_qty.delete(0, tk.END)
    gst_percent.delete(0, tk.END)

def update_summary():
    total_items = len(invoice_items_tree.get_children())
    total_amount = sum(float(invoice_items_tree.item(i)['values'][-1]) for i in invoice_items_tree.get_children())
    summary_label.config(text=f"Total Items: {total_items} | Grand Total: ₹{round(total_amount,2)}")

def generate_pdf():
    if not invoice_items_tree.get_children():
        messagebox.showwarning("Warning", "No items in invoice")
        return

    global invoice_counter
    invoice_number = invoice_counter
    invoice_counter += 1

    name = customer_name.get()
    phone = customer_phone.get()
    date = invoice_date.get_date()
    add_customer_to_db(name, phone)

    file_path = f"Invoices/Invoice_{invoice_number}.pdf"
    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4
    row_height = 20

    # --- Gather Items ---
    items = [invoice_items_tree.item(i)['values'] for i in invoice_items_tree.get_children()]
    total_amount = sum(float(i[-1]) for i in items)
    pages = [items[i:i+items_per_page] for i in range(0, len(items), items_per_page)]

    for page_num, page_items in enumerate(pages):
        y_start = 700
        # Logo
        try:
            logo = Image.open("logo.jpg")
            logo.save("logo.jpg")
            c.drawImage("logo.jpg", 50, 750, width=100, height=50)
        except:
            pass

        # Header
        c.setFont("Helvetica-Bold", 20)
        c.drawString(200, 800, "💎 My Shop Invoice")
        c.setFont("Helvetica", 12)
        c.drawString(450, 780, f"Date: {date}")
        c.drawString(50, 780, f"Invoice #: {invoice_number}")
        c.drawString(50, 740, f"Customer: {name}")
        c.drawString(50, 720, f"Phone: {phone}")

        # Table Data
        data = [["Item", "Qty", "Price", "GST", "Total"]] + page_items
        if page_num == len(pages)-1:
            data.append(["", "", "", "Grand Total", round(total_amount,2)])

        table = Table(data, colWidths=[200,50,70,70,80])
        style = TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#4B69A9")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN',(1,1),(-1,-1),'CENTER'),
            ('ALIGN', (0,1), (0,-1), 'LEFT'),
            ('GRID', (0,0), (-1,-2), 1, colors.black),
            ('BACKGROUND', (0,1), (-1,-2), colors.HexColor("#E6E6FA")),
            ('BACKGROUND', (-2,-1), (-1,-1), colors.HexColor("#FFAB0D")),
            ('TEXTCOLOR', (-2,-1), (-1,-1), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTNAME', (-2,-1), (-1,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('FONTSIZE', (-2,-1), (-1,-1), 14)
        ])
        table.setStyle(style)
        table.wrapOn(c, width, height)
        table.drawOn(c, 50, y_start - len(data)*row_height)
        c.showPage()

    c.save()
    messagebox.showinfo("Success", f"PDF saved: {file_path}")

def print_invoice():
    generate_pdf()
    last_invoice = invoice_counter - 1
    file_path = f"Invoices/Invoice_{last_invoice}.pdf"
    if os.name == "nt":
        os.startfile(file_path, "print")
    else:
        subprocess.run(["lp", file_path])

def daily_report():
    total = sum(float(invoice_items_tree.item(i)['values'][-1]) for i in invoice_items_tree.get_children())
    count = len(invoice_items_tree.get_children())
    messagebox.showinfo("Daily Report", f"Total Items: {count}\nTotal Amount: ₹{round(total,2)}")

def monthly_report():
    total = sum(float(invoice_items_tree.item(i)['values'][-1]) for i in invoice_items_tree.get_children())
    count = len(invoice_items_tree.get_children())
    messagebox.showinfo("Monthly Report", f"Total Items: {count}\nTotal Amount: ₹{round(total,2)}")

# --- Hover Effects ---
def on_enter(e):
    e.widget['background'] = '#FFAB0D'
def on_leave(e):
    e.widget['background'] = e.widget.original_bg

# --- GUI ---
root = tk.Tk()
root.title("💎 Super Billing & Invoice System")
root.geometry("1200x700")
root.config(bg="#e6f2ff")

style = ttk.Style(root)
style.configure("TButton", font=("Arial", 12, "bold"), padding=5)
style.configure("TLabel", font=("Arial", 12))
style.configure("Treeview.Heading", font=("Arial", 12, "bold"))

# --- Customer Frame ---
customer_frame = tk.Frame(root, bg="#cce6ff", padx=10, pady=10)
customer_frame.place(x=10, y=10, width=580, height=180)
tk.Label(customer_frame, text="Customer Name").grid(row=0, column=0, sticky="w")
customer_name = tk.Entry(customer_frame)
customer_name.grid(row=0, column=1, pady=5)
tk.Label(customer_frame, text="Phone").grid(row=1, column=0, sticky="w")
customer_phone = tk.Entry(customer_frame)
customer_phone.grid(row=1, column=1, pady=5)
customer_phone.bind("<FocusOut>", autofill_customer)
tk.Label(customer_frame, text="Invoice Date").grid(row=2, column=0, sticky="w")
invoice_date = DateEntry(customer_frame, date_pattern='yyyy-mm-dd')
invoice_date.grid(row=2, column=1, pady=5)

# --- Product Frame ---
product_frame = tk.Frame(root, bg="#d9f2ff", padx=10, pady=10)
product_frame.place(x=10, y=200, width=580, height=300)
tk.Label(product_frame, text="Product").grid(row=0, column=0, sticky="w")
product_name = tk.StringVar()
product_dropdown = ttk.Combobox(product_frame, textvariable=product_name, values=list(products.keys()), state="readonly")
product_dropdown.grid(row=0, column=1, pady=5)
tk.Label(product_frame, text="Quantity").grid(row=1, column=0, sticky="w")
product_qty = tk.Entry(product_frame)
product_qty.grid(row=1, column=1, pady=5)
tk.Label(product_frame, text="GST %").grid(row=2, column=0, sticky="w")
gst_percent = tk.Entry(product_frame)
gst_percent.grid(row=2, column=1, pady=5)
btn_add = tk.Button(product_frame, text="Add Product", bg="#4CAF50", fg="white", command=add_product_to_invoice)
btn_add.original_bg = "#4CAF50"
btn_add.bind("<Enter>", on_enter)
btn_add.bind("<Leave>", on_leave)
btn_add.grid(row=3, column=0, columnspan=2, pady=10)

# --- Invoice Items Table ---
invoice_items_frame = tk.Frame(root, bg="#ffffff")
invoice_items_frame.place(x=600, y=10, width=580, height=490)
columns = ("Item", "Qty", "Price", "GST", "Total")
invoice_items_tree = ttk.Treeview(invoice_items_frame, columns=columns, show="headings", height=20)
for col in columns:
    invoice_items_tree.heading(col, text=col)
invoice_items_tree.column("Item", width=200)
invoice_items_tree.column("Qty", width=50, anchor='center')
invoice_items_tree.column("Price", width=70, anchor='center')
invoice_items_tree.column("GST", width=70, anchor='center')
invoice_items_tree.column("Total", width=80, anchor='center')
invoice_items_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scroll_y = ttk.Scrollbar(invoice_items_frame, orient=tk.VERTICAL, command=invoice_items_tree.yview)
scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
invoice_items_tree.configure(yscrollcommand=scroll_y.set)

# Row hover highlight
def treeview_hover(event):
    row_id = invoice_items_tree.identify_row(event.y)
    for iid in invoice_items_tree.get_children():
        invoice_items_tree.item(iid, tags=())
    if row_id:
        invoice_items_tree.item(row_id, tags=('hover',))
invoice_items_tree.tag_configure('hover', background='#d1e7ff')
invoice_items_tree.bind('<Motion>', treeview_hover)

# --- Buttons Frame ---
buttons_frame = tk.Frame(root, bg="#b3e0ff", padx=10, pady=10)
buttons_frame.place(x=10, y=510, width=580, height=180)

summary_label = tk.Label(buttons_frame, text="Total Items: 0 | Grand Total: ₹0", bg="#b3e0ff", font=("Arial", 12, "bold"))
summary_label.pack(pady=5)

buttons = [
    ("Generate PDF", "#2196F3", generate_pdf),
    ("Print Invoice", "#9C27B0", print_invoice),
    ("Daily Report", "#FF9800", daily_report),
    ("Monthly Report", "#FF5722", monthly_report)
]
for text, color, cmd in buttons:
    btn = tk.Button(buttons_frame, text=text, bg=color, fg="white", command=cmd)
    btn.original_bg = color
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.pack(fill=tk.X, pady=5)

root.mainloop()
