import os
import re
from tkinter import END

import tkinter as tk
from tkinter import ttk

from io import BytesIO
from PIL import Image, ImageTk

# General information
major_version = 5
minor_version = 0
title = "zyBooks Grading Assistant"
formatted_title = f'{title}  {major_version:d}.{minor_version:d}'

# Constants
MAX_NUMBER_OF_WEEKS = 8
LAB_ACTIVITY = 'Lab'
PARTICIPATION_ACTIVITY = 'Participation'
CHALLENGE_ACTIVITY = 'Challenge'
# define student sort order
ATTEMPT_FILE_PATTERN = "%Y-%m-%d_%H%M"

FIRSTNAME = 1
LASTNAME = 0

# course_information & command line data
dir_path_var = None
def dir_path():
    return dir_path_var.get()
course_var = None
def course():
    return course_var.get()
term_var  = None
def term():
    return term_var.get()
session_var = None
def session():
    return session_var.get()
def session_path():
    return normjoin(dir_path(), session())
destination_directory_var = None
def destination_directory(week = None):
    if week is not None:
        destination_directory_var.set(normjoin(session_path(), week_names()[week-1]))
    return destination_directory_var.get()
download_directory_var = None
def download_directory() :
    return download_directory_var.get()
username = None
password = None
output_entry = None


active_week = None
active_student = None
active_chapter = None
active_attempt = None
base_startup_week = None

students = None
student = None
root = None
tabs = None

# define default tkinter variables; initialize at startup --------------------------------------------------------------
default_wait_time = 10
default_page_load_timeout = 15
default_time_out = 20
default_participation_points = 25
points_format = '{:>3.1f}'  # participation max points
show_points_label = {False: 'Participation as pts', True: 'Participation as %'}
lab_participation_headings = ['Lab Averages', 'Participation Averages']

lab_week = None
lab = None

# directories expected to exist in data structure and associated functions ---------------------------------------------
weeks  = {'1': {'name': 'week 1', 'labs': [11, 12, 23, 24, 25]},
          '2': {'name': 'week 2', 'labs': [12, 13, 14]},
          '3': {'name': 'week 3', 'labs': [14, 15, 16]},
          '4': {'name': 'week 4', 'labs': [14, 15, 16, 17]},
          '5': {'name': 'week 5', 'labs': [16,17]},
          '6': {'name': 'week 6', 'labs': [12, 13, 18, 19]},
          '7': {'name': 'week 7', 'labs': [8, 9]},
          '8': {'name': 'week 8', 'labs': [9, 10]}
            }
def week_names():
    return  [info['name'] for info in weeks.values()]

def numbert_of_weeks():
    return len(week_names())

def week_to_key(week_string):
    return next((k for k, v in weeks.items() if v['name'] == week_string), None)

def labs(week):
    return weeks[week]['labs']

# keys for report file -------------------------------------------------------------------------------------------------
firstKey = 'First name'
lastKey = 'Last name'
emailKey = 'Primary email'

# tkinter variables ----------------------------------------------------------------------------------------------------
download_all_labs_var = None
checkbox_report_var = None
checkbox_submission_var = None
max_points_var = None
maximize_window = None
only_last_attempt = True
sort_order_var = None
timeout_var = None
wait_time_var = None
week_selected_var = None



# patterns for regex ---------------------------------------------------------------------------------------------------
# define regex pattern for report file name
def page_load_pattern() -> str:
    return r'^(?P<prefix>https://.*/.*)/(?P<course>[A-Z]{2}-\d{3,4})-(?P<session>\d{5,6})-(?P<term>.*)$'

def report_file_name_pattern() -> str:
    return r'(?i)^(?P<course>\w{2}-\d{3,4})-(?P<session>\d{4,5})-(?P<term>.*?)_report_\d+_(?P<datetime>\d{4}-\d{2}-\d{2}_\d{4})_e[s|d]t\.csv$'
    # file name format for Excel file downloaded from zyBooks. Ex: IT-140-15409-M01_Introduction_to_Scripting_2026_C-2_Jan_-_Mar_report_110587_2026-02-14_1214_est.csv
    # return r"""
    #            (?xi)                                              # verbose and ignore case
    #            ^                                                  # start of line
    #            (P<course>\w{2}-\d{3,4})                           # group named course for IT-140
    #            -                                                  # course-session separator
    #            (P<session>]\d{4,5})                               # group names session for session number 4 or 5 numbers
    #            -                                                  # session-term separator
    #            (P<term>.*?)                                       # group named term unlimited numbere of characters, non greedy (will stop at underscore)
    #            _report_                                           # fixed field
    #            (P<datetime>\d{4}-\d{2}-\d{2}_\d{4}_e[s|d]t        # date-time in yyyy-mm-dd_hhmm e(s or d)t
    #            \.csv                                              # file extension
    #            $                                                  # end of line
    #        """

def coding_rooms_pattern() -> str:
    return r'codingrooms-project-(\d+|null)( \(\d+\))?\.zip$'

# pattern for extracting values from column headings  (ex Lab 1.11 (10) --> 10)
def category_pattern(category, activity_num):
    return fr'({activity_num}\.\d{{1,2}}) - {category} \((\d{{1,2}}(\.\d{{1,2}})?)\)'

# pattern for extracting values from columns
def patterns(category, activity_num):
    return fr'({activity_num}\.\d{{1,2}}) - {category} \((\d{{1,2}}(\.\d{{1,2}})?)\)'

# pattern to extract category total from report file in floating point
def total_pattern(category):
    return fr'{category} total \((\d{{1,2}}(\.\d{{1,2}})?)\)'

def category_total_pattern(category):
    return fr'{category} total \((\d+\.?\d*)\)'

# convert Treeview selection to an index
def get_index(widget):
    return widget.index(widget.selection()[0])

# Excel column headings
def time_in_lab(week, module):
    return f"{week}.{module} - Lab time (min)"

time_in_lab_total = 'Lab total time (min)'
time_in_lab_total_pattern  = r'Lab total \((\d+.0)\)'

scrollable_image_frame = None

# logging --------------------------------------------------------------------------------------------------------------
output_entry = None
message_log = ''

# functions used in multiple files  ------------------------------------------------------------------------------------
# combines two or more paths or path ports into one
def normjoin(path, *paths):
    return os.path.normcase(os.path.join(path, *paths))

# returns list of files in directory that match pattern
def get_file_list(pattern, directory) -> str:
    return  [f for f in os.listdir(directory) if re.match(pattern, f)]

def find_active_week() -> str:
    names = week_names()[::-1]            # reverses the order of the names
    rpt = []
    for dir_name in names:                     # looks for a report file. Fist found is active week
        rpt = [f for f in os.listdir(normjoin(session_path(),dir_name))\
                    if re.search(report_file_name_pattern(), f)]
        if len(rpt) > 0:           # directory has a report file in it
            return dir_name.split()[1]
    return None

#
# Logging functions
#
def print_entry(*args, **kwargs):
    if output_entry:  # during an initial download of the files, output_entry hasn't been defined
        for arg in args:
            output_entry.insert(END, arg)
        if 'noend' not in kwargs:
            output_entry.insert(END, '\n')
        output_entry.update()
        output_entry.see(END)

# ======================================================================================================================
