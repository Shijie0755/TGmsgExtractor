# -*- coding: utf-8 -*-
"""自毁文件提取页：目标、扫描条数、下载目录、开始提取、停止。"""
import customtkinter as ctk


def create_excavator_frame(parent, app):
    """创建自毁文件提取帧，控件挂到 app，返回 (frame, i18n_list)。"""
    tr = app._tr
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    i18n_list = []

    title = ctk.CTkLabel(frame, text=tr("tab_excavator"), font=ctk.CTkFont(size=20, weight="bold"))
    title.pack(anchor="w", pady=(0, 16))
    i18n_list.append((title, "text", "tab_excavator"))

    grid = ctk.CTkFrame(frame, fg_color="transparent")
    grid.pack(fill="x")

    ctk.CTkLabel(grid, text=tr("target_label")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_excavator_target = ctk.CTkEntry(grid, width=320, placeholder_text=tr("target_placeholder"))
    app.entry_excavator_target.grid(row=0, column=1, sticky="ew", pady=6)
    ctk.CTkLabel(grid, text=tr("scan_limit_label")).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_excavator_limit = ctk.CTkEntry(grid, width=120, placeholder_text="100")
    app.entry_excavator_limit.insert(0, "100")
    app.entry_excavator_limit.grid(row=1, column=1, sticky="w", pady=6)
    ctk.CTkLabel(grid, text=tr("download_folder_label")).grid(row=2, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_excavator_save = ctk.CTkEntry(grid, width=400, placeholder_text=tr("excavator_placeholder"))
    app.entry_excavator_save.grid(row=2, column=1, sticky="ew", pady=6)
    grid.columnconfigure(1, weight=1)

    btn_row = ctk.CTkFrame(frame, fg_color="transparent")
    btn_row.pack(anchor="w", pady=16)
    app._btn_start_excavator = ctk.CTkButton(btn_row, text=tr("start_excavator_btn"), command=app._start_excavator, width=120)
    app._btn_start_excavator.pack(side="left", padx=(0, 8))
    i18n_list.append((app._btn_start_excavator, "text", "start_excavator_btn"))
    app._btn_stop_excavator = ctk.CTkButton(btn_row, text=tr("stop_excavator_btn"), command=app._stop_excavator, width=100, state="disabled")
    app._btn_stop_excavator.pack(side="left")
    i18n_list.append((app._btn_stop_excavator, "text", "stop_excavator_btn"))

    return frame, i18n_list
