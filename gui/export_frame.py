# -*- coding: utf-8 -*-
"""聊天记录导出页：目标、条数、日期范围、开始导出、停止。"""
import customtkinter as ctk


def create_export_frame(parent, app):
    """创建导出帧，控件挂到 app，返回 (frame, i18n_list)。"""
    tr = app._tr
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    i18n_list = []

    title = ctk.CTkLabel(frame, text=tr("tab_export"), font=ctk.CTkFont(size=20, weight="bold"))
    title.pack(anchor="w", pady=(0, 16))
    i18n_list.append((title, "text", "tab_export"))

    grid = ctk.CTkFrame(frame, fg_color="transparent")
    grid.pack(fill="x")

    ctk.CTkLabel(grid, text=tr("target_label")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_export_target = ctk.CTkEntry(grid, width=320, placeholder_text=tr("target_placeholder"))
    app.entry_export_target.grid(row=0, column=1, sticky="ew", pady=6)
    ctk.CTkLabel(grid, text=tr("msg_limit_label")).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_export_limit = ctk.CTkEntry(grid, width=120, placeholder_text="0")
    app.entry_export_limit.insert(0, "0")
    app.entry_export_limit.grid(row=1, column=1, sticky="w", pady=6)
    ctk.CTkLabel(grid, text=tr("start_date_label")).grid(row=2, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_export_date_start = ctk.CTkEntry(grid, width=200, placeholder_text=tr("date_placeholder"))
    app.entry_export_date_start.grid(row=2, column=1, sticky="w", pady=6)
    ctk.CTkLabel(grid, text=tr("end_date_label")).grid(row=3, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_export_date_end = ctk.CTkEntry(grid, width=200, placeholder_text=tr("date_placeholder"))
    app.entry_export_date_end.grid(row=3, column=1, sticky="w", pady=6)
    grid.columnconfigure(1, weight=1)

    btn_row = ctk.CTkFrame(frame, fg_color="transparent")
    btn_row.pack(anchor="w", pady=16)
    app._btn_start_export = ctk.CTkButton(btn_row, text=tr("start_export_btn"), command=app._start_export, width=120)
    app._btn_start_export.pack(side="left", padx=(0, 8))
    i18n_list.append((app._btn_start_export, "text", "start_export_btn"))
    app._btn_stop_export = ctk.CTkButton(btn_row, text=tr("stop_export_btn"), command=app._stop_export, width=100, state="disabled")
    app._btn_stop_export.pack(side="left")
    i18n_list.append((app._btn_stop_export, "text", "stop_export_btn"))

    return frame, i18n_list
