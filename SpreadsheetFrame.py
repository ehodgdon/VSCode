# class SpreadsheetFrame

'''
Absolutely. Given the way you tend to structure Tkinter components, I’d make SpreadsheetFrame a self-contained custom ttk.Frame, with the data model kept separate from the visual cells.

The first version does not need to be Excel. I’d build a solid foundation with:

Canvas-based cells
row and column headers
horizontal/vertical scrolling
cell selection
keyboard navigation
double-click editing
one reusable Entry editor
a simple 2-D list as the data model
public methods such as get_cell() and set_cell()

Something like this:

import tkinter as tk
from tkinter import ttk


class SpreadsheetFrame(ttk.Frame):

    def __init__(
        self,
        parent,
        rows=100,
        columns=26,
        cell_width=100,
        cell_height=25,
        row_header_width=50,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.rows = rows
        self.columns = columns

        self.cell_width = cell_width
        self.cell_height = cell_height
        self.row_header_width = row_header_width

        # ------------------------------------------------------------
        # Data model
        # ------------------------------------------------------------

        self.data = [
            ["" for _ in range(columns)]
            for _ in range(rows)
        ]

        self.selected_cell = None

        # ------------------------------------------------------------
        # Widgets
        # ------------------------------------------------------------

        self._build_widgets()

        # ------------------------------------------------------------
        # Bindings
        # ------------------------------------------------------------

        self._bind_events()

        # ------------------------------------------------------------
        # Initial drawing
        # ------------------------------------------------------------

        self._draw_sheet()


Then I'd split the implementation into fairly small responsibilities.

1. Widget layout

There are actually three canvases:

    def _build_widgets(self):

        # Top-left corner
        self.corner = tk.Canvas(
            self,
            width=self.row_header_width,
            height=self.cell_height,
            highlightthickness=0
        )

        # Column headings
        self.column_header = tk.Canvas(
            self,
            height=self.cell_height,
            highlightthickness=0
        )

        # Row headings
        self.row_header = tk.Canvas(
            self,
            width=self.row_header_width,
            highlightthickness=0
        )

        # Main spreadsheet
        self.canvas = tk.Canvas(
            self,
            background="white",
            highlightthickness=0
        )

        self.v_scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self._yview
        )

        self.h_scrollbar = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self._xview
        )

        # Cell editor
        self.editor = ttk.Entry(self.canvas)

        # --------------------------------------------------------
        # Grid layout
        # --------------------------------------------------------

        self.corner.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.column_header.grid(
            row=0,
            column=1,
            sticky="ew"
        )

        self.row_header.grid(
            row=1,
            column=0,
            sticky="ns"
        )

        self.canvas.grid(
            row=1,
            column=1,
            sticky="nsew"
        )

        self.v_scrollbar.grid(
            row=1,
            column=2,
            sticky="ns"
        )

        self.h_scrollbar.grid(
            row=2,
            column=1,
            sticky="ew"
        )

        self.rowconfigure(1, weight=1)
        self.columnconfigure(1, weight=1)

        # Canvas -> scrollbar
        self.canvas.configure(
            xscrollcommand=self.h_scrollbar.set,
            yscrollcommand=self.v_scrollbar.set
        )


Conceptually we now have:

     ┌──────┬─────────────────────────────┐
     │      │ A    B    C    D    E       │
     ├──────┼─────────────────────────────┤
     │  1   │                             │
     │  2   │        main Canvas          │
     │  3   │                             │
     │  4   │                             │
     │  5   │                             │
     └──────┴─────────────────────────────┘


The reason for separate canvases is important.

When you scroll horizontally:

column_header  ← scroll
main_canvas    ← scroll


but:

row_header     stays put


And vertically:

row_header
main_canvas
     ↑
     scroll together


while the column header remains fixed.

2. Synchronize scrolling

This is quite clean:

    def _xview(self, *args):
        self.canvas.xview(*args)
        self.column_header.xview(*args)

    def _yview(self, *args):
        self.canvas.yview(*args)
        self.row_header.yview(*args)


And their scroll regions need to correspond.

3. Draw the sheet

Initially I'd keep this deliberately simple:

    def _draw_sheet(self):

        self.canvas.delete("cell")
        self.column_header.delete("all")
        self.row_header.delete("all")

        total_width = self.columns * self.cell_width
        total_height = self.rows * self.cell_height

        # --------------------------------------------------------
        # Cells
        # --------------------------------------------------------

        for row in range(self.rows):

            y1 = row * self.cell_height
            y2 = y1 + self.cell_height

            for column in range(self.columns):

                x1 = column * self.cell_width
                x2 = x1 + self.cell_width

                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill="white",
                    outline="#d0d0d0",
                    tags="cell"
                )

                value = self.data[row][column]

                if value:
                    self.canvas.create_text(
                        x1 + 5,
                        y1 + self.cell_height / 2,
                        text=str(value),
                        anchor="w",
                        tags="cell"
                    )

        # --------------------------------------------------------
        # Column headings
        # --------------------------------------------------------

        for column in range(self.columns):

            x1 = column * self.cell_width
            x2 = x1 + self.cell_width

            self.column_header.create_rectangle(
                x1, 0,
                x2, self.cell_height,
                fill="#eeeeee",
                outline="#b0b0b0"
            )

            self.column_header.create_text(
                (x1 + x2) / 2,
                self.cell_height / 2,
                text=self._column_name(column)
            )

        # --------------------------------------------------------
        # Row headings
        # --------------------------------------------------------

        for row in range(self.rows):

            y1 = row * self.cell_height
            y2 = y1 + self.cell_height

            self.row_header.create_rectangle(
                0, y1,
                self.row_header_width, y2,
                fill="#eeeeee",
                outline="#b0b0b0"
            )

            self.row_header.create_text(
                self.row_header_width / 2,
                (y1 + y2) / 2,
                text=str(row + 1)
            )

        self.canvas.configure(
            scrollregion=(0, 0, total_width, total_height)
        )

        self.column_header.configure(
            scrollregion=(0, 0, total_width, self.cell_height)
        )

        self.row_header.configure(
            scrollregion=(0, 0, self.row_header_width, total_height)
        )

4. Excel-style column names

This little function lets us translate:

0  -> A
1  -> B
25 -> Z
26 -> AA
27 -> AB

    def _column_name(self, column):

        name = ""

        column += 1

        while column:

            column, remainder = divmod(column - 1, 26)

            name = chr(65 + remainder) + name

        return name


That means there's no artificial 26-column limitation.

5. Convert mouse position into a cell

This is where using a Canvas becomes especially nice.

    def _event_to_cell(self, event):

        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)

        column = int(x // self.cell_width)
        row = int(y // self.cell_height)

        if (
            0 <= row < self.rows and
            0 <= column < self.columns
        ):
            return row, column

        return None


Notice:

canvas.canvasx(event.x)
canvas.canvasy(event.y)


instead of simply:

event.x
event.y


That's critical because those account for the current Canvas scroll position.

6. Cell selection

Bind a click:

    def _bind_events(self):

        self.canvas.bind(
            "<Button-1>",
            self._on_click
        )

        self.canvas.bind(
            "<Double-Button-1>",
            self._on_double_click
        )

        self.editor.bind(
            "<Return>",
            self._finish_edit
        )

        self.editor.bind(
            "<Escape>",
            self._cancel_edit
        )


Then:

    def _on_click(self, event):

        cell = self._event_to_cell(event)

        if cell is None:
            return

        self.selected_cell = cell

        self._draw_selection()


Selection itself can simply be another Canvas rectangle:

    def _draw_selection(self):

        self.canvas.delete("selection")

        if self.selected_cell is None:
            return

        row, column = self.selected_cell

        x1 = column * self.cell_width
        y1 = row * self.cell_height

        x2 = x1 + self.cell_width
        y2 = y1 + self.cell_height

        self.canvas.create_rectangle(
            x1,
            y1,
            x2,
            y2,
            outline="#0078d4",
            width=2,
            tags="selection"
        )


So we're not modifying the underlying cell at all.

We're just drawing:

normal grid
     +
selection rectangle


on top.

7. Editing a cell

This is the part I particularly like about this architecture.

We have one Entry widget for the entire spreadsheet.

Double-click:

    def _on_double_click(self, event):

        cell = self._event_to_cell(event)

        if cell is None:
            return

        self.selected_cell = cell

        self._start_edit()


And:

    def _start_edit(self):

        row, column = self.selected_cell

        x = column * self.cell_width
        y = row * self.cell_height

        value = self.data[row][column]

        self.editor.delete(0, "end")
        self.editor.insert(0, str(value))

        self.canvas.create_window(
            x + 1,
            y + 1,
            width=self.cell_width - 2,
            height=self.cell_height - 2,
            anchor="nw",
            window=self.editor,
            tags="editor"
        )

        self.editor.focus_set()
        self.editor.select_range(0, "end")


Now the Entry literally sits on top of the Canvas cell.

It appears to the user that the cell became editable.

But it didn't.

8. Finish editing
    def _finish_edit(self, event=None):

        if self.selected_cell is None:
            return

        row, column = self.selected_cell

        self.data[row][column] = self.editor.get()

        self.canvas.delete("editor")

        self._draw_sheet()
        self._draw_selection()

        self.canvas.focus_set()


Escape is simpler:

    def _cancel_edit(self, event=None):

        self.canvas.delete("editor")

        self.canvas.focus_set()

9. Public interface

This is something I'd be fairly disciplined about.

Other classes shouldn't need to know how the spreadsheet is implemented.

For example:

    def get_cell(self, row, column):
        return self.data[row][column]


    def set_cell(self, row, column, value):

        self.data[row][column] = value

        self._draw_sheet()
        self._draw_selection()


Then your application code becomes:

sheet.set_cell(0, 0, "Name")
sheet.set_cell(0, 1, "Age")

sheet.set_cell(1, 0, "Alice")
sheet.set_cell(1, 1, 42)

print(sheet.get_cell(1, 0))


rather than application code manipulating Canvas objects.

10. Loading an entire dataset

I'd probably also have:

    def set_data(self, data):

        self.data = [
            list(row)
            for row in data
        ]

        self.rows = len(self.data)

        if self.rows:
            self.columns = max(
                len(row) for row in self.data
            )
        else:
            self.columns = 0

        # Pad short rows
        for row in self.data:
            row.extend(
                [""] * (self.columns - len(row))
            )

        self._draw_sheet()


Which means:

data = [
    ["Name", "Age", "City"],
    ["Alice", 42, "Knoxville"],
    ["Bob", 31, "Nashville"],
    ["Carol", 55, "Memphis"]
]

sheet.set_data(data)


immediately becomes:

        A             B           C
   ┌─────────────┬─────────┬─────────────┐
1  │ Name        │ Age     │ City        │
   ├─────────────┼─────────┼─────────────┤
2  │ Alice       │ 42      │ Knoxville   │
   ├─────────────┼─────────┼─────────────┤
3  │ Bob         │ 31      │ Nashville   │
   ├─────────────┼─────────┼─────────────┤
4  │ Carol       │ 55      │ Memphis     │
   └─────────────┴─────────┴─────────────┘

But there's one thing I would change next

The version above deliberately draws every cell.

That's fine for:

100 × 20 = 2,000 cells


But I wouldn't design the finished component that way.

Considering the work we've done with scrollable frames, I'd take almost exactly the same virtualization approach here.

Suppose the sheet contains:

100,000 rows × 50 columns


We absolutely don't want to create five million Canvas rectangles/text objects.

Instead, when the Canvas is 900×600 pixels, calculate:

first_visible_row
last_visible_row

first_visible_column
last_visible_column


and render only something like:

rows 518–545
columns C–L


Scrolling changes the viewport, and _redraw_visible_cells() redraws only those cells.

The underlying:

self.data


still contains everything.

That separation is important:

             SpreadsheetFrame
                    │
           ┌────────┴────────┐
           │                 │
       DATA MODEL          VIEW
           │                 │
     Python lists          Canvas
           │                 │
     100,000 rows      ~300 visible
                            cells

Where I'd take the class next

I'd build it incrementally:

Phase 1

Canvas grid
headers
scrolling
selection
Entry editing


Phase 2

arrow-key navigation
Enter / Tab movement
copy/paste
Delete
multi-cell selection


Phase 3

resizable columns
different column widths
row selection
column selection
right-click menu


Phase 4

virtualized drawing


Phase 5

Potentially:

sheet["A1"] = "Hello"

value = sheet["A1"]

sheet["B2:B20"].clear()

sheet.bind("<<CellChanged>>", callback)


And that starts becoming a genuinely useful reusable widget rather than just a grid that resembles a spreadsheet.

For your style of Tkinter development, I think the particularly interesting version would be a virtualized SpreadsheetFrame with variable-width columns. The geometry and event handling involved there are very similar to the issues you've been solving elsewhere, and we could design its internals cleanly enough that SpreadsheetFrame becomes something you can drop into multiple projects.

'''