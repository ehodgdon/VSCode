import tkinter as tk
from tkinter import LEFT, X, W
from tkinter import SOLID
from tkinter import ttk

import _tkinter

import base
import students


class PrevNextButtons(tk.Frame):
    def __init__(self, root, *args, **kwargs):
        tk.Frame.__init__(self, root, *args, **kwargs)
        self.configure(borderwidth=1, relief=SOLID)
        tk.Button(self, text="<Prev", command=self._previous_student).pack(side=LEFT, fill=X, expand=1)
        tk.Button(self, text="Next>", command=self._next_student).pack(side=LEFT, fill=X, expand=1)
        self.next_student = None  # calling program needs to set these two variables
        self.prev_student = None

    def _previous_student(self):
        if self.prev_student is not None:
            self.prev_student()

    def _next_student(self):
        if self.next_student is not None:
            self.next_student()


class SortOrder(tk.Button):
    def __init__(self, root, *args, **kwargs):
        if 'on_change' in kwargs:
            self.on_change = kwargs['on_change']
            del kwargs['on_change']
        else:
            self.on_change = self.on_sort_button_press
        tk.Button.__init__(self, root, *args, **kwargs)
        self.configure(command=self.on_change)
        self.root = root
        self.refresh = None
        base.sort_order_var.set(base.LASTNAME)
        self.static_text = "Press to sort by "
        self.button_text = ['last name', 'first name']
        self.on_sort_button_press()


    def on_sort_button_press(self, *args, **kwargs):
        self.configure(text=self.static_text + self.button_text[base.sort_order_var.get()])
        base.sort_order_var.set((base.sort_order_var.get() + 1) % 2)
        if self.refresh is not None:
            self.refresh()

    def sort_order_label(self, new_label):
        self.configure(text=new_label
                       )


class ChangeFolders(tk.Button):
    def __init__(self, root, *args, **kwargs):
        self.root = root
        if 'on_change' in kwargs:
            self.on_change = kwargs['on_change']
            del kwargs['on_change']
        else:
            self.on_change = self.on_internal_folder_change
        tk.Button.__init__(self, root, *args, **kwargs)
        self.configure(text="Change folders", command=self.on_change)

    def on_internal_folder_change(self, *args):
        # print('<view:on_folder_change>')
        base.session = None
        base.course = None
        base.term = None
        # base.program_name, cmd_path, base.username, base.password = base.get_command_line()
        base.session_path_var.set(base.find_directory(None))
        base.set_course_parameters(base.session_path_var.get())
        base.students = students.Students(base.root, base.session_path_var.get())
        # base.dir_path_var.set(new_dir_path)
        base.students.load_student_data(base.session_path_var.get())
        pass

class WeekBox(ttk.Combobox):
    def __init__(self, root, *args, **kwargs):
        if 'on_change' in kwargs:
            self.on_change = kwargs['on_change']
            del kwargs['on_change']
        else:
            self.on_change = self.on_week_change
        ttk.Combobox.__init__(self, root, *args, **kwargs)

        self.option_add('*TCombobox*Listbox.selectBackground', 'blue')
        self.option_add('*TCombobox*Listbox.selectForeground', 'black')
        self.week_names = [x for x in base.week_names() if x.split()[1] <= base.max_week]
        self.configure(state="readonly", justify="right", values=self.week_names)
        self.bind("<<ComboboxSelected>>", self.on_change)
        self.current(int(base.active_week) - 1)

    def on_week_change(self, *args):
        base.active_week = str(self.current() + 1)
        base.week_selected_var.set(self.week_names[self.current()])
        self.update()
        # self.current(base.current_week.files.active_week - 1)
        # if self.on_change is not None:
        #     self.on_change(

    def update_list(self, new_list):
        self.configure(values=new_list)
        self.current(len(new_list) - 1)

    def refresh(self):
        self.current(int(base.active_week) - 1)


class Threshold(tk.Frame):
    def __init__(self, root, *args, **kwargs):
        tk.Frame.__init__(self, root, *args, **kwargs)
        self.root = root
        self.on_change = None
        self.threshold_var = tk.DoubleVar(value=base.DEFAULT_THRESHOLD)
        self.threshold_var.trace_add('write', self.threshold_var_changed)
        tk.Label(self, text='Threshold', anchor=W).pack(pady=(15, 0))
        self.threshold = tk.Entry(self, textvariable=self.threshold_var)
        self.threshold.pack(padx=(10, 2))

    def threshold_var_changed(self, var, index, mode):
        try:
            value = self.threshold_var.get()
            if isinstance(value, float):
                print('<threshold_var changed>', self.threshold_var.get())
                if self.on_change is not None:
                    self.on_change('Threshold')
        except tk.TclError:
            pass


class MaxPoints(tk.Frame):
    def __init__(self, root, *args, **kwargs):
        tk.Frame.__init__(self, root, *args, **kwargs)
        base.max_points_var.set(base.default_participation_points)
        base.max_points_var.trace_add('write', self.new_points)
        ttk.Label(self, text="Max points").pack(side=LEFT, fill=X, expand=1)
        self.entry = ttk.Entry(self, width=10, textvariable=base.max_points_var)
        self.entry.pack(side=LEFT, fill=X, expand=1)

    def new_points(self, *args):
        try:  # IntVar() will throw an error on a blank input
            value = base.max_points_var.get()
        except _tkinter.TclError:
            value = 0
        print('new points: ', value)

    def get_points(self):
        return base.max_points_var.get()

