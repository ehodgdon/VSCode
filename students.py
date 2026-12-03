import csv
import os
import pickle
import re
import sys
from datetime import datetime

import base


class Students(dict):
    def __init__(self, root, dir_path):
        super().__init__()

        self.root = root
        self.dir_path = dir_path

    def initial_download(self, base_path, user, passwd):
        from webservices import WebServices
        server = WebServices(self.root,
                             self.dir_path,
                             username=user,
                             password=passwd,
                             module=['1'],
                             page_load_timeout=15,
                             implicit_wait_time=15)
        server.start_download(modules = [1],
                              report_chapters=['1'],
                              lab_chapters=['1'],
                              single_week=False)
        self.current_course = server.course
        self.current_term = server.term


    def load_student_data(self, base_path):
        # read data from disk and populates data structure
        for week in base.weeks.keys():
            week_directory = base.normjoin(base_path, base.weeks[week]['name'])
            if os.path.isdir(week_directory):
                file = [f for f in os.listdir(week_directory) if re.search(base.report_file_name_pattern(), f)]
                # 'file' is a list of filenames of files matching the regex pattern
                match len(file):
                    case 0: continue
                    case 1:
                        if file:
                            # continues only if a single file are found
                            # builds the 'report' section of the data structure
                            self.build_student_list(week, base.normjoin(week_directory, file[0]))
                            for student in self.student_list(week):
                                student_directory = base.normjoin(week_directory, student)
                                if not os.path.isdir(student_directory):
                                    os.makedirs(student_directory)
                                self[week][student]['labfiles'] = {}
                                labs = [lab for lab in os.listdir(student_directory) if lab in str(base.weeks[week]['labs'])]
                                for lab in labs:
                                    self[week][student]['labfiles'][lab] = {}
                                    lab_directory = base.normjoin(student_directory, lab)
                                    self.add_pickle_files(week, student, lab, lab_directory)
                                    self.add_program_file(week, student, lab, lab_directory)
                        else:
                            print(f"Report file is missing from {week_directory}")
                            sys.exit(1)

                    case _:
                        print(f"Error in directory {week_directory}. Multiple  report files.")
                        SystemExit(1)

            else:
                print(f'Directory {week_directory} does not exist. Check file structure.')
                SystemExit(1)

    def add_pickle_files(self, week, student, lab, directory):
        # the pickle file data is a dictionary of four keys: 'score', 'outof', 'feedback', and 'program'
        # at this proint, the 'program' key contains the filename of the in the download directory. It
        # is overwritten with the actual Python code when the .py file read.
        pickle_files = [f for f in os.listdir(directory) if f.endswith(".pkl")]
        for f_pkl in pickle_files:
            date_time_key = datetime.strptime(f_pkl.split(".")[0], base.ATTEMPT_FILE_PATTERN)
            with open(base.normjoin(directory, f_pkl), 'rb') as f:
                lab_data = pickle.load(f)
                self [week][student]['labfiles'][lab][date_time_key] = lab_data[date_time_key]

    def add_program_file(self, week, student, lab, directory):
        program_files = [f for f in os.listdir(directory) if f.endswith(".py")]
        for f_prog in program_files:
                date_time_key = datetime.strptime(f_prog.split(".")[0], base.ATTEMPT_FILE_PATTERN)
                if date_time_key in self[week][student]['labfiles'][lab]:
                    try:
                        with open(base.normjoin(directory, f_prog)) as f:
                            self[week][student]['labfiles'][lab][date_time_key]['program'] = f.readlines()
                    except Exception as e:
                        print(f'Error in reading file {f_prog} error: {e}')
                else:
                    print(f"python and pickle files are not synchronized in {directory}")
                    SystemExit(1)
        pass

    def build_student_list(self, week, csv_filename):
        self[week] = {}
        with open(csv_filename, mode='r', newline='', encoding='utf-8') as csv_file:
            for row in csv.DictReader(csv_file):
                key = self.student_key(row)         # note that 'key' is the student's full name
                self[week][key] = {}
                self[week][key]['report'] = row
                self[week][key]['report']['keys'] = (row[base.firstKey], row[base.lastKey])
        return


    def student_key(self, row):
        return f"{row[base.firstKey]} {row[base.lastKey]}"

    def student_list(self, week):
        return list(self[week].keys())

    def number_of_students(self, week = 0):
        if week == 0:
            week = base.active_week
        return len(self.student_list(week))

    def sort(self, week):
        student_names = [self[week][x]['report']['keys'] for x in self[week]]
        sorted_names = sorted(student_names, key = lambda x: x[base.sort_order_var.get()].upper())
        return  [x[0] + ' ' + x[1] for x in sorted_names]



