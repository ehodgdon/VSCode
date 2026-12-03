from tkinter import N, NSEW
from tkinter import END
from tkinter import NORMAL, DISABLED
from tkinter import StringVar, IntVar, BooleanVar
from tkinter import messagebox

import base
import sys
import tkinter as tk
from tkinter import ttk

import studentframe

import students
import utility

import scrollableimage
import pyperclip

'''
Student record layout
folder
    week
        student
            chapter
                datetime               one entity for each attempt
                    program
                    feedback
                
MVC - model, view, controller Structure
UserLabPages events
    Calling Frames      Callback               Event
    --------------      -------------          -------------
    Button Frame        on_button_frame_change
                                                on_quit
                                                on_folder_changed
                                                on_sort_changed
                                                on_week_chyanged
    Student Frame       on_student_change
                                                on_student_selected
                                                on_student_right_click
                                                on_student_next
                                                on_student_prev
                                                
    
    Attempts Frame      on_attempt_change
                                                om_attempt_selected
                                                on_attempt_qui
                                                on_attempt_copy

    Program Frame       omn_program_change  
                                                on_program_buttonh_click                                                               
                                  
    Feedback Frame      <none>

Keys in variable 'state':
week
student list
student
student key
student record
chapter
attempts
attempt list
attempt
program
feedback
score
outof
title
buttons'])                               
'''


defaultItemColor = ['white', '#cccccc']
default_item_text_color = ['black', 'black']
default_heading_color = ['lawngreen', 'black']
defaultStyleName = "Custom"


