from __future__ import annotations

import sys
import csv
import base
from pathlib import Path
import tkinter as tk
from tkinter import ttk

try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None


class ClasslistFrame(ttk.Frame):
    """
    Read-only ttk.Notebook page for comparing 1 through 8 class-list files.

    Display:
        Column 0:
            Complete list from the newest report.

        Columns 1 through n:
            Initially show only additions/drops relative to the
            immediately newer report.

            Click a column heading to toggle between:
                Changes only
                Full class list

    Expected report headings:
        First name
        Last name

    Supported formats:
        .csv
        .xlsx
        .xlsm
    """

    FIRST_NAME_HEADING = "First name"
    LAST_NAME_HEADING = "Last name"

    MAX_FILES = 8

    def __init__(
        self,
        root,
        *args,
        report_files=None,
        max_visible_names=35,
        row_height=24,
        header_height=54,
        minimum_column_width=1,
        newest_first=True,
        **kwargs ):

        width = kwargs.pop("width", None)
        height = kwargs.pop("height", None)

        super().__init__(root, *args, **kwargs)

        self.root = root

        self.requested_width = width
        self.requested_height = height

        if width is not None:
            self.configure(width = width)
        if height is not None:
            self.configure(height=height)

        self.max_visible_names = max_visible_names
        self.row_height = row_height
        self.header_height = header_height
        self.minimum_column_width = minimum_column_width

        self.configure(
            borderwidth=3,
            relief=tk.SOLID,
        )

        # Temporary value.
        #
        # Once Tk has established the actual notebook page width,
        # _canvas_resized() will calculate the real column width.
        self.column_width = 200.0

        # Used to avoid unnecessary redraws during Configure events.
        self._last_canvas_width = 0
        self._redraw_after_id = None

        # --------------------------------------------------------------
        # Report files
        # --------------------------------------------------------------

        if report_files is None:
            # If ClasslistFrame already has access to your existing
            # copy_subdirectory_files() and base.session_path(), this
            # preserves your original approach.
            new_path = Path(base.dir_path()) / base.session()
            report_files = sorted(self.copy_subdirectory_files(
                new_path,
                "*/*.csv",
            ))

        self.report_files = self._prepare_report_files(
            report_files,
            newest_first=newest_first,
        )
       
        # One set of student records for each report file.
        self.classlists = []

        # One Boolean per column.
        #
        # Column 0 is always True.
        #
        # Historical columns:
        #     False = changes only
        #     True  = complete class list
        self.show_full_list = []

        self._read_report_files()

        # --------------------------------------------------------------
        # Construct the GUI
        # --------------------------------------------------------------

        self._create_widgets()
        self._create_bindings()

        # Do not rely exclusively on receiving a Configure event.
        # Draw after Tk has had an opportunity to establish geometry.
        self.after_idle(
            self._initial_draw
        )
    # =================================================================
    # end of __init__
    # =================================================================
    def run(self):
        return    
    
    def copy_subdirectory_files(self, directory, pattern):
        """
        Remove this placeholder if copy_subdirectory_files() is already
        available to ClasslistFrame in your application.

        For testing, this implementation returns matching files without
        copying them.
        """
        return [
            str(path)
            for path in Path(directory).glob(pattern)
            if path.is_file()
        ]


    # ==================================================================
    # File preparation
    # ==================================================================

    def _prepare_report_files(
        self,
        report_files,
        newest_first=False,
    ):
        """
        Prepare the list of report files.

        If newest_first is False, modification time is used to put the
        newest file first.

        If the caller has already supplied files newest-first, pass
        newest_first=True.
        """

        paths = [
            Path(filename)
            for filename in report_files
        ]

        paths = [
            path
            for path in paths
            if path.is_file()
        ]

        if newest_first:
            ordered = paths

        else:
            ordered = sorted(
                paths,
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )

        return ordered[:self.MAX_FILES]

    # ==================================================================
    # Read report files
    # ==================================================================

    def _read_report_files(self):
        
        self.classlists.clear()

        for path in self.report_files:

            try:
                classlist = self._read_report(path)

            except Exception as error:

                print(
                    f"Unable to read {path}: {error}"
                )

                classlist = set()

            self.classlists.append(
                classlist
            )

        # Column 0 is the current list.
        #
        # Historical columns initially display changes only.
        self.show_full_list = [
            column == 0
            for column in range(
                len(self.classlists)
            )
        ]

    # ------------------------------------------------------------------

    def _read_report(self, path):

        suffix = path.suffix.casefold()

        if suffix == ".csv":

            return self._read_csv_report(
                path
            )

        if suffix in {
            ".xlsx",
            ".xlsm",
        }:

            return self._read_excel_report(
                path
            )

        raise ValueError(
            f"Unsupported report format: {path.suffix}"
        )

    # ==================================================================
    # CSV
    # ==================================================================

    def _read_csv_report(self, path):

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:

            reader = csv.DictReader(
                file
            )

            headings = self._csv_heading_map(
                reader.fieldnames or []
            )

            students = set()

            for row in reader:

                student = self._make_student(
                    row.get(
                        headings["first"],
                        "",
                    ),
                    row.get(
                        headings["last"],
                        "",
                    ),
                )

                if student is not None:
                    students.add(
                        student
                    )

            return students

    # ------------------------------------------------------------------

    def _csv_heading_map(
        self,
        headings,
    ):

        normalized = {
            str(heading).strip().casefold():
                heading

            for heading in headings

            if heading is not None
        }

        first = (
            self.FIRST_NAME_HEADING.casefold()
        )

        last = (
            self.LAST_NAME_HEADING.casefold()
        )

        if (
            first not in normalized
            or
            last not in normalized
        ):

            raise ValueError(
                "Report must contain "
                "'First name' and 'Last name' columns"
            )

        return {
            "first": normalized[first],
            "last": normalized[last],
        }

    # ==================================================================
    # Excel
    # ==================================================================

    def _read_excel_report(
        self,
        path,
    ):

        if load_workbook is None:

            raise RuntimeError(
                "openpyxl is required "
                "for .xlsx/.xlsm files"
            )

        workbook = load_workbook(
            path,
            read_only=True,
            data_only=True,
        )

        try:

            worksheet = workbook.active

            rows = worksheet.iter_rows(
                values_only=True
            )

            try:
                header_row = next(rows)

            except StopIteration:
                return set()

            indexes = (
                self._excel_heading_indexes(
                    header_row
                )
            )

            students = set()

            for row in rows:

                student = self._make_student(

                    self._row_value(
                        row,
                        indexes["first"],
                    ),

                    self._row_value(
                        row,
                        indexes["last"],
                    ),
                )

                if student is not None:
                    students.add(
                        student
                    )

            return students

        finally:

            workbook.close()

    # ------------------------------------------------------------------

    def _excel_heading_indexes(
        self,
        headings,
    ):

        normalized = {

            str(
                value or ""
            ).strip().casefold():
                index

            for index, value
            in enumerate(headings)
        }

        first = (
            self.FIRST_NAME_HEADING.casefold()
        )

        last = (
            self.LAST_NAME_HEADING.casefold()
        )

        if (
            first not in normalized
            or
            last not in normalized
        ):

            raise ValueError(
                "Report must contain "
                "'First name' and 'Last name' columns"
            )

        return {
            "first": normalized[first],
            "last": normalized[last],
        }

    # ------------------------------------------------------------------

    @staticmethod
    def _row_value(
        row,
        index,
    ):

        if index >= len(row):
            return ""

        return row[index] or ""

    # ==================================================================
    # Student representation
    # ==================================================================

    @staticmethod
    def _make_student(
        first_name,
        last_name,
    ):
        """
        The first two tuple values provide case-insensitive identity
        and sorting.

        The last two preserve the original capitalization for display.
        """

        first_name = str(
            first_name or ""
        ).strip()

        last_name = str(
            last_name or ""
        ).strip()

        if (
            not first_name
            and
            not last_name
        ):
            return None

        return (
            last_name.casefold(),
            first_name.casefold(),
            last_name,
            first_name,
        )

    # ==================================================================
    # Widget construction
    # ==================================================================

    def _create_widgets(self):

        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)

        # Width available for the two canvases.
        if self.requested_width is not None:
            canvas_width = self.requested_width - 20
        else:
            canvas_width = 800

        # ----------------------------------------------------------
        # Header
        # ----------------------------------------------------------

        self.header_canvas = tk.Canvas(
            self,
            width=canvas_width,
            height=self.header_height,
            background="#ececec",
            highlightthickness=0,
        )

        # ----------------------------------------------------------
        # Body
        # ----------------------------------------------------------

        self.body_canvas = tk.Canvas(
            self,
            width=canvas_width,
            height=(
                self.row_height
                *
                self.max_visible_names
            ),
            background="white",
            highlightthickness=0,
        )

        # ----------------------------------------------------------
        # Scrollbars
        # ----------------------------------------------------------

        self.vertical_scrollbar = ttk.Scrollbar(
            self,
            orient=tk.VERTICAL,
            command=self.body_canvas.yview,
        )

        self.horizontal_scrollbar = ttk.Scrollbar(
            self,
            orient=tk.HORIZONTAL,
            command=self._horizontal_scroll,
        )

        # ----------------------------------------------------------
        # Quit-button footer
        # ----------------------------------------------------------

        self.footer = tk.Frame(
            self,
            height=36,
        )

        self.footer.grid_propagate(False)

        self.footer.grid(
            row=3,
            column=0,
            sticky=tk.EW,
        )

        self.quit_button = tk.Button(
        self.footer,
        text="Quit",
        command=lambda: sys.exit(0),
        )

        self.quit_button.place(
            x=0,
            y=0,
            height=32,
        )

        # ----------------------------------------------------------
        # Grid
        # ----------------------------------------------------------

        self.header_canvas.grid(
            row=0,
            column=0,
            sticky=tk.EW,
        )

        self.body_canvas.grid(
            row=1,
            column=0,
            sticky=tk.NSEW,
        )

        self.vertical_scrollbar.grid(
            row=1,
            column=1,
            sticky=tk.NS,
        )

        self.horizontal_scrollbar.grid(
            row=2,
            column=0,
            sticky=tk.EW,
        )

        self.body_canvas.configure(
            xscrollcommand=self._set_horizontal_scrollbar,
            yscrollcommand=self.vertical_scrollbar.set,
        )

        

    # ==================================================================
    # Bindings
    # ==================================================================

    def _create_bindings(self):

        # Historical column headings are clickable.
        self.header_canvas.bind(
            "<Button-1>",
            self._header_clicked,
        )

        # Calculate column widths from the Canvas's actual width.
        self.body_canvas.bind(
            "<Configure>",
            self._canvas_resized,
        )

        # Windows mouse wheel.
        self.body_canvas.bind(
            "<MouseWheel>",
            self._mousewheel,
        )


        # Shift-wheel horizontal scrolling.
        self.body_canvas.bind(
            "<Shift-MouseWheel>",
            self._shift_mousewheel,
        )


        self.body_canvas.bind(
            "<Button-5>",
            lambda event:
                self._vertical_scroll(1),
        )

    # ==================================================================
    # Initial geometry
    # ==================================================================

    def _initial_draw(self):

        self.update_idletasks()

        # ----------------------------------------------------------
        # Walk up through the widget hierarchy
        # ----------------------------------------------------------

        width = self.body_canvas.winfo_width()

        if width <= 1:
            width = self.winfo_width()

        if width <= 1:
            width = 800

        self._apply_canvas_width(width)
    # ==================================================================
    # Canvas resizing
    # ==================================================================

    def _canvas_resized(
        self,
        event,
    ):
        """
        Called whenever Tk changes the body's actual screen width.

        Redrawing is slightly delayed so a sequence of Configure
        events doesn't cause repeated Canvas reconstruction.
        """

        if event.width <= 1:
            return

        if (event.width == self._last_canvas_width):
            return

        self._last_canvas_width = (event.width)

        if (self._redraw_after_id is not None):
            self.after_cancel(self._redraw_after_id)

        self._redraw_after_id = self.after(25, lambda width=event.width: self._apply_canvas_width(width),
        )

    # ------------------------------------------------------------------
    def _apply_canvas_width(self, width):
        self.update_idletasks()

        self._redraw_after_id = None

        number_of_columns = len(self.report_files)

        if number_of_columns:
            self.column_width = max(
                self.minimum_column_width,
                float(width) / number_of_columns,
            )

        if number_of_columns:
            self.column_width = max(
                self.minimum_column_width,
                float(width) / number_of_columns,
            )

            self.quit_button.place_configure(
                width=int(self.column_width)
            )

        self._draw_display()
    # ==================================================================
    # Comparison logic
    # ==================================================================

    def _get_column_rows(
        self,
        column,
    ):
        """
        Return the rows to display in one column.

        Each result is:

            (flag, student)

        where flag is:

            ""    ordinary entry
            "+"   addition
            "-"   drop
        """

        if not self.classlists:
            return []

        # --------------------------------------------------------------
        # Column zero is always the complete current list.
        # --------------------------------------------------------------

        if column == 0:

            return [

                ("", student)

                for student
                in self._sort_students(
                    self.classlists[0]
                )
            ]

        # --------------------------------------------------------------
        # Historical column
        # --------------------------------------------------------------

        newer_list = (
            self.classlists[
                column - 1
            ]
        )

        older_list = (
            self.classlists[
                column
            ]
        )

        # Appears in newer list, but not previous list.
        additions = (
            newer_list
            -
            older_list
        )

        # Appears in older list, but not newer list.
        drops = (
            older_list
            -
            newer_list
        )

        # --------------------------------------------------------------
        # Full-list mode
        # --------------------------------------------------------------

        if self.show_full_list[column]:

            return [

                ("", student)

                for student
                in self._sort_students(
                    older_list
                )
            ]

        # --------------------------------------------------------------
        # Changes-only mode
        # --------------------------------------------------------------

        rows = [

            ("+", student)

            for student
            in additions
        ]

        rows.extend(

            ("-", student)

            for student
            in drops
        )

        return self._sort_flagged_students(
            rows
        )

    # ------------------------------------------------------------------

    @staticmethod
    def _sort_students(
        students,
    ):

        return sorted(
            students,
            key=lambda value: (
                value[0],
                value[1],
            ),
        )

    # ------------------------------------------------------------------

    @staticmethod
    def _sort_flagged_students(
        rows,
    ):

        return sorted(

            rows,

            key=lambda row: (
                row[1][0],
                row[1][1],
                row[0],
            ),
        )

    # ------------------------------------------------------------------

    def _change_counts(
        self,
        column,
    ):

        if (
            column <= 0
            or
            column >= len(
                self.classlists
            )
        ):
            return 0, 0

        newer_list = (
            self.classlists[
                column - 1
            ]
        )

        older_list = (
            self.classlists[
                column
            ]
        )

        additions = (
            newer_list
            -
            older_list
        )

        drops = (
            older_list
            -
            newer_list
        )

        return (
            len(additions),
            len(drops),
        )

    # ==================================================================
    # Main display
    # ==================================================================

    def _draw_display(self):
        self.header_canvas.delete("all")
        self.body_canvas.delete("all")

        number_of_columns = len(
            self.report_files
        )

        # --------------------------------------------------------------
        # No files
        # --------------------------------------------------------------

        if number_of_columns == 0:

            self._draw_no_files_message()
            return

        # --------------------------------------------------------------
        # Determine what appears in each column.
        #
        # IMPORTANT:
        #
        # Every file gets a column even if a historical column has
        # zero additions and zero drops.
        # --------------------------------------------------------------

        displayed_columns = [

            self._get_column_rows(
                column
            )

            for column
            in range(
                number_of_columns
            )
        ]

        # --------------------------------------------------------------
        # Find vertical extent.
        # --------------------------------------------------------------

        maximum_rows = max(

            (
                len(rows)

                for rows
                in displayed_columns
            ),

            default=0,
        )

        # --------------------------------------------------------------
        # Horizontal extent.
        #
        # column_width was calculated so:
        #
        #     number of columns * column width
        #
        # equals approximately the visible Canvas width.
        # --------------------------------------------------------------

        total_width = (
            number_of_columns
            *
            self.column_width
        )

        # --------------------------------------------------------------
        # Vertical extent.
        # --------------------------------------------------------------

        total_height = (

            max(
                1,
                maximum_rows,
            )

            *
            self.row_height
        )

        # --------------------------------------------------------------
        # Draw every header.
        # --------------------------------------------------------------

        self._draw_headers()

        # --------------------------------------------------------------
        # Draw every column.
        # --------------------------------------------------------------

        for column, rows in enumerate(
            displayed_columns
        ):

            self._draw_column(
                column,
                rows,
                maximum_rows,
            )

        # --------------------------------------------------------------
        # Scroll regions
        # --------------------------------------------------------------

        self.header_canvas.configure(

            scrollregion=(
                0,
                0,
                total_width,
                self.header_height,
            )
        )

        self.body_canvas.configure(

            scrollregion=(
                0,
                0,
                total_width,
                total_height,
            )
        )

        # The normal case has every column fitted to the window.
        self.header_canvas.xview_moveto(
            0
        )

        self.body_canvas.xview_moveto(
            0
        )

    # ==================================================================
    # Draw headings
    # ==================================================================
    def _draw_headers(self):

        number_of_columns = len(self.report_files)

        for column in range(number_of_columns):

            x1 = column * self.column_width
            x2 = x1 + self.column_width

            # ------------------------------------------------------
            # First line: file/report number
            #
            # 7 files -> 7 6 5 4 3 2 1
            # ------------------------------------------------------

            report_number = number_of_columns - column

            # ------------------------------------------------------
            # Second line
            # ------------------------------------------------------

            if column == 0:

                fill_color = "#d9eaf7"
                second_line = "Current class list"

            elif self.show_full_list[column]:

                fill_color = "#e4f2e4"
                second_line = "Full class list"

            else:

                fill_color = "#eeeeee"

                additions, drops = self._change_counts(
                    column
                )

                second_line = (
                    f"Changes only  "
                    f"+{additions}  "
                    f"-{drops}"
                )

            tags = (
                "column_header",
                f"column_{column}",
            )

            # ------------------------------------------------------
            # Header background
            # ------------------------------------------------------

            self.header_canvas.create_rectangle(
                x1,
                0,
                x2,
                self.header_height,
                fill=fill_color,
                outline="#888888",
                tags=tags,
            )

            # ------------------------------------------------------
            # First line
            # ------------------------------------------------------

            self.header_canvas.create_text(
                x1 + self.column_width / 2,
                5,
                text=str(report_number),
                anchor=tk.N,
                font=("TkDefaultFont", 10, "bold"),
                tags=tags,
            )

            # ------------------------------------------------------
            # Second line
            # ------------------------------------------------------

            self.header_canvas.create_text(
                x1 + self.column_width / 2,
                24,
                text=second_line,
                anchor=tk.N,
                justify=tk.CENTER,
                font=("TkDefaultFont", 9, "bold"),
                width=max(
                    1,
                    self.column_width - 8
                ),
                tags=tags,
            )        
            # ==================================================================
            # Draw one column
            # ==================================================================

    def _draw_column(
        self,
        column,
        rows,
        maximum_rows,
    ):

        x1 = (
            column
            *
            self.column_width
        )

        x2 = (
            x1
            +
            self.column_width
        )

        for row_number in range(
            maximum_rows
        ):

            y1 = (
                row_number
                *
                self.row_height
            )

            y2 = (
                y1
                +
                self.row_height
            )

            # ----------------------------------------------------------
            # Cell
            # ----------------------------------------------------------

            self.body_canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill="white",
                outline="#d5d5d5",
            )

            # There's no value in this column at this row.
            if row_number >= len(rows):
                continue

            flag, student = rows[
                row_number
            ]

            # ----------------------------------------------------------
            # Addition
            # ----------------------------------------------------------

            if flag == "+":

                background = "#eaf6ea"
                foreground = "#107c10"

            # ----------------------------------------------------------
            # Drop
            # ----------------------------------------------------------

            elif flag == "-":

                background = "#fdecec"
                foreground = "#c42b1c"

            # ----------------------------------------------------------
            # Ordinary full-list entry
            # ----------------------------------------------------------

            else:

                background = "white"
                foreground = "#202020"

            # ----------------------------------------------------------
            # Highlight changes
            # ----------------------------------------------------------

            if background != "white":

                self.body_canvas.create_rectangle(

                    x1 + 1,
                    y1 + 1,
                    x2 - 1,
                    y2 - 1,

                    fill=background,
                    outline="",
                )

            # ----------------------------------------------------------
            # Display name
            # ----------------------------------------------------------

            name = (
                self._student_display_name(
                    student
                )
            )

            if flag:

                display_text = (
                    f"{flag}  {name}"
                )

            else:

                display_text = name

            self.body_canvas.create_text(

                x1 + 6,

                y1
                +
                self.row_height / 2,

                text=display_text,

                fill=foreground,

                anchor=tk.W,

                font=(
                    "TkDefaultFont",
                    9,
                ),

                width=max(
                    1,
                    self.column_width - 12,
                ),
            )

    # ==================================================================
    # No files
    # ==================================================================

    def _draw_no_files_message(self):

        self.header_canvas.configure(

            scrollregion=(
                0,
                0,
                1,
                self.header_height,
            )
        )

        self.body_canvas.create_text(

            20,
            20,

            text=(
                "No class-list report files "
                "were found."
            ),

            anchor=tk.NW,

            fill="#444444",

            font=(
                "TkDefaultFont",
                11,
            ),
        )

        self.body_canvas.configure(
            scrollregion=(
                0,
                0,
                400,
                100,
            )
        )

    # ==================================================================
    # Student display name
    # ==================================================================

    @staticmethod
    def _student_display_name(
        student,
    ):

        last_name = student[2]
        first_name = student[3]

        if (
            last_name
            and
            first_name
        ):

            return (
                f"{last_name}, "
                f"{first_name}"
            )

        return (
            last_name
            or
            first_name
        )

    # ==================================================================
    # Heading click
    # ==================================================================

    def _header_clicked(
        self,
        event,
    ):

        canvas_x = (
            self.header_canvas.canvasx(
                event.x
            )
        )

        column = int(
            canvas_x
            //
            self.column_width
        )

        if not (
            0
            <=
            column
            <
            len(self.report_files)
        ):
            return

        # Current class list never toggles.
        if column == 0:
            return

        # Toggle only the selected historical column.
        self.show_full_list[column] = (
            not
            self.show_full_list[column]
        )

        self._draw_display()

    # ==================================================================
    # Horizontal scrolling
    # ==================================================================

    def _horizontal_scroll(
        self,
        *args,
    ):

        self.header_canvas.xview(
            *args
        )

        self.body_canvas.xview(
            *args
        )

    # ------------------------------------------------------------------

    def _set_horizontal_scrollbar(
        self,
        first,
        last,
    ):

        self.horizontal_scrollbar.set(
            first,
            last,
        )

        self.header_canvas.xview_moveto(
            first
        )

    # ==================================================================
    # Vertical scrolling
    # ==================================================================

    def _vertical_scroll(
        self,
        direction,
    ):

        self.body_canvas.yview_scroll(
            direction,
            "units",
        )

        return "break"

    # ==================================================================
    # Mouse wheel
    # ==================================================================

    def _mousewheel(
        self,
        event,
    ):

        if event.delta:

            units = -int(
                event.delta / 120
            )

        else:

            units = 0

        if (
            units == 0
            and
            event.delta
        ):

            if event.delta > 0:
                units = -1

            else:
                units = 1

        self.body_canvas.yview_scroll(
            units,
            "units",
        )

        return "break"

    # ------------------------------------------------------------------

    def _shift_mousewheel(
        self,
        event,
    ):

        if event.delta:

            units = -int(
                event.delta / 120
            )

        else:

            units = 0

        if (
            units == 0
            and
            event.delta
        ):

            if event.delta > 0:
                units = -1

            else:
                units = 1

        self._horizontal_scroll(
            "scroll",
            units,
            "units",
        )

        return "break"

    # ==================================================================
    # Public methods
    # ==================================================================

    def set_report_files(
        self,
        report_files,
        newest_first=False,
    ):
        """
        Replace the entire report-file collection.
        """

        self.report_files = (
            self._prepare_report_files(
                report_files,
                newest_first=newest_first,
            )
        )

        self._read_report_files()

        self.after_idle(
            self._initial_draw
        )

    # ------------------------------------------------------------------

    def refresh(self):
        """
        Reread the existing report files.
        """

        self._read_report_files()

        self.after_idle(
            self._initial_draw
        )