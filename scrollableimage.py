

import tkinter as tk
from tkinter import ttk

from io import BytesIO
from PIL import Image, ImageTk
# ----------------------------------------------------------------------------------------------------------------------
class ScrollableImageFrame(ttk.Frame):
    def __init__(self, container, width=900, height=400, *args, **kwargs):
        super().__init__(container, *args, **kwargs)

        self._image_refs = []  # store PhotoImage references

        # --- Canvas + Scrollbar ---
        self.canvas = tk.Canvas(self, width=width, height=height)
        self.vscroll = ttk.Scrollbar(self, orient="vertical",
                                     command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vscroll.set)
        self.hscroll = ttk.Scrollbar(self, orient="horizontal",
                                     command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=self.hscroll.set)

        # --- Inner frame inside canvas ---
        self.scrollable_frame = ttk.Frame(self.canvas)

        # Create the window and store its ID
        self.window_id = self.canvas.create_window(
            0, 0,
            window=self.scrollable_frame,
            anchor="nw"
        )

        # Update scrollregion whenever inner frame changes size
        # self.scrollable_frame.bind("<Configure>", self._on_frame_configure)
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        # Layout
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vscroll.grid(row=0, column=1, sticky="ns")
        self.hscroll.grid(row=1, column=0, sticky="ew")

        # Let canvas expand
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    # ------------------------------------------------------------
    # INTERNAL: update scrollregion + resize canvas window
    # ------------------------------------------------------------
    def _on_frame_configure(self, event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        # Resize the canvas window to match inner frame width

        self.canvas.itemconfig(
            self.window_id,
            width= self.scrollable_frame.winfo_reqwidth(),
            height=self.scrollable_frame.winfo_reqheight()
        )

    # ------------------------------------------------------------
    # PUBLIC: add images
    # ------------------------------------------------------------
    def add_image(self, image_list, row=0, column=0):
        """Add a list of image bytes as labels inside the scrollable frame."""
        for idx, image_bytes in enumerate(image_list):
            img = Image.open(BytesIO(image_bytes))
            # img = img.resize((875, 400), Image.Resampling.LANCZOS)
            img = img.resize((self.canvas.winfo_width(), 450), Image.Resampling.LANCZOS)

            photo = ImageTk.PhotoImage(img)
            self._image_refs.append(photo)

            lbl = ttk.Label(self.scrollable_frame, image=photo)
            lbl.grid(row=idx, column=0, padx=5, pady=5, sticky="ew")

        self.scrollable_frame.update_idletasks()
        self._on_frame_configure()

    # ------------------------------------------------------------
    # PUBLIC: clear images
    # ------------------------------------------------------------
    def clear_images(self):
        """Remove all image labels and reset scrollregion."""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        self._image_refs.clear()

        # Force geometry update
        self.scrollable_frame.update_idletasks()

        # Resize canvas window to new (empty) frame size
        self.canvas.itemconfig(
            self.window_id,
            height=self.scrollable_frame.winfo_reqheight()
        )

        # Update scrollregion
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
