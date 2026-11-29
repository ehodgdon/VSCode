from tkinter import VERTICAL, END, NO
from tkinter import W, EW
from tkinter import ttk
from tkinter import messagebox
import pyperclip

import base
import utility
import students

defaultItemColor = ['white', '#cccccc']
default_item_text_color = ['black', 'black']
default_heading_color = ['lawngreen', 'black']
defaultStyleName = "Custom"


class DisplayStudents(ttk.Treeview):
    def __init__(self, root, *args, **kwargs):
        self.root = root
        self.styleName = defaultStyleName
        self.headings = []
        self.columns = []
        self.items = []
        self.item_color = defaultItemColor
        self.item_text_color = default_item_text_color
        self.heading_color = default_heading_color  # background, foreground
        if 'alt_display' in kwargs:  # checks for existence of lab files that don't match record data
            self.alt_display = kwargs['alt_display']
            del kwargs['alt_display']
        else:
            self.alt_display = False

        if 'style' in kwargs:
            self.styleName = kwargs['style']
            del kwargs['style']
        ttk.Treeview.__init__(self, root, style=self.styleName + ".Treeview", **kwargs)
        self.style = ttk.Style()
        self.style.map('Treeview', foreground=self.fixed_map(self.style, 'foreground'),
                       background=self.fixed_map(self.style, 'background'))
        try:
            self.style.element_create(self.styleName + ".Treeheading.border", "from", "default")
        except:
            pass
        self.style.layout(self.styleName + ".Treeview.Heading", [
            (self.styleName + ".Treeheading.cell", {'sticky': 'nswe'}),
            (self.styleName + ".Treeheading.border", {'sticky': 'nswe', 'children': [
                (self.styleName + ".Treeheading.padding", {'sticky': 'nswe', 'children': [
                    (self.styleName + ".Treeheading.image", {'side': 'right', 'sticky': ''}),
                    (self.styleName + ".Treeheading.text", {'sticky': 'we'})
                ]})
            ]}),
        ])
        self.style.configure(self.styleName + ".Treeview.Heading",
                             background=self.heading_color[0], foreground=self.heading_color[1])
        self.configure(height=base.students.number_of_students())

        # add scrollbars to display
        self.vsb = ttk.Scrollbar(self.root, orient=VERTICAL, command=self.yview)
        self.configure(yscrollcommand=self.vsb.set)
        # list of columns: 1st element, name of column, 2nd element, heading for column
        self.fixed_columns = [['Last Name', 'Last Name', False], ['First Name', 'First name', False]]
        self.background_color = "yellow"
        self.updated_color = "lightgrey"
        self.on_student_selected = None

        # functions that can be overridden
        self.add_column = None  # assign to add additional columns to display
        self.add_value = None  # assign to add additional values to display

        self["show"] = "headings"
        self.tag_configure("highlight", background=self.background_color, foreground="black")
        self.tag_configure("updated", background=self.updated_color, foreground="black")
        self.bind("<<TreeviewSelect>>", self.student_selected)
        self.bind("<Button-3>", self.on_right_click)

    # call this function to add prev/next buttons to display
    def add_prev_next_buttons(self):
        button_frame = utility.PrevNextButtons(self.root)
        button_frame.grid(column=0, row=1, sticky=EW, padx=10)
        button_frame.next_student = self.next_student
        button_frame.prev_student = self.prev_student

    def build_header(self, added):
        header = added + ' {} - {}  Week {:d}'.format(base.course, base.session,base.students.get_active_week())
        return header

    def set_columns(self):
        columns = self.fixed_columns.copy()
        if self.add_column is not None:
            for c in self.add_column():
                columns.append(c)
        self["columns"] = [c[0] for c in columns]
        for c in columns:
            self.column(c[0], minwidth=25, width=120, anchor=W, stretch=NO)
            self.heading(c[0], text=c[1], anchor=W)

    def display_items(self):  # all displays based on student list
        # for child in self.get_children():
        #    self.delete(child)
        self.delete(*self.get_children())
        items = base.students.sort(base.active_week)
        self.configure(height=min(26, len(items)))
        index = 0
        self.items = []
        for item in items:
            base.student = students.Student(base.active_week, item)
            flag = False
            updated = False
            names = item.split()
            if self.add_value is not None:
                value, flag = self.add_value(student=item)  # returns value from report file and flag indicating 0 or not 0.
                display_item = [names[0], names[1], value]
                # if flag and self.alt_display:  # True if value is 0
                #     if 'name_list' in base.files[item][base.files.active_week]:
                #         if base.files[item][base.files.active_week]['name_list']:
                #             updated = True
            else:
                display_item = [names[0], names[1], None]
            self.items.append(display_item)
            index += 1
            if flag:
                if updated:
                    self.insert('', END, display_item, values=display_item, tag="updated")
                else:
                    self.insert('', END, display_item, values=display_item, tag="highlight")
            else:
                self.insert('', END, display_item, values=display_item)
        pass

    def fixed_map(self, style, option):
        # Fix for setting text colour for Tkinter 8.6.9
        # From: https://core.tcl.tk/tk/info/509cafafae
        #
        # Returns the style map for 'option' with any styles starting with
        # ('!disabled', '!selected', ...) filtered out.

        # style.map() returns an empty list for missing options, so this
        # should be future-safe.
        return [elm for elm in style.map('Treeview', query_opt=option) if
                elm[:2] != ('!disabled', '!selected')]
        # https://bugs.python.org/issue36468

    def item_color(self, **kwargs):
        if 'even' in kwargs:
            self.item_color[0] = kwargs['even']
        if 'odd' in kwargs:
            self.item_color[1] = kwargs['odd']
        if 'even_text' in kwargs:
            self.item_text_color[0] = kwargs['even_text']
        if 'odd_text' in kwargs:
            self.item_text_color[1] = kwargs['odd_text']
        self.tag_configure('even', background=self.item_color[0], foreground=self.item_text_color[0])
        self.tag_configure('odd', background=self.item_color[1], foreground=self.item_text_color[1])
        self.update()

    def heading_color(self, **kwargs):
        if 'bg' in kwargs:
            self.heading_color[0] = kwargs['bg']
        if 'background' in kwargs:
            self.heading_color[0] = kwargs['background']
        if 'fg' in kwargs:
            self.heading_color[1] = kwargs['fg']
        if 'foreground' in kwargs:
            self.heading_color[1] = kwargs['foreground']
        self.style.configure(self.styleName + ".Treeview.Heading",
                             background=self.heading_color[0], foreground=self.heading_color[1])
        self.update()

    def setup(self, headings, items):
        self.headings = headings
        self.columns = list(self.headings().keys())
        self.items = items
        self["show"] = "headings"
        self["columns"] = self.columns()
        for c in self.columns:
            self.heading(c, text=c, anchor=W)

    def remove_all(self):
        x = self.get_children()
        for child in x:
            self.delete(child)
        self.update()

    def student_selected(self, *args, **kwargs):
        values = self.item(self.selection()[0])['values']
        print("displaystudents:student_selected:", values)
        if self.on_student_selected is not None:
            key = values[0] + ' ' + values[1]
            base.student = students.Student(base.active_week, key)
            self.on_student_selected(base.student)

    def on_right_click(self, event):
        iid = event.widget.identify_row(event.y)
        if iid:
            row_item = event.widget.item(iid)['values']
            first_name = row_item[0]
            last_name = row_item[1]
            primary_email = base.students[base.active_week][first_name+' '+last_name]['report'][base.emailKey]
            pyperclip.copy(primary_email)
            messagebox.showinfo(f"Email address copied", f"{primary_email} was copied to clipboard")
            pass

    def next_student(self, *args):
        try:
            select = self.selection()[0]
            nextiid = self.next(select)
            if nextiid != '':
                self.selection_set(nextiid)
            return
        except:
            return

    def prev_student(self, *args):
        try:
            select = self.selection()[0]
            previid = self.prev(select)
            if previid != '':
                self.selection_set(previid)
            return
        except:
            return
