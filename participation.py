import sys

import tkinter as tk
from tkinter import SOLID, X
from tkinter import W, NS, NSEW
from tkinter import ttk

import displaystudents
import base
import students
import utility

# TODO: ON command show individual participation score.
class ParticipationFrame(ttk.Frame):
    def __init__(self, root, *args, **kwargs):
        tk.Frame.__init__(self, root, *args, **kwargs)
        # self.configure(borderwidth=2, relief=SOLID)
        self.root = root
        self.grid_propagate(False)
        self.grid(column=0, row=0, sticky=NSEW)

        self.build_button_frame(self)
        self.build_participation_heading()

        self.display_frame = displaystudents.DisplayStudents(self)

        self.display_frame.add_column = self.participation_column_name
        self.display_frame.add_value = self.participation_value
        self.display_frame.set_columns()
        self.display_frame.grid(column=2, row=1, padx=(25, 0))
        self.display_frame.vsb.grid(column=4, row=1, sticky=NS + W)

        base.max_points_var.trace_add('write', self.participation_update)
        base.week_selected_var.trace_add("write", self.participation_update)
        base.sort_order_var.trace_add("write", self.participation_update)
        base.dir_path_var. callback = base.dir_path_var.trace_add("write", self.participation_dir_path_update)

    def show(self):
        self.participation_update()

    def participation_dir_path_update(self, *args):
        print('<participation_dir_path_update>', base.dir_path_var.get())
        self.participation_update(*args)

    def participation_update(self, *args):
        # self.weekBox.update_list(static.report_data.week_names())
        # self.build_button_frame(self)
        self.build_participation_heading()
        self.display_frame.display_items()

    def participation_column_name(self):
        return [['Participation', 'Part score', False]]

    def participation_value(self, **kwargs):
        if 'student' in kwargs:
            key = kwargs['student']
        else:
            return ''
        base.student = students.Student(base.active_week, key)
        value_percent = base.student.weighted_average(base.PARTICIPATION_ACTIVITY)
        value = base.max_points_var.get() * value_percent / 100.0
        return (base.points_format.format(value), round(value_percent) != 100)

    def build_button_frame(self, root):
        self.button_frame = tk.Frame(self, borderwidth=0, relief=SOLID)

        self.weekBox = utility.WeekBox(self.button_frame)
        self.weekBox.pack(pady=(25, 5))

        self.max_points = utility.MaxPoints(self.button_frame)
        self.max_points.pack(fill=X, pady=(5, 5))

        self.sort_order_frame = utility.SortOrder(self.button_frame)
        self.sort_order_frame.pack(fill=X, pady=15)

        self.change_folder_frame = utility.ChangeFolders(self.button_frame)
        self.change_folder_frame.pack(fill=X, pady=5)

        self.participationExitBtn = tk.Button(self.button_frame,
                                              text="Quit", command=sys.exit)
        self.participationExitBtn.pack(fill=X, pady=(15, 0))
        self.button_frame.grid(column=0, row=1, sticky=NS + W)

    def build_participation_heading(self):
        head = 'Participation  ' + base.course().upper() + ' - ' + base.session() + '  Week {:s}'.format(
            (base.active_week))
        tk.Label(self, text=head, font="Helvetica 15").grid(column=0, row=0, pady=(5, 15),
                                                            columnspan=3, sticky=NSEW)
