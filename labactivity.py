import sys

import tkinter as tk
from tkinter import N, S, E, W, NSEW, NS, NW, EW
from tkinter import SOLID, SUNKEN, RAISED, X
import re

import displaystudents
import base
import utility
import labpages


class LabActivitiesFrame(tk.LabelFrame):
    def __init__(self, root, *args, **kwargs):
        super().__init__(root, *args, **kwargs)
        self.configure(borderwidth = 4, relief = RAISED, width = root.master.screenWidth,
                       text="LabActivitiesFrame", height = root.master.screenHeight-60)
        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=1)

        self.root = root
        self.update = None


        self.labs_in_chapters = base.labs(base.active_week)

        self.build_button_frame()
        self.build_user_select_frame()


    def show(self):
        base.active_week = str(self.weekBox.current()+1)
        self.user_pages.grid(column=2, row=1, padx=(25,0), pady=5, sticky=NS+W)
        self.user_select_frame.grid(column=1, row=1, padx=(5, 0), sticky=NW)
        self.display_frame.display_items()

    def lab_activities_update(self, *args):
        # self.user_pages.clear_program()
        # self.user_pages.clear_attempts()
        # self.user_pages.clear_screen()

        self.show()


    def build_button_frame(self):
        self.button_frame = tk.LabelFrame(self, borderwidth=1, relief=SOLID)
        self.button_frame.configure(text="button_frame")
        self.button_frame.rowconfigure(0, weight=1)
        self.button_frame.rowconfigure(1, weight=1)
        self.button_frame.columnconfigure(0, weight=1)
        self.button_frame.grid(column=0, row=1, padx=(10, 5), sticky=NW)

        self.weekBox = utility.WeekBox(self.button_frame, on_change=self.week_changed)
        self.weekBox.pack(pady=(25, 5))

        self.sort_order_frame = utility.SortOrder(self.button_frame)
        self.sort_order_frame.pack(fill=X, pady=15)

        self.change_folder_frame = utility.ChangeFolders(self.button_frame)
        self.change_folder_frame.pack(fill=X, pady=5)

        self.lab_activities_exit_btn = tk.Button(self.button_frame,
                                                 text="Quit",
                                                 command=sys.exit)
        self.lab_activities_exit_btn.pack(fill=X, pady=(15, 0))

    def build_user_select_frame(self):
        # self.user_pages = labpages4.UserLabPages(self, base.active_week)

        '''
        self.user_select_frame = tk.LabelFrame(self)
        self.user_select_frame.configure(text="user_select_frame")
        self.user_select_frame.rowconfigure(0, weight=1)
        self.user_select_frame.rowconfigure(1, weight=1)
        self.user_select_frame.rowconfigure(2, weight=1)
        self.user_select_frame.columnconfigure(0, weight=1)
        self.user_select_frame.grid(column=1, row=1, padx=(5, 0), sticky=NW)

        self.display_frame = displaystudents.DisplayStudents(self.user_select_frame, alt_display=True)
        self.display_frame.grid_columnconfigure(0, weight=1)
        self.display_frame.on_student_selected = self.user_pages.new_student
        self.display_frame.add_column = self.lab_activities_column_name
        self.display_frame.add_value = self.lab_activities_value
        self.display_frame.set_columns()
        self.display_frame.grid(column=0, row=0, padx=(5, 0), pady=(25, 0), sticky=NS + W)
        self.display_frame.vsb.grid(column=4, row=0, pady=(25, 0), sticky=NS+W)

        self.prev_next_frame = utility.PrevNextButtons(self.user_select_frame)
        self.prev_next_frame.next_student = self.next_student
        self.prev_next_frame.prev_student = self.prev_student
        self.prev_next_frame.grid(column=0, row=1, columnspan=2, padx=(15, 0), sticky=EW + N)
        '''

    def week_changed(self, *args):
        self.lab_activities_update()

    def lab_activities_column_name(self):
        return [['Lab Activities', 'Activities', False]]

    def lab_activities_value(self, **kwargs):
        if 'student' in kwargs:
            key = kwargs['student']
        else:
            return ''
        value_percent = base.student.weighted_average(base.LAB_ACTIVITY)
        return base.points_format.format(value_percent), round(value_percent) == 0



    def next_student(self, *args):
        try:
            select = self.display_frame.selection()[0]  # the [0] gives the first element in items (last name)
            nextiid = self.display_frame.next(select)
            if nextiid != '':  # no nextiid = at bottom
                self.display_frame.selection_set(nextiid)
            return
        except:
            self.display_frame.selection_set((self.display_frame.items[0],))
            self.display_frame.see(self.display_frame.items[0])  # move selection into view, if necessary
            return


    def prev_student(self, *args):
        try:
            select = self.display_frame.selection()[0]
            previid = self.display_frame.prev(select)
            if previid != '':  # no previid = at top
                self.display_frame.selection_set(previid)
            return
        except:
            self.display_frame.selection_set((self.display_frame.items[-1],))
            self.display_frame.see(self.display_frame.items[-1])  # move selection into view
            return