class Student(dict):
    def __init__(self, week, student):
        super().__init__()
        self.week = week
        self.n_week = base.week_to_key(self.week)
        self.student = student
        self['report']  = base.students[self.week][student]['report']
        self['labfiles'] = base.students[self.week][student]['labfiles']
        self.labs = base.weeks[self.week]['labs']

        self.chapter = 0

        pass

    def student_name(self):
        return self['report'][base.firstKey] + ' ' + self['report'][base.lastKey]

    def first_name(self):
        return self['report'][base.firstKey]

    def last_name(self):
        return self['report'][base.lastKey]

    def report(self):
        return self['report']

    def labs(self):
        return self['labfiles']

    def cell(self, activity, heading):
        return self['report'][heading]

    # returns the values of the cells identified by the columns of activity and current week
    def values(self, activity, week = None):
        if week is None:
            week = base.active_week
        return [self['report'][x] for x in self['report']
                if (re.match(base.patterns(activity, int(week)), x) )]

    # return column heading for which the corresponding cell does not contain N/A
    def column_labels(self, activity, week = None):
        if week is None:
            week = base.active_week
        return [x for x in self.columns(base.LAB_ACTIVITY, week) if self['report'][x] != "N/A"]

    # return column headings based on activity and current week
    def columns(self, activity, week = None):
        if week is None:
            week = base.active_week
        return [x for x in self['report'] if re.match(base.patterns(activity, week), x)]

    def category_total(self, activity, week=None):
        if week is None:
            week = base.active_week
        heading = [x for x in self['report'] if re.match(base.category_total_pattern(activity), x)]
        return heading[0]

    def weights(self, category, week = None):
        if week is None:
            week = base.active_week
        return [float(re.match(base.patterns(category, int(week)), x).group(2)) for x in
                     [x for x in self['report']  if re.match(base.patterns(category, int(week)),x)]]

    def weighted_average(self, category, week=None):
        if week is None:
            week = base.active_week
        weights = self.weights(category, week)
        zipped = zip(self.values(category, week), weights)
        sum_products = sum([float(x) * float(y) for x, y in zipped if x != 'N/A' and x.strip() != ''])
        return sum_products / sum(weights) if sum(weights) > 0 else 0

    def total(self, category):
        pattern =  fr'^{category} total (\d+\.?\d*)$'

    def activity_time(self, activity, week=None):
        if week is None:
            week = base.active_week
        pattern = fr"{week}\.\d+ - {activity} time \(min\)"
        cells = [int(self['report'][x]) for x in self['report'] if re.match(pattern, x)]
        return sum(cells)
    
        
    def attempts(self, lab) -> dict:
        return self['labfiles'][lab]

    def attempt_datetimes(self, lab):
        return self.attempts(lab).keys()

    def number_of_attempts(self, lab):
        return len(self.datetimes(lab))

    def datetime_scores(self, lab):
        lines = [(x, str(self['labfiles'][str(lab)][x]['score']) + '/' + str(self['labfiles'][str(lab)][x]['outof']),) \
                                for x in self.attempt_datetimes(str(lab))]
        result = [(x[0].strftime("%m/%d %I:%M %p"), x[1],) for x in lines]
        return result

    def datetime_feedback(self, lab):
        lines = [self['labfiles'][str(lab)][x]['feedback'] for x in self.attempt_datetimes(str(lab))]
        return lines

    def time_in_category(self, category, week=None):
        if week is None:
            week = base.active_week
        category_cells = [x for x in self['report'] if re.match(base.patterns(category, int(week)), x)]
        
        
        return self['report'][base.total_pattern(category)]