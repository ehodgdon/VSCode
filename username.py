import tkinter as tk
from tkinter import E, W

import base
import sys

def clicked(root):
    root.destroy()


def username_password():
    tk_window = tk.Toplevel()

    username = tk.StringVar()
    password = tk.StringVar()

    # window
    tk_window.title('zyBooks sign on')

    tk_frame = tk.Frame(tk_window)
    tk_frame.grid_propagate(True)
    tk_frame.grid_columnconfigure(0, weight=1)
    tk_frame.grid_columnconfigure(1, weight=1)

    # username label and text entry box
    tk.Label(tk_frame, text="zyBooks User Name").grid(row=0, column=0, pady=5, sticky=E)
    tk.Entry(tk_frame, textvariable=username, width=30).grid(row=0, column=1, pady=5, sticky=W)

    # password label and password entry box
    tk.Label(tk_frame, text="Password").grid(row=1, column=0, sticky=E)
    tk.Entry(tk_frame, textvariable=password, show='*', width=30).grid(row=1, column=1, sticky=W)

    # login button
    tk.Button(tk_frame, text="Continue", command=tk_window.quit).grid(row=3, pady=10, columnspan=2, column=0,
                                                                      sticky=E + W)

    tk_frame.grid(column=0, row=0, padx=15, pady=15, sticky=E + W)

    tk_window.mainloop()
    tk_window.destroy()

    if len(username.get().strip()) != 0:
        base.username = username.get()
        base.password = password.get()
    else:
        if len(sys.argv) == 4:   # 0: main.py; 1: directory path or 'default'; 2: username; 3: password
            base.username = sys.argv[2]
            base.password = sys.argv[3]
        else:
            print('Static username/password missing')
            SystemExit(1)

        # static.username = 'e.hodgdon@snhu.edu'
        # static.password = 'Taffeta8#'

    return username.get(), password.get()


if __name__ == "__main__":
    print(username_password())
