"""
Directory structure
dir_path ->  root c:/users/ehodgdon/OneDrive/SNHU/IT-140/zyBooks grading (constant)

dir_path
    session
        week
            students
                'report'
                'labfiles'
                    chapter
                        datetime            one entity for each attempt
                            'score'
                            'outof'
                            'feedback'
                            'program'

Labs identified by course -> module = chapter

"""
import sys
import os
import re
import base
import tkinter as tk
from tkinter import ttk
from tkinter import StringVar, IntVar, BooleanVar
from tkinter import SOLID, END, N, S, E, W, NW, EW, NS, NSEW
from tkinter import filedialog, messagebox

import students
import participation
import labactivity
import lateassignments
import download
import feedback
import labpages

from pathlib import Path
# file_path = "c:/users/ehodgdon/OneDrive/SNHU/IT-140/zyBooks Grading/15409"



# command line should contain:
#   executing script name
#   base path for files
#   username for zyBooks
#   password for zybooks
def read_command_line():
    if sys.argv and len(sys.argv) >= 4:
        base.program_script = sys.argv[0]
        base.dir_path_var.set(sys.argv[1])
        base.username = sys.argv[2]
        base.password = sys.argv[3]
    else:
        print("Command line parameters aree missing. Check run configuration file")
        SystemExit()

def verify_directory_structure(session_path) -> bool:             # True is structure is correct
    expected_files = [base.normjoin(session_path, f) for f in base.weeks.keys()]
    if expected_files:
        folder_files = [base.normjoin(session_path, f) for f in os.listdir(session_path)]
        diff = list(set(expected_files) - set(folder_files)).sort()
        # create any folders that are missing
        if diff:
            for dif in diff:
                os.mkdir(dif)
                print(f'Folder created: {dif}')
        else:
            print("No folders need to be created")
    return

def verify_directory_structure(session_path) -> bool:             # True is structure is correct
    expected_files = [base.normjoin(base.session_path(), f) for f in base.week_names()]
    if expected_files:
        folder_files = [base.normjoin(session_path, f) for f in os.listdir(session_path)]
        diff = list(set(expected_files) - set(folder_files)).sort()
        # create any folders that are missing
        if diff:
            for dif in diff:
                os.mkdir(dif)
                print(f'Folder created: {dif}')
        else:
            print("No folders need to be created")
    return


def verify_report_file(week:str) -> bool:
    week_directory = base.normjoin(base.session_path(), week)
    pattern = re.compile(base.report_file_name_pattern())
    files = [m.groupdict() for m in map(pattern.match, os.listdir(week_directory)) if m]
    match len(files):
        case 0:
            print(f"No report file in {week_directory}. Doing initial download.")
            return False      # indicate that a download is required
        case 1:
            base.course_var.set(files[0]['course'])
            base.term = files[0]['term']
            base.file_date_time = files[0]['datetime']
            session = files[0]['session']
            if session != base.session():   # verifying that report file session  is the same as selected session
                sys.exit(f'problem with file structure. Different sessions: {base.session()} & {session}. Cannot continue')
            return True
        case _:
            sys.exit(f"Multiple valid report files in {week_directory}. Cannot continue")

# locate the download directory
def find_download_directory():
    home = os.environ.get('HOMEPATH')
    drive = os.environ.get('HOMEDRIVE')
    return os.path.normcase(os.path.join(drive, home, 'downloads'))

def startup(path):
    if path == "default":
        path = tk.filedialog.askdirectory(title = "Session directory")
    else:
        if not path:
            print("No information on command line. check run configuration")
            SystemExit(1)
    # selection made -- set base directory and session
    paths = Path(path)
    base.dir_path_var.set(paths.parent)
    base.session_var.set(paths.name)

    # Instantiate the Students class
    base.students = students.Students(base.root, base.session_path())
    # directory exists -- check for correct structure
    verify_directory_structure(base.session_path())

    # verify the week 1 contains only 1 report file
    if not verify_report_file(base.week_names()[0]):
        # report file does not exist. Initial download is required
        base.students.initial_download(base.session_path(),
                                       user = base.username,
                                      passwd = base.password)
    # base.students = students.Students(base.root, base.session_path())
    base.students.load_student_data(base.session_path())
    base.active_week = base.find_active_week()
    base.max_week = base.active_week