class UserLabPages(ttk.Frame):
    def __init__(self, parent, active_week):
        super().__init__(parent)
        self.parent = parent

        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=0)
        # self.columnconfigure(2, weight=0)

        self.rowconfigure(0, weight=0)
        # self.rowconfigure(1, weight=1)

        self.state = {}
        self.state['week'] = active_week

        self.create_frames()

    def show(self):
        self.initialize(base.active_week)

    def create_frames(self):
        #
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        # Column 0
        #
        self.button_frame = ButtonFrame(self, self.state['week'], self.on_button_frame_change)
        self.button_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nw")
        #
        # Container
        #
        self.right_frame = ttk.LabelFrame(self, text="container frame")
        self.right_frame.grid(row=0, column=1, padx=0, pady=0, sticky="nsew")

        #
        # IMPORTANT:
        # keep weights at zero
        #
        self.right_frame.columnconfigure(0, weight=0)
        self.right_frame.columnconfigure(1, weight=0)
        self.right_frame.columnconfigure(2, weight=0)
        self.right_frame.rowconfigure(0, weight=1)
        self.right_frame.rowconfigure(1, weight=2)
        self.right_frame.grid_propagate(True)
        #
        # Student
        #
        self.student_frame = studentframe.StudentFrame(self.right_frame, self.state['week'], self.on_student_change)
        self.student_frame.grid(row=0, column=0, rowspan=1, padx=5, pady=5, sticky="nsew")
        #
        # Program
        #
        self.program_frame = ProgramFrame(self.right_frame,self.on_program_change)
        self.program_frame.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")

        #
        # Attempts
        #
        self.attempt_frame = AttemptsFrame(self.right_frame, self.state['week'],self.on_attempt_change)
        self.attempt_frame.grid(row=0, column=2, padx=5, pady=5, sticky="nsew")
        #
        # Feedback
        #
        self.feedback_frame = FeedbackFrame(self.right_frame, self.on_feedback_change)
        self.feedback_frame.grid(row=1, column=0, columnspan=3, padx=5, pady=(0, 5), sticky='nsew')


    def initialize(self, active_week: str) -> None:
        self.on_week_changed(base.active_week)



    # create event handlers
    def on_button_frame_change(self, action, value):
        print(f"Entering labpages4:UserLabPages on_button_frame_change '{action}': {value}")
        match action:
            case 'quit'  : self.on_quit_changed()
            case 'folder': self.on_folder_changed(value)
            case 'sort'  : self.on_sort_changed(value)
            case 'week'  : self.on_week_changed(value)


    # from button frame
    def on_folder_changed(self, value):
        print(f"Entering labpages4:UserLabPages on_folder_change: {value}")
        self.update_all()

    def on_quit_changed(self):
        sys.exit()

    # TODO correct sort label (switch between 'first' and 'last' as necessary)
    def on_sort_changed(self, value):
        base.sort_order_var.set((base.sort_order_var.get() + 1) % 2)
        self.state['student list'] = self.build_student_list(self.state)
        self.update_all()

    # TODO: make the argument being passed consistent '1' vs 'week 1'
    def on_week_changed(self, value):
        state = self.state
        tokens = value.split()
        if len(tokens) == 1:
            state['week'] = value
        else:
            state['week'] = tokens[1]

        all_students = base.students[state['week']]
        first_student = next(iter(all_students))

        state['student list'] = self.build_student_list(state)
        state['student'] = state['student list'][0]
        state['student key'] = state['student list'][0]['iid']   #       " ".join(state['student list'][0]['value'][0:2])
        state['student record'] = students.Student(state['week'], state['student key'])


        labfiles = all_students[first_student]['labfiles']
        state['chapter'] = str(next(iter(base.weeks[state['week']]['labs'])))
        if not labfiles:
            self.state = state
            self.update_all()
            return              # student has no lab files -- hasn't done any work
        state['chapter list'] = list(labfiles.keys())

        attempts = list(reversed(labfiles[state['chapter']]))
        if len(attempts) > 0:
            state['attempts'] = attempts
            state['attempt list'] = self.build_attempts_list(state)
            state['attempt'] = list(state['attempt list'])[0]['iid']
        else:
            state['attempts'] = None
            state['attempt list'] = None
            state['attempt'] = None



        state['title'] = self.build_program_title_line()
        state['buttons'] = self.build_program_buttons()

        # get program and feedback of the first attempt
        self.new_attempt(0)

        self.state = state
        self.update_all()

    # from students frame
    def on_student_change(self, action, value):
        print(f"Entering labpages4:UserLabPages on_student_change: '{action}': {value}")
        match action:
            case 'selected': self.on_student_selected(value)
            case 'right_click': self.on_student_right_click(value)
            case 'next': self.on_student_next(value)
            case 'prev': self.on_student_prev(value)

    def on_student_selected(self, value):
        self.new_student(value)

        self.state['title'] = self.build_program_title_line()
        self.state['buttons'] = self.build_program_buttons()

        self.update_all()
        pass

    def on_student_right_click(self, value):
        email = base.students[self.state["week"]][value]['report']['Primary email']
        pyperclip.copy(email)
        messagebox.showinfo(f"Email address copied", f"{email} was copied to clipboard")

    def on_student_next(self, index):
        index += 1
        if index >= len(self.state['student list']):
            index = 0
        self.on_student_selected(index)

    def on_student_prev(self, index):
        index -= 1
        if index < 0:
            index = len(self.state['student list'])-1
        self.on_student_selected(index)

    def new_student(self, index):
        key = self.state['student list'][index]['iid']
        self.state['student key'] = key
        self.state['student record'] = students.Student(self.state['week'], self.state['student key'])
        labfiles = base.students[self.state['week']][self.state['student key']]['labfiles']
        if self.state['chapter'] in labfiles:
            self.state['chapter'] = str(min(labfiles, key=int) )           # ensures minimum key is selected.
            attempts = list(labfiles[self.state['chapter']].keys())[::-1]                  # in reverse order newest first)
            self.state['attempts'] = attempts if len(attempts) > 0 else None
            self.state['attempt list'] = self.build_attempts_list(self.state) if len(attempts) > 0 else None
            self.state['attempt'] =  list(self.state['attempt list'])[0]['iid']

            self.new_attempt(0)
        else:
            self.reset_labfiles()


    # from attempts frame ---------------------------------------------------------------------------------------------
    def on_attempt_change(self, action, value, *args):
        print(f"Entering labpages4:UserLabPages on_attempt_change '{action}': {value} \n\t{args} ")
        match action:
            case 'quit': self.on_attempt_quit()
            case 'click': self.on_attempt_copy()
            case 'selected': self.on_attempt_selected(value)

    def on_attempt_quit(self, value):
        sys.exit()

    def on_attempt_copy(self):
        content =  self.state["program"]
        content =  "".join(content)
        pyperclip.copy(content)
        messagebox.showinfo("Source copied", f"Python source code copied to clipboard")
        return

    def on_attempt_selected(self, value):
        self.state['title'] = self.build_program_title_line()
        self.new_attempt(value)
        self.update_all()
        pass

    def new_attempt(self, index):
        if self.state['attempt list']:
            key = self.state['attempt list'][index]['iid']
            self.state['attempt'] = key
            # get program and feedback of the first attempt
            self.state["program"] = self.state['student record']['labfiles'][self.state['chapter']][self.state['attempt']]['program']
            self.state["feedback"] = self.state['student record']['labfiles'][self.state['chapter']][self.state['attempt']]['feedback']
            self.state["score"] = self.state['student record']['labfiles'][self.state['chapter']][self.state['attempt']]['score']
            self.state['outof'] = self.state['student record']['labfiles'][self.state['chapter']][self.state['attempt']]['outof']
        else:
            self.state['program'] =self.state['feedback'] = self.state['score'] = self.state['outof'] = None

    # From program code change -----------------------------------------------------------------------------------------
    def on_program_change(self, action, value):
        print(f"Entering labpages4:UserLabPages on_program_change: {value}")
        self.state['program'] = value
        match action:
            case 'button_selected': self.on_program_button_click()
        self.update_all()

    def build_program_title_line(self):
        col_headings = self.state["student record"].column_labels(base.LAB_ACTIVITY, self.state["week"])
        total = self.state['student record'].category_total(base.LAB_ACTIVITY, self.state['week'])
        student_score = self.state['student record'].cell(base.LASTNAME, total)
        
        if base.time_in_lab_total in self.state['student record']['report']:
            time_in_lab = self.state['student record'].cell(None, base.time_in_lab_total)
            title_line = f"Lab total (all) {student_score}% -- {time_in_lab} minutes"
        else:
            title_line = f"Lab total (all) {student_score}%"

        return title_line

    def build_program_buttons(self):
        labs = base.weeks[self.state["week"]]['labs']
        display_buttons = []
        col_headings = self.state["student record"].column_labels(base.LAB_ACTIVITY, self.state["week"])
        for col, btn in enumerate(labs):
            display_button = {}
            student_score = self.state['student record'].cell(base.LASTNAME, col_headings[col])
            time_col_heading = base.time_in_lab(self.state['week'], btn)
            if time_col_heading in self.state['student record']["report"]:
                time_in_lab = self.state['student record'].cell(None, time_col_heading)
                caption = f"{col_headings[col]}/{student_score} {time_in_lab} min"
            else:
                caption = f"{col_headings[col]}/{student_score}"
            display_button['text'] = caption
            display_button['state'] = NORMAL if not float(student_score) == 0 else DISABLED
            display_button['background'] = "light green" if not float(student_score) == 0 else "yellow"
            display_button['foreground'] = "black"
            display_button['command'] = lambda lab_number = str(base.weeks[self.state["week"]]["labs"][col]) : self.on_program_button_click(lab_number)
            display_buttons.append(display_button)
        return display_buttons




    def on_program_button_click(self, value):
        self.state['chapter'] = value
        labfiles = base.students[self.state['week']][self.state['student key']]['labfiles']
        self.state["attempts"] = list(labfiles[self.state['chapter']].keys())[::-1]                  # in reverse order newest first)
        self.state['attempt list'] = self.build_attempts_list(self.state) if len(self.state["attempts"]) > 0 else None
        self.new_attempt(0)
        self.update_all()
        pass

    # From feedback change (?necessary) --------------------------------------------------------------------------------
    def on_feedback_change(self, action, value):
        self.update_all()

    # Allow each frame to update itself
    def update_all(self):
        # self.after_idle(lambda: print(
        #         "self:", self.winfo_width(), self.winfo_height(),
        #        "right:", self.right_frame.winfo_width(), self.right_frame.winfo_height(),
        #         "feedback:", self.feedback_frame.winfo_width(), self.feedback_frame.winfo_height(),))
        # print(f"Entering labpages4:UserLabPages update_all")
        feedback = self.state.get('feedback')
        if feedback is not None:
            self.feedback_frame.update_view(feedback)
        self.button_frame.update_view(self.state)
        self.student_frame.update_view(self.state)
        self.attempt_frame.update_view(self.state)
        buttons = self.state.get('buttons')
        if buttons is not None:
            self.program_frame.update_button_view(buttons)
        title = self.state.get('title')
        if title is not None:
            self.program_frame.update_title_view(title)
        self.program_frame.update_view(self.state)

    def build_student_list(self, state: dict):
        items = []
        # student_keys = base.students.student_list(state['week'])
        # base.sort_order_var.set(0)
        student_keys = base.students.sort(state['week'])
        pass
        for student_key in student_keys:
            display_item = {}
            student_record = students.Student(state['week'], student_key)
            names = student_key.split()
            average = student_record.weighted_average(base.LAB_ACTIVITY, state['week'])
            lab_time = student_record.activity_time(base.LAB_ACTIVITY)

            display_item['value'] = [names[0], names[1], f'{average:5.1f}', f'{lab_time:4d}']
            if average == 0.0:
                display_item['tag'] = "highlight"
            if base.time_in_lab_total in student_record["report"]:
                lab_time =  student_record.cell(None, base.time_in_lab_total)
                display_item['value'].append(f"{lab_time:4}")
            display_item["iid"] = student_key
            items.append(display_item)
        return items

    def make_display_item(self, state, student_key):
        display_item = {}
        student_record = students.Student(state['week'], student_key)
        names = student_key.split()
        average = student_record.weighted_average(base.LAB_ACTIVITY, state['week'])
        display_item['value'] = [names[0], names[1], f'{average:5.1f}', f"{student_record.cell(None, base.time_in_lab_total):4}"]
        return display_item

    def build_attempts_list(self, state):
        labfiles = base.students[state['week']][state['student key']]['labfiles']
        items = []
        for attempt in state['attempts']:
            display_line = {}
            lab_record = labfiles[state['chapter']][attempt]
            display_score = f"{lab_record['score']}/{lab_record['outof']}"
            display_line['value'] = [str(attempt)[:-3], display_score]
            display_line["iid"] = attempt
            items.append(display_line)
        return items

    def reset_labfiles (self):
        self.state['attempt'] = ''
        self.state["attempts"] = []
        self.state["attempt list"] = []
        self.state["feedback"] = []
        self.state['program'] = []
        self.state['outof'] = ''
        self.state['score'] = ''
        self.state['title'] = ''
        self.state['buttons'] = []


