import sys
from tkinter import VERTICAL, END, NO
from tkinter import W, EW, NW, NSEW, HORIZONTAL, VERTICAL
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import inspect
import pyperclip

import base
import utility
import students

defaultItemColor = ['white', '#cccccc']
default_item_text_color = ['black', 'black']
default_heading_color = ['lawngreen', 'black']
defaultStyleName = "Custom"


class StudentFrame(ttk.LabelFrame):
    def __init__(self, parent: tk.Misc, active_week : str, callback) -> None:
        super().__init__(parent)
        self.configure(text="Student Frame")
        self.parent = parent
        self.callback = callback
        self.styleName = defaultStyleName
        self.headings = []
        self.columns = []
        self.items = []
        self.item_color = defaultItemColor
        self.item_text_color = default_item_text_color

        self.skip_on_select_flag = False

        self.style = ttk.Style()
        self.style.theme_use("clam")    # ensures heading colors work
        self.heading_color = default_heading_color  # background, foreground

        # apply heading colors
        self.style.configure(self.styleName + ".Treeview.Heading",
                             background=self.heading_color[0],
                             foreground=self.heading_color[1])
        self.style.map(self.styleName + ".Treeview", ...)




        # Keep default layout
        default_layout = self.style.layout("Treeview.Heading")
        self.style.layout(self.styleName + ".Treeview.Heading", default_layout)

        self.treeview = ttk.Treeview(self, style=self.styleName + ".Treeview", show = "headings")
        self.treeview.configure(height=base.students.number_of_students())

        # add scrollbars to display
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.treeview.yview)
        self.treeview.configure(yscrollcommand=self._toggle_vscrollbar)

        # list of columns: 1st element, name of column, 2nd element, heading for column
        self.fixed_columns = [['Last Name', 'Last Name', False],
                              ['First Name', 'First name', False],
                              ['Lab Activities', 'Activities', False],
                              ['Total time (min)', 'Time', False]]
        self.set_columns()

        self.treeview.tag_configure("highlight", background="yellow", foreground="black")
        self.treeview.tag_configure("updated", background="lightgrey", foreground="black")

        self.treeview.bind("<<TreeviewSelect>>", self.student_selected)
        self.treeview.bind("<Button-3>", self.on_right_click)

        self.add_prev_next_buttons()
        self.treeview.grid(column=0, row=0, padx=(5,5), pady=(5,5), sticky=NW)

        (tk.Label(self, text = "Right click to copy student's email address to clipboard",font="Helvetica 8").
                grid(column=0, row=3, padx=(5,5), pady=(0,2), sticky=EW))
        self.vsb.grid(column=1, row=0, sticky="ns")

        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

    # call this function to add prev/next buttons to display
    def add_prev_next_buttons(self):
        button_frame = utility.PrevNextButtons(self)
        button_frame.grid(column=0, row=2, sticky=EW, padx=10)
        button_frame.next_student = self.next_student
        button_frame.prev_student = self.prev_student

    def set_columns(self):
        column_widths = [120, 120, 70, 70]
        columns = self.fixed_columns.copy()
        self.treeview["columns"] = [c[0] for c in columns]
        for idx, c in enumerate(columns):
            self.treeview.column(c[0], minwidth=25, width=column_widths[idx], anchor=W, stretch=NO)
            self.treeview.heading(c[0], text=c[1], anchor=W)

    def update_view(self, state):
        self.treeview.delete(*self.treeview.get_children())    # clear the screen
        items = state['student list']
        for item in items:
            if 'tag' in item:
                self.treeview.insert('', END, item['iid'], values=item['value'], tag=item["tag"])
            else:
                self.treeview.insert('', END, item['iid'], values=item['value'])
        self.skip_on_select_flag = True
        self.treeview.selection_set(state['student key'])
        self.treeview.after_idle(lambda: setattr(self, 'skip_on_select_flag', False))
        pass

    def remove_all(self):
        x = self.treeview.get_children()
        for child in x:
            self.treeview.delete(child)
        self.update()

    def _toggle_vscrollbar(self, first, last):
        """Show scrollbar only when needed."""
        if float(first) <= 0.0 and float(last) >= 1.0:
            # All content visible → hide scrollbar
            self.vsb.grid_remove()
        else:
            # Content clipped → show scrollbar
            self.vsb.grid()
        self.vsb.set(first, last)

    def get_index(self, selection):
        return self.tree.index(selection)

    def student_selected(self, *args, **kwargs):
        if self.skip_on_select_flag:
            return
        print(f"studentframe.student_selected: {self.treeview.selection()}")
        if not self.treeview.selection():
            return  # ignore spurious trigger
        self.callback('selected', base.get_index(self.treeview))

    def on_right_click(self, event):
        self.callback('right_click', event.widget.identify_row(event.y))

    def next_student(self, *args):
        print(f'studentframe.next_student  {args}  {args}')
        self.callback("next", base.get_index(self.treeview))

    def prev_student(self, *args):
        print(f'studentframe.prev_student  {args}  {args}')
        self.callback("prev", base.get_index(self.treeview))