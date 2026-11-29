"""
select_files.py

Tkinter file-selection helper.

select_files(root, folder_name) shows files/folders from a folder in the current
working directory and returns a list of absolute paths for selected files.
Selecting folders navigates into additional panes. Panes 2 and 3 are hidden
until needed.

Copilot prompt
In Python with TKinter, write a function, select_files, saved as select_files.py, that accepts two arguments: the first, a Tk object named root, and the second, the name of a folder in the current working directory. The function should:
1. Display the files and folders in the folder that was specified.
2. Allow the user to select a single folder or multiple files.
3. If the user were to select a second folder, de-select the first folder.
4. If the user selects a file or files, return the full path for each of the files in a list.
5. If the user selects a folder, in a separate list, display the folders and files in that folder
6. Apply the same logic as the first list in the selection process
7. If the user selects a folder the second time, create a third list containing just the files
   in that folder.
8. Any return should be a list of the full path to the files selected or an empty list.
9. Create a 'if __name__ == "__main__":' block to test the function.
10. The sizes of the three lists are limited only by the width of the screen.
11. The lists can be either positioned horizontally or vertically.
12. If necessary, the lists should have scroll bars.
13. Do not show the second and third lists until necessary.
14. Code in a similar fashion as a FileDialog box

"""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox
from typing import List, Optional