class ButtonFrame(ttk.Frame):
    def __init__(self, parent: tk.Misc, active_week : str, callback) -> None:
        super().__init__(parent)
        self.parent = parent
        self.callback = callback

        self.button_frame = ttk.Frame(self.parent, borderwidth=1, relief='solid')
        self.button_frame.rowconfigure(0, weight=1)
        self.button_frame.rowconfigure(1, weight=1)
        self.button_frame.columnconfigure(0, weight=1)

        self.weekBox = utility.WeekBox(self.button_frame, on_change=self.on_week_changed)
        self.weekBox.pack(fill="x", padx = 5, pady=(15,5))

        self.sort_order_frame = utility.SortOrder(self.button_frame, on_change=self.on_sort_order_changed)
        self.sort_order_frame.pack(fill="x", padx = 5, pady=5)

        self.change_folder_frame = utility.ChangeFolders(self.button_frame, on_change=self.on_folder_changed)
        self.change_folder_frame.pack(fill="x", padx = 5, pady=5)

        self.lab_activities_exit_btn = tk.Button(self.button_frame,
                                                 text="Quit",
                                                 command=self.on_quit,)
        self.lab_activities_exit_btn.pack(fill="x", padx = 5, pady=(15, 0))

        self.button_frame.grid(column=0, row= 0, padx=(5,5), pady=(5,5), sticky="nw")

    def sort_label_changed(self, new_label):
        self.sort_order_frame.sort_order_label(new_label)

    def on_week_changed(self, event):
        self.callback('week', self.weekBox.get())

    def on_folder_changed(self):
        self.callback('folder', "new folder")

    def on_sort_order_changed(self):
        self.callback('sort', None)

    def on_quit(self):
        self.callback('quit', True)

    def update_view(self, state):
        self.button_frame.grid(column=0, row=0, padx=(10))
        self.weekBox.pack(pady=(25, 5))

