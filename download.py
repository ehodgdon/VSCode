
import sys
import tkinter as tk
from tkinter import END, SINGLE, MULTIPLE
from tkinter import IntVar, BooleanVar, StringVar
from tkinter import N, S, E, W, NE, NW, EW, NS, NSEW
from tkinter import NORMAL, DISABLED
from tkinter import SOLID, X, RIGHT, LEFT
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

# import downloader
import base
import utility
from username import username_password
from students import Students
from webservices import WebServices

from selenium.webdriver.chrome.options import Options

# TODO Clean up screen -- fill in the blank fields.
# TODO cannot quit out of module

class DownloadFrame(tk.Frame):
    def __init__(self, root, *args, **kwargs):
        tk.Frame.__init__(self, root, *args, **kwargs)
        self.root = root
        self.configure(borderwidth=3, relief=SOLID)
        self.grid_propagate(True)
        self.grid(column=0, row=0, sticky=NSEW)
        # root.master.resizable(height=True, width=True)

        self.cumulative_var = IntVar(root, 1)
        self.checkbox_report = BooleanVar(root, True)
        self.checkbox_submission = BooleanVar(root, True)
        self.checkbox_only_one_week = BooleanVar(root, False)

        self.refresh()

    def refresh(self):
        self.build_button_frame(self.root)
        self.build_settings_frame()
        self.build_reporting_frame()
        self.build_user_output_frame()
        base.destination_directory_var.set(base.session_path_var.get())

    def refresh_files(self, *args):
        save_active_week = base.files.active_week
        self.get_files_btn.configure(state=DISABLED)
        base.files.active_week = save_active_week
        self.refresh()

    def build_button_frame(self, root):
        self.downloads_button_frame = ttk.Frame(self, borderwidth=0, relief=SOLID)

        self.get_files_btn = tk.Button(self.downloads_button_frame, text='Refresh files',
                                       command=self.refresh_files, state=NORMAL)
        self.get_files_btn.pack(fill=X, expand=1)

        self.change_folder_frame = utility.ChangeFolders(self.downloads_button_frame)
        self.change_folder_frame.pack(fill=X, expand=1)

        tk.Button(self.downloads_button_frame, text='Quit', command=sys.exit).pack(fill=X, expand=1)

        self.downloads_button_frame.grid(column=0, row=0, rowspan=1, sticky=NS + W)

    def build_settings_frame(self):
        settings_frame = ttk.LabelFrame(self, text=' Settings', labelanchor=N, borderwidth=1, relief=SOLID)

        tk.Label(settings_frame, text='File Identification').grid(column=0, row=0, columnspan=2, sticky=N + EW)

        tk.Label(settings_frame, text='Course prefix ').grid(column=0, row=1, sticky=E)
        settings_course_prefix = tk.Entry(settings_frame, textvariable=base.course_var, width=30)
        settings_course_prefix.grid(column=1, row=1, padx=(0, 10), sticky=W)

        tk.Label(settings_frame, text='Download Directory ').grid(column=0, row=2, sticky=E)
        settings_download_directory = tk.Entry(settings_frame, textvariable=base.download_directory_var,
                                               width=30)
        settings_download_directory.grid(column=1, row=2, padx=(0, 10), sticky=W)

        tk.Label(settings_frame, text='Destination Directory ').grid(column=0, row=3, sticky=E)
        directory_frame = tk.Frame(settings_frame)
        settings_destination_directory = tk.Entry(directory_frame, textvariable=base.destination_directory_var,
                                                  width=36)
        settings_destination_directory.pack(side=LEFT)
        tk.Label(directory_frame, text='/ + week').pack(side=LEFT)
        directory_frame.grid(column=1, row=3, sticky=W)

        tk.Label(settings_frame, text='Preferences').grid(column=0, row=4, columnspan=2, sticky=EW)

        tk.Label(settings_frame, text='Web timeout').grid(column=0, row=5, sticky=E)
        settings_timeout = tk.Entry(settings_frame, textvariable=base.wait_time_var, width=30)
        settings_timeout.grid(column=1, row=5, padx=(0, 10), sticky=W)

        settings_frame.grid(column=1, row=0, padx=10, pady=10)

    def build_reporting_frame(self):
        self.reporting_frame = ttk.LabelFrame(self, text=' Report & Lab Files ', labelanchor=N,
                                              height=self.winfo_screenheight())
        self.reporting_frame.grid_propagate(True)
        self.reporting_frame.grid_columnconfigure(0, weight=1)
        self.reporting_frame.grid_columnconfigure(1, weight=1)
        self.reporting_frame.grid_columnconfigure(2, weight=1)

        column1_frame = tk.Frame(self.reporting_frame)
        self.reporting_label1 = tk.Label(column1_frame, text='Report through: ')
        self.reporting_label1.grid(column=0, row=0, pady=(0, 15), sticky=NE)

        self.selection_checkboxes(column1_frame)
        column1_frame.grid(column=0, row=0, rowspan=3, sticky=NE)

        listbox_frame = tk.Frame(self.reporting_frame)
        self.reporting_listbox = tk.Listbox(listbox_frame, selectmode=SINGLE)
        self.reporting_listbox.height = len(base.weeks)
        for item in base.weeks:
            self.reporting_listbox.insert(END, base.weeks[item]['name'])
        self.reporting_listbox.selection_set(0, None)
        self.reporting_listbox.pack(side=LEFT, expand=1)

        selection_frame = tk.Frame(listbox_frame, borderwidth=1, relief=SOLID)
        tk.Radiobutton(selection_frame, text='Cumulative report',
                       variable=self.cumulative_var, value=1,
                       command=self.select).grid(column=0, row=0, sticky=NW)

        tk.Radiobutton(selection_frame, text='Specific report',
                       variable=self.cumulative_var, value=0,
                       command=self.select).grid(column=0, row=1, sticky=NW)
        selection_frame.pack()
        listbox_frame.grid(column=1, row=0, rowspan=2, sticky=W)

        tk.Button(self.reporting_frame, text='Click to Start Downloads', bg="Light yellow",
                  command=self.on_submit_btn).grid(column=0, row=3, columnspan=3, sticky=E + W)

        self.reporting_frame.grid(column=0, row=1, columnspan=2, pady=(10, 0), sticky=S + EW)

    def selection_checkboxes(self, top):
        checkbox_frame = tk.Frame(top)
        checkbox_frame.grid_propagate(True)
        tk.Label(checkbox_frame, text='Weekly Report').grid(column=0, row=0, sticky=E)
        tk.Checkbutton(checkbox_frame, variable=self.checkbox_report,
                       justify=RIGHT, onvalue=True, offvalue=False).grid(column=1, row=0, sticky=W)
        tk.Label(checkbox_frame, text="Lab files").grid(column=0, row=1, pady=(10, 0), sticky=E)
        tk.Checkbutton(checkbox_frame, variable=self.checkbox_submission,
                       justify=LEFT, onvalue=True, offvalue=False).grid(column=1, row=1, pady=(10, 0), sticky=W)
        tk.Label(checkbox_frame, text="Only specified week").grid(column=0, row=2, sticky=E)
        tk.Checkbutton(checkbox_frame, variable=self.checkbox_only_one_week,
                       justify=LEFT, onvalue=True, offvalue=False).grid(column=1, row=2, sticky=W)
        tk.Label(checkbox_frame, text="Download all labs").grid(column=0, row=3, sticky=E)
        tk.Checkbutton(checkbox_frame, variable=base.checkbox_scores_var,
                       justify=LEFT, onvalue=True, offvalue=False).grid(column=1, row=3, sticky=W)
        tk.Label(checkbox_frame, text="Maximize window").grid(column=0, row=4, stick=E, pady=(12, 0))
        tk.Checkbutton(checkbox_frame, variable=base.maximize_window,
                       justify=LEFT, onvalue=True, offvalue=False).grid(column=1, row=4, sticky=W, pady=(12, 0))
        tk.Label(checkbox_frame, text="Only last attempt").grid(column=0, row=5, stick=E, pady=(2, 0))
        tk.Checkbutton(checkbox_frame, variable = base.only_last_attempt,
                       justify=LEFT, onvalue=True, offvalue=False).grid(column=1, row=5, sticky=W, pady=(2, 0))
        checkbox_frame.grid(column=0, row=1, sticky=NE)

    def build_user_output_frame(self):
        output_frame = tk.Frame(self)
        if base.output_entry is None:
            base.output_entry = tk.scrolledtext.ScrolledText(output_frame, width=60)
            base.output_entry.grid(column=0, row=0, sticky=EW)
            tk.Button(output_frame, text='Stop', command=self.abort_click).grid(column=1, row=1, sticky=S + EW)
            tk.Button(output_frame, text='Clear', command=self.output_clear).grid(column=0, row=1, sticky=S + EW)
        if len(base.message_log) > 0:
            self.output_clear()
            base.output_entry.insert(END, base.message_log)
            base.output_entry.update()
            base.message_log = ''

        output_frame.grid(column=3, row=0, rowspan=2, sticky=NE)

    # triggered if cumulative/specific is changed
    def select(self):
        value = self.cumulative_var.get()
        if value == 1:  # cumulative
            self.reporting_listbox.configure(selectmode=SINGLE)
            selection = list(self.reporting_listbox.curselection())  # make the tuple into a list
            print('<select> cumulative ', selection)
            for sel in selection[1:]:
                self.reporting_listbox.selection_clear(sel, sel)  # set so only one is selected
            self.reporting_label1.configure(text='Report through ')
        else:
            self.reporting_listbox.configure(selectmode=MULTIPLE)
            selection = self.reporting_listbox.curselection()
            print('<select> specific', list(selection))
            self.reporting_label1.configure(text='Specific chapters ')

    def on_submit_btn(self):
        try:
            list_selection = list(x + 1 for x in self.reporting_listbox.curselection())
            print('<download:on_submit_btn> list_selection: ', list_selection)
            if self.cumulative_var.get() == 1:  # cumulative report -- only one value is selected
                top = self.reporting_listbox.curselection()
                if len(top) > 0:
                    for i in range(top[0], 0, -1):
                        list_selection.insert(0, i)
                else:
                    list_selection = [1]  # default to week 1 if no selection
        except:
            self.cumulative_var.set(1)
            list_selection = [1]
        if not self.checkbox_report.get():
            self.report_chapters = []
        else:
            self.report_chapters = list_selection
        if not self.checkbox_submission.get():
            self.lab_chapters = []
        else:
            if self.checkbox_only_one_week.get():
                self.lab_chapters = [list_selection[-1]]
            else:
                self.lab_chapters = list_selection

        if len(sys.argv[2]) != 0 and len(sys.argv[3]) != 0:
            base.username = sys.argv[2]
            base.password = sys.argv[3]

        if len(base.username) == 0 and len(base.password) == 0:
            username, password = username_password()

        saved_week = base.active_week
        # download of requested files goes here
        options = Options()
        options.add_argument("--silent")

        webdriver = WebServices(self.root, base.session_path())
        webdriver.run(base.active_week, self.report_chapters, self.lab_chapters, self.checkbox_only_one_week)
        base.students = Students(base.root, base.session_path())          # reload data base
        base.active_week = saved_week
        base.students.load_student_data(base.session_path())
        return

    def output_clear(self):
        base.output_entry.delete('1.0', END)
        base.output_entry.update()

    def abort_click(self):
        base.abort_downloads = True
        print('** stopping after current student **')


if __name__ == "__main__":
    root = tk.Tk()
    notebook = ttk.Notebook(root)
    base.dir_path_var = tk.StringVar()

    base.students = Students(root)

    downloads_tab = DownloadFrame(root, borderwidth=3, relief=SOLID, width=1020, height=980)

    downloads_tab.grid_propagate(True)

    root.mainloop()
