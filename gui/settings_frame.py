# -*- coding: utf-8 -*-
"""系统设置页：API、代理、保存目录、Session 导入/导出、外观、语言。不含 JSON 导入/导出按钮。"""
import customtkinter as ctk


def create_settings_frame(parent, app):
    """创建设置帧，将控件挂到 app 上，返回 (frame, i18n_list)。"""
    tr = app._tr
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    i18n_list = []

    title = ctk.CTkLabel(frame, text=tr("tab_settings"), font=ctk.CTkFont(size=20, weight="bold"))
    title.pack(anchor="w", pady=(0, 16))
    i18n_list.append((title, "text", "tab_settings"))

    grid = ctk.CTkFrame(frame, fg_color="transparent")
    grid.pack(fill="x")

    row = 0
    ctk.CTkLabel(grid, text=tr("api_id")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_api_id = ctk.CTkEntry(grid, width=280, placeholder_text="12345678")
    app.entry_api_id.grid(row=row, column=1, sticky="ew", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("api_hash")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_api_hash = ctk.CTkEntry(grid, width=280, placeholder_text="32位十六进制")
    app.entry_api_hash.grid(row=row, column=1, sticky="ew", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("proxy_scheme")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_proxy_scheme = ctk.CTkEntry(grid, width=120, placeholder_text="http / socks5")
    app.entry_proxy_scheme.grid(row=row, column=1, sticky="w", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("proxy_host")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_proxy_host = ctk.CTkEntry(grid, width=200, placeholder_text=tr("proxy_placeholder"))
    app.entry_proxy_host.grid(row=row, column=1, sticky="w", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("proxy_port")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_proxy_port = ctk.CTkEntry(grid, width=100, placeholder_text=tr("proxy_port_placeholder"))
    app.entry_proxy_port.grid(row=row, column=1, sticky="w", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("save_directory")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_save_dir = ctk.CTkEntry(grid, width=400, placeholder_text=tr("save_dir_placeholder"))
    app.entry_save_dir.grid(row=row, column=1, sticky="ew", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("session_name_label")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.entry_session_name = ctk.CTkEntry(grid, width=200, placeholder_text="my_session")
    app.entry_session_name.grid(row=row, column=1, sticky="w", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("appearance_label")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.opt_appearance = ctk.CTkOptionMenu(
        grid, width=120,
        values=[tr("appearance_light"), tr("appearance_dark")],
        command=app._on_appearance_change,
    )
    app.opt_appearance.grid(row=row, column=1, sticky="w", pady=6)
    row += 1
    ctk.CTkLabel(grid, text=tr("language_label")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
    app.opt_language = ctk.CTkOptionMenu(
        grid, width=120,
        values=[tr("lang_zh"), tr("lang_en")],
        command=app._on_language_change,
    )
    app.opt_language.grid(row=row, column=1, sticky="w", pady=6)

    grid.columnconfigure(1, weight=1)

    btn_row = ctk.CTkFrame(frame, fg_color="transparent")
    btn_row.pack(fill="x", pady=16)
    b_import = ctk.CTkButton(btn_row, text=tr("import_session_btn"), command=app._import_session)
    b_import.pack(side="left", padx=(0, 8))
    i18n_list.append((b_import, "text", "import_session_btn"))
    b_export = ctk.CTkButton(btn_row, text=tr("export_session_btn"), command=app._export_session)
    b_export.pack(side="left", padx=(0, 8))
    i18n_list.append((b_export, "text", "export_session_btn"))
    b_import_cfg = ctk.CTkButton(btn_row, text=tr("import_config_btn"), command=app._import_config)
    b_import_cfg.pack(side="left", padx=(0, 8))
    i18n_list.append((b_import_cfg, "text", "import_config_btn"))
    b_export_cfg = ctk.CTkButton(btn_row, text=tr("export_config_btn"), command=app._export_config)
    b_export_cfg.pack(side="left")
    i18n_list.append((b_export_cfg, "text", "export_config_btn"))

    return frame, i18n_list