# added method to write students to disk
def write_dictionary(ncount):
    import csv
    with open('output.csv', mode='w', newline='', encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=['week', 'session', 'term', 'file_date_time', 'student'])
        writer.writeheader()
        for n in range(ncount):
            writer.writerows()




class Tabs:
    def __init__(self, root):
        self.root = root
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)

        self.notebook = ttk.Notebook(root)
        self.notebook.configure(width=root.screenWidth - 5, height=root.screenHeight - 5)
        self.notebook.grid(column=0, row=0, padx=5, pady=5)


        # participation tab
        
        self.participation_tab = participation.ParticipationFrame(self.notebook,
                                                                  borderwidth=3, relief=SOLID,
                                                                  width=root.screenWidth,
                                                                  height=root.screenHeight)
        self.participation_tab.grid_propagate(False)
        self.notebook.add(self.participation_tab, text="   Participation   ", sticky=NW)

        self.lab_activities_tab2 = labpages.UserLabPages(self.notebook, base.active_week)
        self.lab_activities_tab2.rowconfigure(0, weight=1)
        self.lab_activities_tab2.columnconfigure(0, weight=1)
        base.lab_activities_tab2 = self.lab_activities_tab2
        self.notebook.add(self.lab_activities_tab2, text="   Lab Activities   ", sticky=NW)

        # download files from zyBooks tab
        self.downloads_tab = download.DownloadFrame(self.notebook, borderwidth=3,
                                                    relief=SOLID,
                                                    width=root.screenWidth,
                                                    height=root.screenHeight)
        base.downloads_tab = self.downloads_tab
        self.downloads_tab.grid_propagate(True)
        self.notebook.add(self.downloads_tab, text='  Download reports and files   ', sticky=NW)

        # late assignments tab
        self.late_assignments_tab = lateassignments.LateAssignmentsFrame(self.notebook,
                                                                         borderwidth = 3,
                                                                         relief = SOLID,
                                                                         height = root.screenHeight - 20,
                                                                         width = root.screenWidth - 20)
        self.late_assignments_tab.grid_propagate(False)
        self.notebook.add(self.late_assignments_tab, text = "   late assignments   ", sticky=NW)

        # feedback tabs
        self.feedback_tabs = feedback.FeedbackFrame(self.notebook,
                                                    borderwidth=1,
                                                    relief=SOLID,
                                                    width=root.screenWidth,
                                                    height=root.screenHeight)
        base.feedback_tabs = self.feedback_tabs

        
        self.feedback_tabs.grid_propagate(True)
        self.notebook.add(self.feedback_tabs, text="   feedback reports   ", sticky=NW)
        

        self.notebook.bind('<<NotebookTabChanged>>', self.tab_changed)


    # Triggered when user selects new tab
    def tab_changed(self, *args):
        select = self.notebook.index(self.notebook.select())
        if select == 0:
            self.participation_tab.participation_update()
            pass
        elif select == 1:
             self.lab_activities_tab2.show()
        elif select == 2:
            self.downloads_tab.refresh()
        elif select == 3:
            self.late_assignments_tab.populate()
        elif select == 4:
            self.feedback_tabs.show_feedback()

# define some basic parameters and initialize control variables in tkinter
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
    base.checkbox_submission_var = BooleanVar(value=True)
    base.checkbox_report_var = BooleanVar(value=True)
    base.course_var = StringVar()
    base.max_points_var = IntVar()
    base.maximize_window = BooleanVar(value=False)
    base.only_last_attempt = BooleanVar(value=True)
    base.term_var = StringVar()
    base.session_var = StringVar()
    base.session_path_var = StringVar()
    base.sort_order_var = IntVar()
    base.download_directory_var = StringVar()
    base.destination_directory_var = StringVar()
    base.timeout_var = IntVar(value = 10)                                        # default timeout
    base.wait_time_var = IntVar(value = 10)                                      # default, wait time
    base.week_selected_var = StringVar()


if __name__ == "__main__":
    initialize_tkinter()
    read_command_line()

    style = ttk.Style()
    style.configure("Red.TLabel", background="red")

    base.download_directory_var.set(find_download_directory())
    startup(base.dir_path())                # loads student data

    base.tabs = Tabs(base.root)

    base.root.mainloop()
