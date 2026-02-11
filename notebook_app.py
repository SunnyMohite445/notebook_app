import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Image as RLImage, Spacer
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.graphics.shapes import Drawing, Line
import datetime
import os
import tempfile

# Configuration for Appearance
ctk.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class NotebookApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("Professional Personal Notebook")
        self.geometry("900x750")
        self.minsize(800, 600)

        # Data Storage for Images
        # Maps tkinter image name -> {'path': str, 'image_obj': PIL.Image}
        self.image_reference = {} 

        # Layout Configuration
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1) # Editor expands

        self._init_ui()

    def _init_ui(self):
        # --- TOP SECTION (Topic & Date) ---
        self.top_frame = ctk.CTkFrame(self, corner_radius=10)
        self.top_frame.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        self.top_frame.grid_columnconfigure(1, weight=1)
        self.top_frame.grid_columnconfigure(3, weight=0)

        # Topic Label & Entry
        self.lbl_topic = ctk.CTkLabel(self.top_frame, text="Topic:", font=("Arial", 14, "bold"))
        self.lbl_topic.grid(row=0, column=0, padx=10, pady=10)
        
        self.ent_topic = ctk.CTkEntry(self.top_frame, placeholder_text="Enter notebook topic here...", height=35)
        self.ent_topic.grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        # Date Label & Entry
        self.lbl_date = ctk.CTkLabel(self.top_frame, text="Date:", font=("Arial", 14, "bold"))
        self.lbl_date.grid(row=0, column=2, padx=10, pady=10)

        current_date = datetime.datetime.now().strftime("%Y-%m-%d")
        self.ent_date = ctk.CTkEntry(self.top_frame, width=120, height=35)
        self.ent_date.insert(0, current_date)
        self.ent_date.grid(row=0, column=3, padx=10, pady=10)

        # --- MIDDLE SECTION (Editor) ---
        # We use a standard Tkinter Text widget because CTkTextbox doesn't fully support embedded images yet.
        # We wrap it in a frame to give it the "CustomTkinter" look.
        self.editor_frame = ctk.CTkFrame(self, corner_radius=10)
        self.editor_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        
        # Scrollbar
        self.scrollbar = ctk.CTkScrollbar(self.editor_frame)
        self.scrollbar.pack(side="right", fill="y", padx=5, pady=5)

        # Text Widget
        self.text_editor = tk.Text(
            self.editor_frame,
            wrap="word",
            font=("Georgia", 12),  # Notebook-like font
            bd=0,
            bg="#FFFFFF" if ctk.get_appearance_mode() == "Light" else "#2b2b2b",
            fg="#000000" if ctk.get_appearance_mode() == "Light" else "#FFFFFF",
            selectbackground="#0078D7",
            padx=20,
            pady=20,
            yscrollcommand=self.scrollbar.set
        )
        self.text_editor.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.scrollbar.configure(command=self.text_editor.yview)

        # --- BOTTOM SECTION (Buttons) ---
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.grid(row=2, column=0, padx=20, pady=20, sticky="ew")

        self.btn_insert_img = ctk.CTkButton(
            self.bottom_frame, 
            text="Insert Image", 
            command=self.insert_image,
            font=("Arial", 14),
            height=40,
            fg_color="#2CC985", 
            hover_color="#229A65"
        )
        self.btn_insert_img.pack(side="left", padx=10)

        self.btn_save_pdf = ctk.CTkButton(
            self.bottom_frame, 
            text="Save as PDF", 
            command=self.save_as_pdf,
            font=("Arial", 14),
            height=40,
            fg_color="#3B8ED0",
            hover_color="#36719F"
        )
        self.btn_save_pdf.pack(side="right", padx=10)

    def insert_image(self):
        """Handles opening file dialog and inserting image into text editor."""
        file_path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.bmp;*.gif")]
        )
        
        if not file_path:
            return

        try:
            # Open image using Pillow
            pil_image = Image.open(file_path)
            
            # Resize for display in editor (keep text legible, limit width to 400px)
            display_width = 400
            w_percent = (display_width / float(pil_image.size[0]))
            h_size = int((float(pil_image.size[1]) * float(w_percent)))
            
            resized_image = pil_image.resize((display_width, h_size), Image.Resampling.LANCZOS)
            photo_image = ImageTk.PhotoImage(resized_image)

            # Insert newline before image to ensure spacing
            self.text_editor.insert(tk.INSERT, "\n")
            
            # Create image in Text widget and get its internal name
            image_name = self.text_editor.image_create(tk.INSERT, image=photo_image, padx=10, pady=10)
            
            # Insert newline after image for description space
            self.text_editor.insert(tk.INSERT, "\n")

            # Store references to prevent garbage collection and for PDF export
            self.image_reference[image_name] = {
                'path': file_path,
                'display_obj': photo_image  # Keep reference so Tkinter doesn't delete it
            }
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {e}")

    def save_as_pdf(self):
        """Exports the notebook content to a professionally formatted PDF."""
        topic = self.ent_topic.get().strip()
        date_str = self.ent_date.get().strip()

        if not topic:
            messagebox.showwarning("Missing Info", "Please enter a Topic before saving.")
            return

        save_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Documents", "*.pdf")],
            initialfile=f"{topic.replace(' ', '_')}.pdf"
        )

        if not save_path:
            return

        try:
            self._generate_pdf_report(save_path, topic, date_str)
            messagebox.showinfo("Success", "Notebook saved successfully!")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to save PDF: {e}")

    def _generate_pdf_report(self, filename, topic, date_str):
        """Core logic for PDF generation using ReportLab."""
        # Calculate available width (A4 width - margins)
        page_width, page_height = A4
        left_margin = 72
        right_margin = 72
        content_width = page_width - left_margin - right_margin

        doc = SimpleDocTemplate(
            filename, 
            pagesize=A4,
            rightMargin=right_margin, leftMargin=left_margin, 
            topMargin=72, bottomMargin=72
        )
        
        story = []
        styles = getSampleStyleSheet()

        # Custom Styles
        title_style = ParagraphStyle(
            'NotebookTitle',
            parent=styles['Heading1'],
            alignment=TA_CENTER,
            fontSize=24,
            spaceAfter=10,
            textColor="#2c3e50"
        )
        
        date_style = ParagraphStyle(
            'NotebookDate',
            parent=styles['Normal'],
            alignment=TA_CENTER,
            fontSize=12,
            spaceAfter=20,
            textColor="#7f8c8d"
        )

        body_style = ParagraphStyle(
            'NotebookBody',
            parent=styles['Normal'],
            fontSize=12,
            leading=18,  # Increased line spacing
            spaceAfter=12,
            alignment=TA_LEFT, # Left align looks cleaner for mixed notes
            textColor="#000000"
        )

        # Add Header
        story.append(Paragraph(topic, title_style))
        story.append(Paragraph(f"Date: {date_str}", date_style))
        
        # Add visual separator line
        line = Drawing(content_width, 20)
        line.add(Line(0, 10, content_width, 10, strokeColor="#bdc3c7", strokeWidth=1))
        story.append(line)
        story.append(Spacer(1, 20))

        # Parse Text Widget Content
        # We dump the content to identify text segments and image positions
        # format: (key, value, index)
        content_dump = self.text_editor.dump("1.0", "end-1c")
        
        current_text_buffer = ""

        for key, value, index in content_dump:
            if key == "text":
                current_text_buffer += value
            
            elif key == "image":
                # Flush text buffer before adding image
                if current_text_buffer.strip():
                    # Sanitize text (replace newlines with <br/> for ReportLab)
                    clean_text = current_text_buffer.replace('\n', '<br/>')
                    story.append(Paragraph(clean_text, body_style))
                    current_text_buffer = ""
                
                # Handle Image
                img_data = self.image_reference.get(value)
                if img_data:
                    temp_img_path = self._compress_image_for_pdf(img_data['path'])
                    if temp_img_path:
                        try:
                            # Check actual image dimensions
                            with Image.open(temp_img_path) as pil_img:
                                img_w, img_h = pil_img.size
                            
                            # Calculate aspect ratio
                            aspect = img_h / float(img_w)
                            
                            # Determine display width in PDF
                            # If image is very wide, cap at content_width
                            # If image is reasonably large (>70% of page), scale to full width for uniformity
                            display_width = min(content_width, img_w)
                            if display_width > content_width * 0.7:
                                display_width = content_width
                            
                            display_height = display_width * aspect

                            img_flowable = RLImage(temp_img_path, width=display_width, height=display_height)
                            img_flowable.hAlign = 'CENTER'
                            
                            story.append(Spacer(1, 10))
                            story.append(img_flowable)
                            story.append(Spacer(1, 10))
                        except Exception as e:
                            print(f"Error sizing image: {e}")

        # Flush remaining text
        if current_text_buffer.strip():
            clean_text = current_text_buffer.replace('\n', '<br/>')
            story.append(Paragraph(clean_text, body_style))

        # Build PDF
        doc.build(story)

    def _compress_image_for_pdf(self, image_path):
        """
        Creates a temporary compressed JPEG copy of the image for the PDF.
        Returns the path to the temporary file.
        """
        try:
            img = Image.open(image_path)
            
            # Convert to RGB if RGBA (PNG)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            
            # Limit max width for PDF (e.g., 1000px width is enough for print)
            max_width = 1200 # Increased for better quality on full width
            if img.width > max_width:
                w_percent = (max_width / float(img.width))
                h_size = int((float(img.height) * float(w_percent)))
                img = img.resize((max_width, h_size), Image.Resampling.LANCZOS)
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
            img.save(temp_file.name, 'JPEG', quality=90) # Slightly higher quality
            return temp_file.name
        except Exception as e:
            print(f"Image compression error: {e}")
            return None

if __name__ == "__main__":
    app = NotebookApp()
    app.mainloop()