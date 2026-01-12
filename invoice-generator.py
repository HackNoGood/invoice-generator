import customtkinter as ctk
from tkinter import filedialog, messagebox
from datetime import datetime
import os
from PIL import Image

# Try importing reportlab for PDF generation
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.lib.utils import ImageReader
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

# Configuration
ctk.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue", "green", "dark-blue"

class InvoiceItemRow:
    """Class to manage individual rows in the items table."""
    def __init__(self, parent_frame, row_index, calculate_callback, delete_callback):
        self.id = row_index
        self.calculate_callback = calculate_callback
        self.delete_callback = delete_callback

        # Description
        self.desc_entry = ctk.CTkEntry(parent_frame, placeholder_text="Description", width=300)
        self.desc_entry.grid(row=row_index, column=0, padx=5, pady=5)

        # Quantity
        self.qty_entry = ctk.CTkEntry(parent_frame, placeholder_text="Qty", width=80)
        self.qty_entry.insert(0, "1")
        self.qty_entry.grid(row=row_index, column=1, padx=5, pady=5)
        self.qty_entry.bind("<KeyRelease>", self.on_input_change)

        # Price
        self.price_entry = ctk.CTkEntry(parent_frame, placeholder_text="Price", width=100)
        self.price_entry.grid(row=row_index, column=2, padx=5, pady=5)
        self.price_entry.bind("<KeyRelease>", self.on_input_change)

        # Total Label
        self.total_label = ctk.CTkLabel(parent_frame, text="$0.00", width=100, anchor="e")
        self.total_label.grid(row=row_index, column=3, padx=5, pady=5)

        # Delete Button
        self.del_btn = ctk.CTkButton(parent_frame, text="X", width=40, fg_color="#FF5555", hover_color="#CC0000",
                                     command=lambda: self.delete_callback(self))
        self.del_btn.grid(row=row_index, column=4, padx=5, pady=5)

    def on_input_change(self, event=None):
        self.calculate_callback()

    def get_values(self):
        try:
            qty = float(self.qty_entry.get())
        except ValueError:
            qty = 0.0
        
        try:
            price = float(self.price_entry.get())
        except ValueError:
            price = 0.0

        return {
            "description": self.desc_entry.get(),
            "quantity": qty,
            "price": price,
            "total": qty * price
        }

    def update_total_label(self, total):
        self.total_label.configure(text=f"${total:.2f}")

    def destroy(self):
        self.desc_entry.destroy()
        self.qty_entry.destroy()
        self.price_entry.destroy()
        self.total_label.destroy()
        self.del_btn.destroy()


class InvoiceApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Desktop Invoice Generator")
        self.geometry("750x900")
        
        self.logo_path = None # Variable to store logo path

        # Data Management
        self.rows = []
        self.row_counter = 0

        # Layout: Main Scrollable Frame
        self.main_scroll = ctk.CTkScrollableFrame(self, width=900, height=780)
        self.main_scroll.pack(pady=10, padx=10, fill="both", expand=True)

        # Enable mouse wheel scrolling when pointer is over the scrollable frame
        self._bind_mousewheel(self.main_scroll)

        self.create_header()
        self.create_form()
        self.create_items_table()
        self.create_footer()

    def create_header(self):
        title = ctk.CTkLabel(self.main_scroll, text="Invoice Generator", font=ctk.CTkFont(size=24, weight="bold"))
        title.pack(pady=(10, 20))

    def create_form(self):
        # Container for top inputs
        self.info_frame = ctk.CTkFrame(self.main_scroll)
        self.info_frame.pack(fill="x", padx=10, pady=5)

        # Left Side: Business Info
        self.left_frame = ctk.CTkFrame(self.info_frame, fg_color="transparent")
        self.left_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(self.left_frame, text="Your Business Name:", anchor="w").pack(fill="x")
        self.entry_biz_name = ctk.CTkEntry(self.left_frame)
        self.entry_biz_name.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(self.left_frame, text="Your Address:", anchor="w").pack(fill="x")
        self.txt_biz_addr = ctk.CTkTextbox(self.left_frame, height=80)
        self.txt_biz_addr.pack(fill="x", pady=(0, 10))
        
        # Logo Upload
        self.btn_upload_logo = ctk.CTkButton(self.left_frame, text="Upload Logo (Optional)", command=self.upload_logo)
        self.btn_upload_logo.pack(pady=10)
        self.lbl_logo_status = ctk.CTkLabel(self.left_frame, text="No logo selected", font=ctk.CTkFont(size=10))
        self.lbl_logo_status.pack()


        # Right Side: Client Info + Invoice Meta
        self.right_frame = ctk.CTkFrame(self.info_frame, fg_color="transparent")
        self.right_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(self.right_frame, text="Client Name:", anchor="w").pack(fill="x")
        self.entry_client_name = ctk.CTkEntry(self.right_frame)
        self.entry_client_name.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(self.right_frame, text="Client Address:", anchor="w").pack(fill="x")
        self.txt_client_addr = ctk.CTkTextbox(self.right_frame, height=80)
        self.txt_client_addr.pack(fill="x", pady=(0, 10))

        # Invoice Meta Row
        self.meta_frame = ctk.CTkFrame(self.main_scroll, fg_color="transparent")
        self.meta_frame.pack(fill="x", padx=20, pady=5)

        # Invoice Number
        self.meta_frame.grid_columnconfigure(0, weight=1)
        self.meta_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self.meta_frame, text="Invoice Number:").grid(row=0, column=0, sticky="w")
        self.entry_inv_num = ctk.CTkEntry(self.meta_frame)
        self.entry_inv_num.grid(row=1, column=0, sticky="ew", padx=(0, 10))

        # Date
        ctk.CTkLabel(self.meta_frame, text="Date:").grid(row=0, column=1, sticky="w")
        self.entry_date = ctk.CTkEntry(self.meta_frame)
        self.entry_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.entry_date.grid(row=1, column=1, sticky="ew")

    def create_items_table(self):
        ctk.CTkLabel(self.main_scroll, text="Items", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 10), anchor="w", padx=20)
        
        # Headers
        self.header_frame = ctk.CTkFrame(self.main_scroll, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=20)
        ctk.CTkLabel(self.header_frame, text="Description", width=300, anchor="w").grid(row=0, column=0, padx=5)
        ctk.CTkLabel(self.header_frame, text="Qty", width=80, anchor="w").grid(row=0, column=1, padx=5)
        ctk.CTkLabel(self.header_frame, text="Price", width=100, anchor="w").grid(row=0, column=2, padx=5)
        ctk.CTkLabel(self.header_frame, text="Total", width=100, anchor="e").grid(row=0, column=3, padx=5)
        ctk.CTkLabel(self.header_frame, text="Action", width=40).grid(row=0, column=4, padx=5)

        # Items Container
        self.items_container = ctk.CTkFrame(self.main_scroll)
        self.items_container.pack(fill="x", padx=20, pady=5)
        
        # Add Button
        self.btn_add_row = ctk.CTkButton(self.main_scroll, text="+ Add Item", command=self.add_row)
        self.btn_add_row.pack(pady=10)

        # Add initial row
        self.add_row()

    def create_footer(self):
        # Notes
        ctk.CTkLabel(self.main_scroll, text="Notes:").pack(anchor="w", padx=20)
        self.txt_notes = ctk.CTkTextbox(self.main_scroll, height=60)
        self.txt_notes.pack(fill="x", padx=20, pady=(0, 20))

        # Grand Total
        self.lbl_grand_total = ctk.CTkLabel(self.main_scroll, text="Grand Total: $0.00", 
                                          font=ctk.CTkFont(size=20, weight="bold"))
        self.lbl_grand_total.pack(pady=10)

        # Generate Button
        self.btn_generate = ctk.CTkButton(self.main_scroll, text="Generate Invoice (PDF)", 
                                        height=50, font=ctk.CTkFont(size=16, weight="bold"),
                                        command=self.generate_invoice)
        self.btn_generate.pack(pady=20, padx=20, fill="x")

    def add_row(self):
        self.row_counter += 1
        row = InvoiceItemRow(self.items_container, self.row_counter, self.calculate_total, self.remove_row)
        self.rows.append(row)
    
    def remove_row(self, row_obj):
        if len(self.rows) > 1:
            row_obj.destroy()
            self.rows.remove(row_obj)
            self.calculate_total()
        else:
            messagebox.showwarning("Warning", "You must have at least one item row.")

    def calculate_total(self):
        grand_total = 0.0
        for row in self.rows:
            values = row.get_values()
            row.update_total_label(values['total'])
            grand_total += values['total']
        
        self.lbl_grand_total.configure(text=f"Grand Total: ${grand_total:.2f}")
        return grand_total

    def upload_logo(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg")])
        if file_path:
            self.logo_path = file_path
            self.lbl_logo_status.configure(text=f"Logo loaded: {os.path.basename(file_path)}")

    def generate_invoice(self):
        # Validation
        if not self.entry_biz_name.get() or not self.entry_client_name.get():
            messagebox.showerror("Error", "Please fill in Business and Client names.")
            return

        # Prepare Data
        data = {
            "business_name": self.entry_biz_name.get(),
            "business_addr": self.txt_biz_addr.get("1.0", "end-1c"),
            "client_name": self.entry_client_name.get(),
            "client_addr": self.txt_client_addr.get("1.0", "end-1c"),
            "invoice_num": self.entry_inv_num.get(),
            "date": self.entry_date.get(),
            "items": [row.get_values() for row in self.rows],
            "notes": self.txt_notes.get("1.0", "end-1c"),
            "grand_total": self.calculate_total(),
            "logo_path": self.logo_path
        }

        if HAS_REPORTLAB:
            self.export_pdf(data)
        else:
            messagebox.showerror("Error", "ReportLab library not found. Cannot generate PDF.")

    def _bind_mousewheel(self, widget):
        """Bind mouse wheel events to the underlying canvas of a CTkScrollableFrame.

        This attempts to find the internal canvas (name varies between versions)
        and then binds <MouseWheel> (Windows/macOS) and <Button-4/5> (X11) while
        the pointer is over the widget so scrolling works with a mouse wheel.
        """
        # try to find the internal canvas-like object
        canvas = None
        for attr in ("_parent_canvas", "canvas", "_canvas", "_scrollable_frame", "scrollable_frame"):
            if hasattr(widget, attr):
                candidate = getattr(widget, attr)
                if hasattr(candidate, "yview_scroll"):
                    canvas = candidate
                    break

        # fallback: search children for a Canvas-like widget
        if canvas is None:
            for child in widget.winfo_children():
                if hasattr(child, "yview_scroll"):
                    canvas = child
                    break

        if canvas is None:
            return

        def _on_mousewheel(event):
            try:
                if hasattr(event, 'num') and event.num in (4, 5):
                    # X11: Button-4 = scroll up, Button-5 = scroll down
                    if event.num == 4:
                        canvas.yview_scroll(-1, "units")
                    else:
                        canvas.yview_scroll(1, "units")
                else:
                    # Windows / macOS
                    delta = int(-1 * (event.delta / 120))
                    canvas.yview_scroll(delta, "units")
            except Exception:
                pass

        def _on_enter(event):
            widget.bind_all("<MouseWheel>", _on_mousewheel)
            widget.bind_all("<Button-4>", _on_mousewheel)
            widget.bind_all("<Button-5>", _on_mousewheel)

        def _on_leave(event):
            try:
                widget.unbind_all("<MouseWheel>")
                widget.unbind_all("<Button-4>")
                widget.unbind_all("<Button-5>")
            except Exception:
                pass

        widget.bind("<Enter>", _on_enter)
        widget.bind("<Leave>", _on_leave)

    def export_pdf(self, data):
        # File Dialog to save PDF
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Documents", "*.pdf")],
            initialfile=f"Invoice_{data['invoice_num']}.pdf"
        )
        
        if not filename:
            return

        try:
            c = canvas.Canvas(filename, pagesize=letter)
            width, height = letter

            # --- PDF Layout Logic ---
            
            # Header: Logo and Title
            logo_height = 0
            if data['logo_path']:
                try:
                    # Add logo to top left
                    img = ImageReader(data['logo_path'])
                    img_width, img_height = img.getSize()
                    aspect = img_height / float(img_width)
                    display_width = 150  # Max width for logo
                    display_height = display_width * aspect
                    c.drawImage(img, 50, height - 50 - display_height, width=display_width, height=display_height, mask='auto')
                    logo_height = display_height + 20 # Add some padding
                except Exception as e:
                    messagebox.showwarning("Warning", f"Could not load logo: {e}")

            # Centered Title
            c.setFont("Helvetica-Bold", 24)
            c.drawCentredString(width / 2, height - 50, "INVOICE")
            
            # Business Info (Top Right)
            c.setFont("Helvetica", 10)
            c.drawRightString(width - 50, height - 50, data['business_name'])
            
            y_biz = height - 65
            for line in data['business_addr'].split('\n'):
                c.drawRightString(width - 50, y_biz, line)
                y_biz -= 12

            # Determine start Y for client info (below logo or title)
            y_start = height - 140
            if logo_height > 80:
                 y_start = height - 50 - logo_height - 30

            # Client Info (Top Left)
            c.setFont("Helvetica-Bold", 12)
            c.drawString(50, y_start, "Bill To:")
            c.setFont("Helvetica", 12)
            c.drawString(50, y_start - 15, data['client_name'])
            
            y_client = y_start - 30
            for line in data['client_addr'].split('\n'):
                c.drawString(50, y_client, line)
                y_client -= 14
            
            # Invoice Details (Right side aligned with Client info)
            c.setFont("Helvetica-Bold", 12)
            c.drawRightString(width - 50, y_start, f"Invoice #: {data['invoice_num']}")
            c.drawRightString(width - 50, y_start - 15, f"Date: {data['date']}")

            # Table Header
            y_table = min(y_client, y_start - 40) - 40
            c.setLineWidth(1)
            c.line(50, y_table, width - 50, y_table)
            y_table -= 15
            c.setFont("Helvetica-Bold", 10)
            c.drawString(50, y_table, "Description")
            c.drawString(350, y_table, "Quantity")
            c.drawString(430, y_table, "Price")
            c.drawRightString(width - 50, y_table, "Total")
            c.line(50, y_table - 5, width - 50, y_table - 5)

            # Table Items
            y_table -= 20
            c.setFont("Helvetica", 10)
            
            for item in data['items']:
                c.drawString(50, y_table, item['description'])
                c.drawString(350, y_table, str(item['quantity']))
                c.drawString(430, y_table, f"{item['price']:.2f}")
                c.drawRightString(width - 50, y_table, f"{item['total']:.2f}")
                y_table -= 15
                
                # Simple pagination check
                if y_table < 100:
                    c.showPage()
                    y_table = height - 50

            # Total
            c.line(50, y_table + 5, width - 50, y_table + 5)
            y_table -= 20
            c.setFont("Helvetica-Bold", 12)
            c.drawRightString(width - 50, y_table, f"Grand Total: ${data['grand_total']:.2f}")

            # Notes
            if data['notes']:
                y_table -= 40
                c.setFont("Helvetica-Bold", 10)
                c.drawString(50, y_table, "Notes:")
                c.setFont("Helvetica", 10)
                y_table -= 15
                for line in data['notes'].split('\n'):
                    c.drawString(50, y_table, line)
                    y_table -= 12

            c.save()
            messagebox.showinfo("Success", f"Invoice saved successfully to:\n{filename}")
            
            # Open the file automatically (Windows/Mac/Linux support)
            if os.name == 'nt': # Windows
                os.startfile(filename)
            else: # Mac/Linux
                os.system(f"open '{filename}'" if os.name == 'posix' else f"xdg-open '{filename}'")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to save PDF: {e}")

if __name__ == "__main__":
    app = InvoiceApp()
    app.mainloop()