class _FileSelectionDialog(tk.Toplevel):
    """Internal modal dialog for select_files()."""

    def __init__(self, root: tk.Tk, start_folder: str):
        super().__init__(root)

        self.root = root
        self.start_folder = os.path.abspath(start_folder)
        self.result: List[str] = []

        # Each pane has a directory and a list of absolute paths corresponding
        # to the visible listbox rows.
        self.pane_dirs: List[Optional[str]] = [self.start_folder, None, None]
        self.pane_entries: List[List[str]] = [[], [], []]

        self.pane_frames: List[tk.Frame] = []
        self.listboxes: List[tk.Listbox] = []
        self.status_vars: List[tk.StringVar] = []

        # Track whether the current valid selection is files or a folder.
        self.current_file_pane: Optional[int] = None
        self.selected_folder_pane: Optional[int] = None
        self.selected_folder_path: Optional[str] = None

        # Prevent selection event recursion while changing selections in code.
        self._suppress_select_event = False

        self.title("Select files")
        self.transient(root)
        self.grab_set()

        self._build_ui()
        self._populate_pane(0, self.start_folder)
        self._hide_pane(1)
        self._hide_pane(2)
        self._center_on_screen()

        # Make sure the dialog is painted even when root is withdrawn.
        self.deiconify()
        self.lift()
        self.focus_force()
        self.update_idletasks()
        self.update()

        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.wait_window(self)

    def _build_ui(self) -> None:
        main = tk.Frame(self, padx=10, pady=10)
        main.pack(fill=tk.BOTH, expand=True)

        screen_width = max(self.winfo_screenwidth(), 900)
        pane_width_chars = max(24, min(60, (screen_width // 3 - 70) // 8))
        pane_height_rows = 24

        self.panes_container = tk.Frame(main)
        self.panes_container.pack(fill=tk.BOTH, expand=True)

        for pane_index in range(3):
            pane = tk.Frame(self.panes_container, padx=4, pady=4)
            pane.grid(row=0, column=pane_index, sticky="nsew")
            self.panes_container.columnconfigure(pane_index, weight=1)
            self.panes_container.rowconfigure(0, weight=1)
            self.pane_frames.append(pane)

            tk.Label(pane, text=f"List {pane_index + 1}", anchor="w").pack(fill=tk.X)

            list_frame = tk.Frame(pane)
            list_frame.pack(fill=tk.BOTH, expand=True)

            yscroll = tk.Scrollbar(list_frame, orient=tk.VERTICAL)
            xscroll = tk.Scrollbar(list_frame, orient=tk.HORIZONTAL)

            lb = tk.Listbox(
                list_frame,
                selectmode=tk.EXTENDED,
                exportselection=False,
                width=pane_width_chars,
                height=pane_height_rows,
                yscrollcommand=yscroll.set,
                xscrollcommand=xscroll.set,
            )
            yscroll.config(command=lb.yview)
            xscroll.config(command=lb.xview)

            lb.grid(row=0, column=0, sticky="nsew")
            yscroll.grid(row=0, column=1, sticky="ns")
            xscroll.grid(row=1, column=0, sticky="ew")
            list_frame.rowconfigure(0, weight=1)
            list_frame.columnconfigure(0, weight=1)

            lb.bind("<<ListboxSelect>>", lambda event, i=pane_index: self._on_select(i))
            lb.bind("<Double-Button-1>", lambda event, i=pane_index: self._on_double_click(i))

            status = tk.StringVar(value="")
            tk.Label(pane, textvariable=status, anchor="w", fg="gray30").pack(fill=tk.X)

            self.listboxes.append(lb)
            self.status_vars.append(status)

        buttons = tk.Frame(main, pady=8)
        buttons.pack(fill=tk.X)
        tk.Button(buttons, text="OK", width=12, command=self._ok).pack(side=tk.RIGHT, padx=(6, 0))
        tk.Button(buttons, text="Cancel", width=12, command=self._cancel).pack(side=tk.RIGHT)

    def _center_on_screen(self) -> None:
        self.update_idletasks()
        width = min(max(self.winfo_reqwidth(), 350), self.winfo_screenwidth() - 40)
        height = min(max(self.winfo_reqheight(), 300), self.winfo_screenheight() - 80)
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _show_pane(self, pane_index: int) -> None:
        self.pane_frames[pane_index].grid()
        self._center_on_screen()

    def _hide_pane(self, pane_index: int) -> None:
        self.pane_frames[pane_index].grid_remove()
        self._center_on_screen()

    @staticmethod
    def _display_name(path: str) -> str:
        name = os.path.basename(path)
        if os.path.isdir(path):
            return f"[Folder] {name}"
        return name

    def _clear_pane(self, pane_index: int) -> None:
        self.listboxes[pane_index].delete(0, tk.END)
        self.pane_dirs[pane_index] = None
        self.pane_entries[pane_index] = []
        self.status_vars[pane_index].set("")

    def _clear_and_hide_panes_after(self, pane_index: int) -> None:
        for i in range(pane_index + 1, 3):
            self._clear_pane(i)
            self._hide_pane(i)

    def _populate_pane(self, pane_index: int, folder: str, files_only: bool = False) -> None:
        folder = os.path.abspath(folder)
        lb = self.listboxes[pane_index]
        lb.delete(0, tk.END)

        try:
            paths = [os.path.join(folder, name) for name in os.listdir(folder)]
        except OSError as exc:
            messagebox.showerror("Unable to open folder", str(exc), parent=self)
            self._clear_pane(pane_index)
            return

        if files_only:
            paths = [path for path in paths if os.path.isfile(path)]
        else:
            paths = [path for path in paths if os.path.isdir(path) or os.path.isfile(path)]

        # Folders first, then files, alphabetically within each group.
        paths.sort(key=lambda p: (not os.path.isdir(p), os.path.basename(p).lower()))

        self.pane_dirs[pane_index] = folder
        self.pane_entries[pane_index] = paths

        for path in paths:
            lb.insert(tk.END, self._display_name(path))

        noun = "files" if files_only else "items"
        self.status_vars[pane_index].set(f"{len(paths)} {noun}: {folder}")

    def _selected_paths(self, pane_index: int) -> List[str]:
        entries = self.pane_entries[pane_index]
        return [entries[i] for i in self.listboxes[pane_index].curselection() if i < len(entries)]

    def _clear_all_selections_except(self, keep_pane: int) -> None:
        for i, lb in enumerate(self.listboxes):
            if i != keep_pane:
                lb.selection_clear(0, tk.END)

    def _select_only_this_folder(self, pane_index: int, folder_path: str) -> None:
        lb = self.listboxes[pane_index]
        entries = self.pane_entries[pane_index]

        self._suppress_select_event = True
        try:
            lb.selection_clear(0, tk.END)
            for row, path in enumerate(entries):
                if path == folder_path:
                    lb.selection_set(row)
                    lb.activate(row)
                    lb.see(row)
                    break
            self._clear_all_selections_except(pane_index)
        finally:
            self._suppress_select_event = False

        self.selected_folder_pane = pane_index
        self.selected_folder_path = folder_path
        self.current_file_pane = None

        self._clear_and_hide_panes_after(pane_index)

        if pane_index == 0:
            # First folder selection: show folders and files in List 2.
            self._populate_pane(1, folder_path, files_only=False)
            self._show_pane(1)
        elif pane_index == 1:
            # Second folder selection: show only files in List 3.
            self._populate_pane(2, folder_path, files_only=True)
            self._show_pane(2)
        # List 3 contains files only, so it does not navigate deeper.

    def _select_files_in_pane(self, pane_index: int) -> None:
        self.current_file_pane = pane_index
        self.selected_folder_pane = None
        self.selected_folder_path = None

        self._suppress_select_event = True
        try:
            self._clear_all_selections_except(pane_index)
        finally:
            self._suppress_select_event = False

    def _on_select(self, pane_index: int) -> None:
        if self._suppress_select_event:
            return

        selected_paths = self._selected_paths(pane_index)
        if not selected_paths:
            return

        selected_folders = [path for path in selected_paths if os.path.isdir(path)]
        selected_files = [path for path in selected_paths if os.path.isfile(path)]

        if selected_folders:
            # A folder selection is exclusive. If a user selects a second folder,
            # the previous folder selection is automatically cleared.
            self._select_only_this_folder(pane_index, selected_folders[-1])
        elif selected_files:
            # Multiple files are allowed, but only from one pane at a time.
            self._select_files_in_pane(pane_index)

    def _on_double_click(self, pane_index: int) -> None:
        selected_paths = self._selected_paths(pane_index)
        if len(selected_paths) == 1 and os.path.isdir(selected_paths[0]):
            self._select_only_this_folder(pane_index, selected_paths[0])

    def _ok(self) -> None:
        if self.current_file_pane is None:
            self.result = []
        else:
            self.result = [
                path
                for path in self._selected_paths(self.current_file_pane)
                if os.path.isfile(path)
            ]
        self.destroy()

    def _cancel(self) -> None:
        self.result = []
        self.destroy()


def select_files(root: tk.Tk, folder_name: str) -> List[str]:
    """
    Display files/folders from folder_name and return selected file paths.

    Parameters
    ----------
    root:
        A Tk object.
    folder_name:
        Name of a folder in the current working directory.

    Returns
    -------
    list[str]
        Absolute paths for selected files. Returns an empty list if the user
        cancels, closes the dialog, or selects only folders.
    """
    folder_path = os.path.abspath(os.path.join(os.getcwd(), folder_name))

    if not os.path.isdir(folder_path):
        messagebox.showerror(
            "Folder not found",
            f"The folder does not exist in the current working directory:\n{folder_path}",
            parent=root,
        )
        return []

    dialog = _FileSelectionDialog(root, folder_path)
    return dialog.result


if __name__ == "__main__":
    # Test driver.
    # This assumes there is a folder named "test_folder" in the current working
    # directory. Change test_folder below if you want to test another folder.


    root = tk.Tk()
    # root.withdraw()

    selected_files = select_files(root, "worddata")

    print("Selected files:")
    print(selected_files)

    root.destroy()