class StudentFrame(ttk.LabelFrame):
    def __init__(self, parent: tk.Misc, active_week : str, callback, *args, **kwargs) -> None:
        super().__init__(parent, *args, **kwargs)
        self.parent = parent
        self.configure(text=" student_frame ", borderwidth=4, relief='solid')

        for row in [1,2,3]:
            self.grid_rowconfigure(row, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid(column=1, row=0,padx=(5,8), sticky="nw")


class AttemptsFrame(ttk.LabelFrame):
    def __init__(self, parent: tk.Misc, active_week : str, callback, *args, **kwargs) -> None:
        super().__init__(parent, *args, **kwargs)
        self.parent = parent
        self.callback = callback
        self.configure(text=" attempts frame ", borderwidth=2, relief='solid')
        for row in [1,2,3]:
            self.grid_rowconfigure(row, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.skip_on_select_flag = False

        #build frame
        self.heading = ttk.Label(self, text=" Attempts ")
        self.heading.grid(column=0, row=0, pady=(3,1), sticky='ew')

        self.columns = ['Attempt', 'Score']
        self.tree = ttk.Treeview(self, columns = self.columns, show = "headings", height = 15)
        for col in self.columns:
            self.tree.heading(col, text=col, anchor = 'center')
        self.tree.column(0,
                         width=120,
                         anchor="w",
                         stretch=False)
        self.tree.column(1,
                         width = 50,
                         anchor = 'center',
                         stretch=False)
        self.tree.bind('<<TreeviewSelect>>', self.on_attempt_selected)
        self.tree.grid(column=0, row=1, padx=5, pady=(5,0), sticky='nsew')

        self.copy_button = tk.Button(self, text="Copy to clipboard")
        self.copy_button.configure(background="light grey", command=self.on_copy_click)
        self.quit_button = tk.Button(self, text="Quit", background="light grey", command=self.on_quit)
        self.copy_button.grid(row=2, column=0, padx=5, pady=0, sticky='n'+'ew')
        self.quit_button.grid(row=3, column=0, padx=5, pady=(0,5), sticky='n'+'ew')



    def update_view(self, state):
        self.tree.delete(*self.tree.get_children())    # clear the screen
        if 'attempt list' in state:
            if state['attempt list']:
                items = state['attempt list']
                for item in items:
                    self.tree.insert('', END, item['iid'], values=item['value'])
            self.skip_on_select_flag = True
            if state['attempt']:
                self.tree.selection_set(state['attempt'])
            self.tree.after_idle(lambda: setattr(self, 'skip_on_select_flag', False))
        pass


    def on_attempt_selected(self, event):
        if self.skip_on_select_flag:
            return
        print(f"attemptframe.attempt_selected: {self.tree.selection()}")
        if not self.tree.selection():
            return  # ignore spurious trigger
        self.callback('selected', base.get_index(self.tree))

    def on_copy_click(self):
        self.callback('click', None)

    def on_quit(self):
        self.callback('quit', True)

class ProgramFrame(ttk.LabelFrame):
    def __init__(self, parent: tk.Misc, callback) -> None:
        super().__init__(parent)
        self.parent = parent
        self.callback = callback
        self.configure(text=" program frame ", borderwidth=2, relief='solid')
        self.buttons = []

        self.build()

    def build(self):
        self.grid_columnconfigure(0, weight=1)
        # self.grid_columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=0)
        self.rowconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)

        self.build_program_title()
        self.title_frame.grid(column=0, row=0, sticky='ew')

        self.build_program_text()
        self.code_frame.grid(column=0,row=1, sticky="nsew")

        self.build_program_buttons()
        self.button_frame.grid(column=0, row=2, pady=0, sticky='ew'+"ns")

    def build_program_title(self):
        self.title_frame = tk.Frame(self, borderwidth=2, relief='sunken')
        self.title_frame.grid_columnconfigure(0, weight=1)  # let label stretch within title_frame
        self.title_frame.label = tk.Label(self.title_frame, text="title_frame")
        self.title_frame.label.configure(
            font=("TkDefaultFont", 13),
            background="light gray",
            borderwidth=3,
            relief='sunken'
        )
        self.title_frame.label.grid(column=0, row=0, sticky="ew")

    def build_program_text(self):
        self.code_frame = tk.Frame(self, borderwidth=2, relief='sunken')

        # Make Text expand inside code_frame
        self.code_frame.grid_columnconfigure(0, weight=1)
        self.code_frame.grid_rowconfigure(0, weight=1)
        self.code_frame.grid_rowconfigure(1, weight=1)
        self.code_frame.grid_rowconfigure(1, weight=1)

        self.code_frame.text = tk.Text(self.code_frame, height=18, bg="bisque", font=("Consolas", 12))
        self.code_frame.text.grid(column=0, row=0,
                                  sticky="nsew")  # fills cell [3](https://pythoneo.com/tkinter-grid-sticky/)[1](https://www.pythontutorial.net/tkinter/tkinter-grid/)

        # Optional: add a vertical scrollbar that also resizes nicely
        sb = ttk.Scrollbar(self.code_frame, orient="vertical", command=self.code_frame.text.yview)
        self.code_frame.text.configure(yscrollcommand=sb.set)
        sb.grid(column=1, row=0, sticky="ns")
        self.code_frame.grid_columnconfigure(1, weight=0)

    def build_program_buttons(self):
        self.button_frame = ttk.Frame(self)
        self.button_frame.configure(borderwidth=2, relief='sunken')
        self.button_frame.grid_columnconfigure(0, weight=1)
        self.buttons = []


    def update_view(self, state):
        self.code_frame.text.delete(1.0, tk.END)
        if 'attempts' in state and state['attempts']:
            datetime_stamp = state['attempt'].strftime("%Y-%m-%d %H:%M")
            self.code_frame.text.insert(END, datetime_stamp + "\n")
            program_lines = state['program']
            self.code_frame.text.insert(END, "".join(f"{i+1:4d}. {line}" for i, line in enumerate(program_lines)))
        else:
            self.code_frame.text.insert(END, "The student has not completed any lab work for this week/chapter")

    def update_title_view(self, display_title):
        self.title_frame.label.configure(text=display_title)
        self.title_frame.label.grid(column=0, row=0, sticky="ew")


    def update_button_view(self, display_buttons):
        if display_buttons is None:
            return
        # clear existing buttons
        for btn in self.buttons:
            btn.destroy()
        self.buttons.clear()
        # reset column weights
        for i in range(5):
            self.button_frame.grid_columnconfigure(i, weight=0)
        # set column weigths for the number of buttons
        for i in range(len(display_buttons)):
            self.button_frame.grid_columnconfigure(i, weight=1)

        # create new buttons
        for col, btn in enumerate(display_buttons):
            btn = tk.Button(self.button_frame,
                            text  = btn["text"],
                            command = btn["command"],
                            state = btn["state"],
                            background = btn["background"],
                            foreground = btn["foreground"])

            btn.grid(column=col, row=0, padx= 0, sticky='ew')
            self.buttons.append(btn)




class FeedbackFrame(ttk.Frame):
    def __init__(self, parent: tk.Misc, callback) -> None:
        super().__init__(parent)
        self.parent = parent
        self.callback = None
        self.skip_on_select_flag = False
        self.build()

    def build(self):
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.scrollable_image_frame = scrollableimage.ScrollableImageFrame(self)
        self.scrollable_image_frame.grid(column=0, row=0, padx = 5, pady = 5, sticky='nsew')


    def update_view(self, feedback_bytes):
        self.skip_on_select_flag = True

        self.scrollable_image_frame.clear_images()
        if len(feedback_bytes) > 0:
           self.scrollable_image_frame.add_image(feedback_bytes, 0, 0)
        self.scrollable_image_frame.canvas.yview_moveto(0)
        self.scrollable_image_frame.after_idle(lambda: setattr(self, 'skip_on_select_flag', False))
        self.skip_on_select_flag = False
        pass

    def clear_feedback(self):
        self.scollable_image_frame.clear_images()




# ======================================================================================================================
def initialize_tkinter():
    base.root = tk.Tk()
    base.root.screenWidth = int(base.root.winfo_screenwidth())
    base.root.screenHeight = int(base.root.winfo_screenheight())
    print(f'screenWidth:{base.root.screenWidth}  screenHeight:{base.root.screenHeight}')
    base.root.geometry('{:d}x{:d}+{:d}+{:d}'.format(base.root.screenWidth, base.root.screenHeight, 0, 0))
    base.root.configure(borderwidth=2, relief="solid")
    base.root.title(base.formatted_title)
    base.root.state("zoomed")
    base.root.resizable(True, True)

    base.dir_path_var = StringVar()
    base.download_all_labs_var = BooleanVar()
    base.checkbox_submission_var = BooleanVar()
    base.checkbox_report_var = BooleanVar(value=True)
    base.course_var = StringVar()
    base.max_points_var = IntVar()
    base.maximize_window = BooleanVar(value=False)
    base.term_var = StringVar()
    base.session_var = StringVar()
    base.session_path_var = StringVar()
    base.sort_order_var = IntVar()
    base.download_directory_var = StringVar()
    base.destination_directory_var = StringVar()
    base.timeout_var = IntVar(value = 10)                                        # default timeout
    base.wait_time_var = IntVar(value = 10)                                      # default, wait time
    base.week_selected_var = StringVar()

# ======================================================================================================================
if __name__ == "__main__":
    initialize_tkinter()
    root = base.root
    root.title("Lab Pages Tab")
    root.screenWidth = int(root.winfo_screenwidth())
    root.screenHeight = int(root.winfo_screenheight())

    base.session_path = "c://users/ehodgdon/onedrive/SNHU/IT-140/zyBooks Grading/14901"
    base.students = students.Students(root, "c://users/ehodgdon/onedrive/SNHU/IT-140/zyBooks Grading/15409")
    base.students.load_student_data(base.session_path)

    base.active_week = '8'
    base.max_week = base.active_week

    root.title("Lab Pages Tab")

    root.screenWidth = root.winfo_screenwidth()
    root.screenHeight = root.winfo_screenheight()

    outer_frame = tk.LabelFrame(root, text="outer frame", borderwidth=3, relief=tk.GROOVE)
    outer_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nw")

    user_lab_pages = UserLabPages(outer_frame, base.active_week)

    user_lab_pages.configure(text="User Lab Pages")
    user_lab_pages.grid(row=0, column=0, padx=5, pady=5, sticky="nw")

    root.mainloop()
