import os
import re
import tkinter as tk
from tkinter import END
from tkinter import IntVar, BooleanVar, StringVar
from tkinter import N, S, E, W, NE, NW, EW, NS, NSEW
from tkinter import NORMAL, DISABLED
from tkinter import SOLID, X, RIGHT, LEFT
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from typing import Dict, List
import pyperclip
import select_files
import base
from pathlib import Path


NUMBER_OF_COLUMNS = 4
active_widget = None


class FeedbackFrame(tk.Frame):
    def __init__(self, root, *args, **kwargs):
        tk.Frame.__init__(self, root, *args, **kwargs)
        self.root = root
        self.configure(borderwidth=3, relief = SOLID)
        # self.grid_propagate(True)
        self.grid(column = 0, row=0, sticky=NSEW)

        self.active_widget = None
        self.folder_list = []
        self.lines = []

        # self.bind_all("<Escape>", self.on_escape)

    def show(self):
        return

    def show_feedback(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.setup()
        self.display_feedback(self.lines)
        return

    def setup(self):
        self.files_list = select_files.select_files(self.root, "worddata")
        self.read_files(self.files_list)

    def read_files(self, files):
        self.lines = []
        for i in range(0, len(files)):
            print(i, os.path.join(files[i]))
            with open(files[i], 'r') as f:
                self.lines.append(f.read())
        pass

    def on_escape(self, event=None):
        print("*** Escape ***")
        self.unbind_all("<Escape>")
        for widget in self.winfo_children():
            widget.destroy()

        self.setup()
        self.display_feedback(self.lines)

    def display_feedback(self, lines):
        self.active_widget = None
        self.screenHeight = self.winfo_screenheight()
        self.screenWidth = self.winfo_screenwidth()


        self.display_frame = tk.Frame(self,  width= self.screenWidth, borderwidth=1, relief=SOLID)

        self.label1 = tk.Label(self, text="<esc> for new list")
        self.label1.grid(column=0, row=0, sticky=W, padx=2, pady=0)


        for col in range(0, NUMBER_OF_COLUMNS+1):
            self.display_frame.columnconfigure(col, weight=1)
        self.display_frame.rowconfigure(0, weight=1)
        self.display_frame.rowconfigure(1, weight=1)
        self.display_frame.grid(column=0, row=1, padx=20, pady=0, sticky=NSEW)



        for i in range(0, len(self.lines)):
            result,headings = parse_sectioned_document_v2(self.lines[i])
            full_path = Path(self.files_list[i])
            self.display_responses(self, result, i, full_path.name)

        self.bind_all("<Escape>", self.on_escape)

    def display_responses(self, root, dict, main_column, fname):
        for row,content in enumerate(dict):
            self.display_frame.grid_rowconfigure(row, weight=1)
            tk.Label(self.display_frame, text=fname).grid(column=main_column, row=0, sticky=EW)
            self.build_box(self.display_frame, main_column, row, height=5,
                           width=(self.screenWidth - 20*len(self.files_list))//(len(self.files_list) * 8),
                           heading=content, content = dict[content])

    def build_box(self, parent, column, row, *, height = 5, width=120, heading= None, content=None):
        text0 = tk.Text(parent, height=height, width=width, wrap = "word")

        text0.tag_configure("heading_tag", foreground='blue')
        text0.tag_configure("paragraph_tag", foreground='black')
        text0.tag_bind("paragraph_tag", "<Button-1>", lambda event: self.on_click_event(event, (row, column)))
        text0.tag_config("red", foreground="red")

        text0.grid(column=column, row=row+1, sticky=NW, ipadx=4)

        if heading:
            text0.insert(tk.END, heading+'\n', "heading_tag")
        if content:
            text0.insert(tk.END, "\n\n".join(content), "paragraph_tag")
        text0.update_idletasks()
        lines = int(text0.count("1.0", "end-1c", "displaylines")[0])
        text0.configure(height=lines+1)
    def on_click_event(self, event, location):
        w = event.widget

        if self.active_widget:
            self.active_widget.tag_remove("red", "1.0", END)

        idx = w.index(f"@{event.x},{event.y}")

        prev = w.search("\n\n", idx, stopindex="1.0", backwards=True)
        start = w.index(f"{prev} +2c") if prev else "1.0"

        # find next blank-line boundary
        nxt = w.search("\n\n", idx, stopindex=END)
        end = nxt if nxt else "end-1c"

        full_text = w.get(start, end).strip().split('\n')
        if len(full_text) == 1:
            text = full_text[0]
        else:
            text = full_text[1:]
        if isinstance(text, list):
            text = text[0]
        w.tag_add("red", start, end)
        self.active_widget = w
        pyperclip.copy(text)



def parse_sectioned_document_v2(text: str) -> Dict[str, List[str]]:
    """
    Parse a plain-text document into:
        {section_heading: [section_text1, section_text2, ...]}

    Format rules (per user):
    - Section heading is a single line.
    - NO blank line between heading and the first section text (if any).
    - Single blank line between section texts.
    - Double blank lines (i.e., 2+ consecutive blank lines) between sections
      (between the last section text—or the heading if no texts—and the next heading).
    - Section text blocks may be a single line or multiple sentences, but are treated as a single entity.
      Here, each entity is a "paragraph block" separated by exactly one blank line within a section.

    Returns:
      dict mapping heading -> list of text blocks (possibly empty).
    """

    # Normalize newlines
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()

    # Split into sections on 2+ consecutive blank lines
    # This matches: blank line, optional whitespace, blank line, optional whitespace, etc.
    section_chunks = re.split(r"\n\s*\n\s*\n+", text)

    result: Dict[str, List[str]] = {}

    for chunk in section_chunks:

        chunk = chunk.strip()
        if not chunk:
            continue

        # First line is the heading
        lines = chunk.split("\n")
        heading = lines[0].strip()

        # Everything after the heading is the body
        body = "\n".join(lines[1:]).strip()

        if not body:
            # No section texts
            result[heading] = []
            continue

        # Inside a section, section texts are separated by a single blank line.
        # We'll split on exactly one blank line; if someone accidentally inserts extra blank lines
        # within a section, they'd be treated as section separators by the outer split anyway.
        blocks = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]

        # If you want to collapse internal newlines within a block into spaces, uncomment:
        # blocks = [" ".join(b.splitlines()).strip() for b in blocks]

        result[heading] = blocks

    return (result, section_chunks)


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

if __name__ == "__main__":


    initialize_tkinter()
    base.root.screenWidth = base.root.winfo_screenwidth()
    base.root.screenHeight = base.root.winfo_screenheight()
    feedback_tab = FeedbackFrame(base.root,
                             borderwidth = 3, relief = SOLID,
                             width = base.root.screenWidth,
                             height = base.root.screenHeight)
    feedback_tab.grid_propagate(False)
    feedback_tab.show_feedback()

    base.root.mainloop()

    exit()


