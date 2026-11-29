import sys
import tkinter as tk
from tkinter import ttk
from tkinter import N, S, E ,W, NS, NW, EW, SE, SW, NSEW
from tkinter import SOLID, GROOVE, RAISED, SUNKEN

from tkinter import VERTICAL, HORIZONTAL, CURRENT, NORMAL
from tkinter import IntVar, BooleanVar
from tkinter import font as TkFont

import csv
import os
from typing import Any, Optional

import base
import students
import labpages
import traceback

import utility

lab_participation_headings = ['Lab Averages', 'Participation Averages']
show_points_label = {False: 'Participation as pts', True: 'Participation as %'}


LIGHT_YELLOW = "#fff9c4"  # soft light yellow
WHITE = "#ffffff"



class LateAssignmentsFrame(ttk.LabelFrame):
    def __init__(self, parent: tk.Misc, *, week:Optional[str] = None, **frame_kwargs: Any):
        if week is None:
            week = base.active_week

        super().__init__(parent, **frame_kwargs)
        self.configure(borderwidth=4, relief=RAISED, text="LateAssignmentsFrame")
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=1)


        self.students = base.students

        self.parent = parent
        self.week = week
        self.iweek = int(week)
        self.frame_width = 45 + 10 * self.iweek
        self.expanded_student = True
        self.font = TkFont.Font(family='Arial', size=10)
        # TODO implement participation display (part of button box)
        self.set_pattern(base.LAB_ACTIVITY)
        self.define_colors()

        self.expand_flag = {}
        for stu in self.students.student_list(self.week):
            self.expand_flag[stu] = {False}
        pass

        self.userpage = labpages.UserLabPages(self, self.week)
        # self.userpage.configure(text = "User Lab Pages")
        self.userpage.show()
        self.userpage.grid(row=1, column=2, padx=5, pady=5, sticky=NSEW)
        self.userpage.grid_remove()

        self.pattern_var = IntVar()
        self.pattern_var.trace_add('write', self.change_pattern)
        self.late_points_var = BooleanVar()
        self.late_points_var.set(True)
        self.show_points_flag = self.late_points_var.get() == 0

        self.build()

        self.grid(column=1, row=3, sticky=NW, padx=10, pady=10)


    def build(self):
        self.build_body_frame(self)
        self.buildLateAssignmentButtons(self)
        pass

    def populate(self):
        self.body_text.text.delete("1.0", "end")

        row_index = 0
        for stu in self.students.student_list(self.week):

            self.student = students.Student(self.week, stu)
            first_name = self.student['report'][base.firstKey]
            last_name  = self.student['report'][base.lastKey]
            tag = "even" if row_index % 2 != 0 else "odd"
            indicator = '-' if self.expanded_student else '+'
            self.body_text.text.insert("end", indicator, self.set_tag(row_index, False, "toggle"))
            self.body_text.text.insert("end", f"\t{first_name}\t{last_name}\t", self.set_tag(row_index, False))

            for col in range(self.iweek, 0, -1):
                average = self.student.weighted_average("Lab", str(col))
                # see if value has changed since previous weeks
                if col != self.iweek:
                    try:
                        flag = any(x < average for x in [students.Student(str(row), stu).weighted_average("Lab", str(col))
                                                     for row in range(self.iweek - 1, col-1, -1)])
                    except KeyError:
                        flag = False
                else:
                    flag = False
                tag = f"avg_{row_index}_{col}"
                self.body_text.text.insert("end", f"\t{average:4.1f}", self.set_tag(row_index, flag, "program", "modify", tag))

            self.body_text.text.insert("end", "\n")
            row_index += 1

            # show previous weeks if
            if self.expand_flag[stu] == True:
                for row in range(self.iweek-1, 0, -1):
                    stu2 = students.Student(str(row), stu)
                    ntabs = 3 + self.iweek-row              # 3 for name, 1 more for each row down
                    self.body_text.text.insert("end", "\t"*ntabs, self.set_tag(row_index, False))
                    for wk in range(row, 0, -1):
                        average = stu2.weighted_average("Lab", str(wk))
                        self.body_text.text.insert("end", f"\t{average:4.1f}", self.set_tag(row_index, False))
                    self.body_text.text.insert("end", "\n")
                    row_index += 1

        pass

    def build_header_text(self):
        tabs = 2 + self.iweek // 2
        self.body_heading_text.insert("end", '\t' * tabs + lab_participation_headings[0] + '\n')
        self.body_heading_text.insert("end", '\t  Last name\tFirst name\t')
        for i in range(self.iweek, 0, -1):
            self.body_heading_text.insert("end", f"\t Wk {i:d}")
        self.body_heading_text.insert("end", '\n')



    def build_body_frame(self, parent):
        # TODO refine heading (cover scrollbar)
        self.body_frame = tk.LabelFrame(parent, borderwidth=2, relief=SOLID, text="body_frame")
        self.build_body_heading(self.body_frame)
        self.build_body_text(self.body_frame)
        self.build_body_buttons(self.body_frame)
        self.body_frame.grid(column=0, row=1, sticky=NW, padx=15, pady=(0,5))

    def build_body_text(self, parent):
        self.body_text = tk.Frame(parent)
        self.body_text.columnconfigure(0, weight=1)
        self.body_text.rowconfigure(2, weight=1)

        self.body_text.vsb = ttk.Scrollbar(self.body_text,
                                           orient=VERTICAL)
        self.body_text.text = tk.Text(self.body_text,
                                       bg="lightgrey",
                                       borderwidth=0,
                                       yscrollcommand=self.body_text.vsb.set,
                                       width = self.frame_width,
                                       wrap="none",
                                       font = self.font)
        self.body_text.text.configure(tabs = self.build_main_tab_line())
        self.body_text.text.bind("<Enter>", self.show_arrow_cursor)
        self.body_text.text.bind("<Leave>", self.show_default_cursor)
        self.body_text.text.tag_bind("toggle", "<Button-1>", self.on_toggle_click)
        self.body_text.text.tag_bind("program", "<Button-1>", self.on_value_click)
        # self.body_text.text.tag_bind("modify", "<Button-2>", self.on_right_click)
        self.body_text.text.tag_bind("modify", "<Button-3>", self.on_right_click)

        self.body_text.text.tag_configure("odd", background=LIGHT_YELLOW, rmargin=self.frame_width)
        self.body_text.text.tag_configure("even", background=WHITE, rmargin=self.frame_width)
        self.body_text.text.tag_configure("alert-even", foreground = self.font.item_alert_even_color[0],
                                                         background = self.font.item_alert_even_color[1])
        self.body_text.text.tag_configure("alert-odd", foreground = self.font.item_alert_odd_color[0],
                                                        background = self.font.item_alert_odd_color[1])
        self.body_text.text.tag_configure("toggle")
        self.body_text.text.tag_configure("program")
        self.body_text.text.tag_configure("modify")

        self.body_text.vsb.config(command=self.body_text.text.yview)
        self.body_text.vsb.grid(column=2, row=2, sticky=NS)
        self.body_text.text.grid(column=0, row=2, sticky=NW, padx=5, pady=(0,5))
        self.body_text.grid(column=0, row=1, sticky=NW, padx=5, pady=(0,5))

    def build_body_heading(self, parent):
        self.body_heading_frame = tk.Frame(parent)
        self.body_heading_text = tk.Text(self.body_heading_frame,
                                    bg=self.font.heading_color[0],
                                    fg=self.font.heading_color[1],
                                    width=self.frame_width,
                                    height=2,
                                    font=self.font,
                                    wrap="none",
                                    borderwidth=0)
        self.body_heading_text.configure(tabs = self.build_header_tab_line(), state=NORMAL)
        self.build_header_text()
        self.body_heading_text.grid(row=0, column=0, columnspan=2, sticky=NW)
        self.body_heading_frame.grid(column = 0, row=0, padx=5, pady=(5,0), sticky = N+EW)
        
    def build_body_buttons(self, parent):
        self.body_button_frame = tk.Frame(parent)
        self.body_button_frame.columnconfigure(0, weight=1)
        self.body_button_frame.columnconfigure(1, weight=1)
        self.body_button_collapse = tk.Button(self.body_button_frame, text="Collapse All", command=self.on_collapse_all)
        self.body_button_expand = tk.Button(self.body_button_frame, text="Expand All", command=self.on_expand_all)
        self.body_button_expand.grid(column=0, row=0, sticky=N+EW)
        self.body_button_collapse.grid(column=1, row=0, sticky=N+EW)
        self.body_button_frame.grid(column=0, row=2, sticky=N+EW)

    def buildLateAssignmentButtons(self, parent):
        self.lateBtnFrame = tk.Frame(parent)
        self.lateBtnFrame.grid_columnconfigure(0, minsize=55)
        self.lateBtnFrame.grid_columnconfigure(1, minsize=55)
        self.lateFolderBtn = utility.ChangeFolders(self.lateBtnFrame)
        self.lateFolderBtn.grid(column=0, row=0, sticky=EW + N)

        self.lateQuitBtn = tk.Button(self.lateBtnFrame, text="     Quit      ", command=sys.exit)
        self.lateQuitBtn.grid(column=3, row=0, padx=(50, 0), sticky=EW + N)

        self.late_show_points_btn = tk.Button(self.lateBtnFrame,
                                              text=base.show_points_label[self.late_points_var.get()],
                                              command=self.show_points_fcn)
        self.late_show_points_btn.grid(column=1, row=0, sticky=E + N)

        lateBtnFrame2 = tk.Frame(self.lateBtnFrame, borderwidth=1, relief=SOLID)
        tk.Radiobutton(lateBtnFrame2, text='Lab Activity', padx=10, variable=self.pattern_var, value=0).pack(anchor=W)
        tk.Radiobutton(lateBtnFrame2, text='Participation', padx=10, variable=self.pattern_var, value=1).pack(anchor=W)
        lateBtnFrame2.grid(column=2, row=0)

        self.grid(column=5, row=5)


    def build_header_tab_line(self):
        tabstr = [20, 125, tk.LEFT]
        for i in range(0, base.MAX_NUMBER_OF_WEEKS):
            tabstr.append(350 + 55 * i)
            tabstr.append(tk.RIGHT)
        tabstr.append(350 + 7 * 55 + 25)
        tabstr.append(tk.RIGHT)
        return tuple(tabstr)

    def build_main_tab_line(self):
        tabstr = [20, 125, tk.LEFT]
        for i in range(0, 8):
            tabstr.append(350 + 55*i)
            tabstr.append(tk.RIGHT)
        return tabstr

    def define_colors(self):
        self.font = TkFont.Font(family='Arial', size=10)
        self.font.heading_color = ['lawngreen', 'black']
        self.font.item_text_even_color = ['black', 'white']
        self.font.item_text_odd_color = ['black', 'lightyellow']
        self.font.item_alert_even_color = ['red', self.font.item_text_even_color[1]]
        self.font.item_alert_odd_color = ['red', self.font.item_text_odd_color[1]]
        self.font.item_text_tags = [self.font.item_text_even_color, self.font.item_text_odd_color]
        self.font.item_alert_tags = [self.font.item_alert_even_color, self.font.item_alert_odd_color]
        self.font.item_text = [self.font.item_text_even_color, self.font.item_text_odd_color]

    def set_pattern(self, new_pattern):
        self.pattern = new_pattern

    def change_pattern(self):
        # TODO Implement this and other button box widgets
        if self.pattern == base.PARTICIPATION_ACTIVITY:
            self.pattern = base.LAB_ACTIVITY
        else:
            self.pattern = base.PARTICIPATION_ACTIVITY

            def show_arrow_cursor(self, event):
                event.widget.configure(cursor="arrow")

    def set_tag(self, counter, flag=False, *extras):
        tags = [["odd", "even"], ["alert-odd", "alert-even"]]
        value = tags[flag][counter % 2],
        if len(extras) > 0:
            value = value + extras              # add two tuples
        return value

    def show_default_cursor(self, event):
        event.widget.configure(cursor="")

    def show_arrow_cursor(self, event):
        event.widget.configure(cursor="arrow")

    def show_points_fcn(self):
        lbl = self.late_show_points_btn.configure()['text'][4]
        self.show_points_flag = lbl[-1] != '%'
        if self.show_points_flag:
            self.late_show_points_btn.configure(text=base.show_points_label[True])
            self.late_points_var.set(True)
        else:
            self.late_show_points_btn.configure(text=base.show_points_label[False])
            self.late_points_var.set(False)
        self.populate()


    def on_toggle_click(self, event):
        text = event.widget
        y = event.y
        x1 = text.index(f"@20,{y}")
        x2 = text.index(f"@125,{y}")
        x3 = text.index(f"@350,{y}")

        value1 = text.get(x1, x2).strip()
        value2 = text.get(x2, x3).strip()
        key = value1 + ' ' + value2
        self.expand_flag[key] = not self.expand_flag[key]

        self.populate()

    def on_right_click(self, event):
        # TODO implement this write csv file
        text = event.widget
        index = text.index(f"@{event.x},{event.y}")
        for tag in text.tag_names(index):
            if tag.startswith("avg_"):
                _,row,col = tag.split("_")
                row = int(row)+1
                col = int(col)
                break

        number_of_lines = int(text.index("end").split(".")[0]) - 1
        if row >= number_of_lines:          # ignore any clicks outside the display region
            return
        line = text.get('{:d}.1'.format(row), '{:d}.1 lineend'.format(row))
        if not line:
            return
        tokens = line.split('\t')
        char = tokens[0].strip()
        student = (tokens[1], tokens[2])
        expanded = char == "-"

        week = col

        print(f"<on_right_click> row:{row} col:{col} number of lines: {number_of_lines} student:{student}")
        return "break"

    def rewrite_csv_file(self, filename, student, changes):
        print('<rewrite_csv_file> ', filename, '\n\t', student, '\n\t', changes)
        tokens = filename.split('.')  # rename current .csv file to .old
        start = 0
        tokens[-1] = 'ol{:d}'.format(start)
        old_file_name = '.'.join(tokens)
        while os.path.exists(old_file_name):
            old_file_name = '.'.join(tokens)
            start += 1
            tokens[-1] = 'ol{:d}'.format(start)
        os.rename(filename, old_file_name)

        counter = 0
        with open(old_file_name, 'r', newline='') as csv_infile:
            reader = csv.DictReader(csv_infile)
            fields = reader.fieldnames  # obtain keys from original file
            with open(filename, 'w', newline='') as csv_outfile:  # newline prevents extra blank line in output file
                writer = csv.DictWriter(csv_outfile, fieldnames=fields)
                writer.writeheader()
                for row in reader:
                    counter += 1
                    if row[base.firstKey] == student[1] and row[base.lastKey] == student[0]:
                        for k in changes:  # replace old data with data from current week
                            row[k] = changes[k]
                    writer.writerow(row)
            # print('new file: ', filename)


    def map_click(self, event):
        text = event.widget
        index = text.index(f"@{event.x},{event.y}").split(".")
        row = int(index[0])
        col = int(index[1])

        for tag in text.tag_names(index):
            if tag.startswith("avg_"):
                _,row,col = tag.split("_")
                break

        number_of_lines = int(text.index("end").split(".")[0]) - 1
        if row >= number_of_lines:          # ignore any clicks outside the display region
            return
        line = text.get('{:d}.1'.format(row), '{:d}.1 lineend'.format(row))
        if not line:
            return
        tokens = line.split('\t')
        char = tokens[0].strip()
        student = (tokens[1], tokens[2])
        expanded = char == "-"
        if col in [0, 1, 2]:
            if expanded:
                self.refresh_students()
            else:
                self.refresh_students(student)
            chapter = -1
            return (row, chapter)
        else:                               # clicked somewhere else
            current_week = base.active_week         # first column of averages is for this week
            pass



    def on_value_click(self, event):
        text = event.widget
        index = text.index(f"@{event.x},{event.y}")
        text_line = text.get(f"{index} linestart", f"{index} lineend")
        tokens = text_line.split('\t')
        print(index)
        print(tokens)
        value_line =  text.get(f"{index} wordstart", f"{index} lineend")
        print(value_line)
        selected_week = len(value_line.split('\t'))
        print(f"selected week: {selected_week}")

        student_key = tokens[1] + ' ' + tokens[2]
        base.active_week = str(selected_week)

        self.userpage.grid()
        student = students.Student(str(selected_week), student_key)
        self.userpage.labs = base.weeks[str(selected_week)]['labs']
        self.userpage.current_week = str(selected_week)

        try:
            self.userpage.new_student( student)
        except SystemExit as ex:
            print("return from userpage.new_student\n",ex)
            traceback.print_exc()


    def on_collapse_all(self):
        self.expand_flag = {stu: False for stu in self.expand_flag}
        self.populate()
        return

    def on_expand_all(self):
        self.expand_flag = {stu: True for stu in self.expand_flag}
        self.populate()
        return


