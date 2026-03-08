# -*- coding: utf-8 -*-
"""
Telegram 工具 - 主窗口
- 聊天记录导出、自毁文件提取、系统设置
- 配置可导入/导出 JSON（含 API ID、API Hash 等）；Session 通过 .session 文件导入/导出
"""
import os
import sys
import json
import threading
import queue
import shutil
from datetime import datetime
from tkinter import filedialog
from typing import Optional

import customtkinter as ctk

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from config import load_config, save_config, config_to_proxy, CONFIG_PATH, DEFAULT_SAVE_DIR
from lang import TEXTS
from gui import create_settings_frame, create_export_frame, create_excavator_frame
from telegram_worker import (
    run_chat_export,
    run_media_excavator,
    run_async_task,
    log_message as _worker_log,
    login_request as _worker_login_request,
)

# 注入 worker 使用的 log/login 回调（由主线程处理）
_log_queue = queue.Queue()
_login_request_queue = queue.Queue()
_login_response_queue = queue.Queue()
_task_finished_queue = queue.Queue()


def _log_message(msg: str):
    _log_queue.put(("log", msg))


def _login_request(kind: str) -> str:
    _login_request_queue.put(kind)
    return _login_response_queue.get()


# ---------------------------------------------------------------------------
# 主题色：深色 / 浅色 下侧栏与 Log 区域
# ---------------------------------------------------------------------------
SIDEBAR_DARK = ("#2b2b2b", "#1a1a1a")
SIDEBAR_LIGHT = ("#e8e8e8", "#f0f0f0")
LOG_DARK = ("#1e1e1e", "#0d0d0d")
LOG_LIGHT = ("#f5f5f5", "#ffffff")


class TelegramToolApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.config = load_config()
        self.lang = self.config.get("language", "zh")
        if self.lang not in ("zh", "en"):
            self.lang = "zh"
        ctk.set_appearance_mode(self.config.get("appearance_mode", "dark"))

        self.title(TEXTS[self.lang].get("title", "Telegram Tool"))
        self.geometry("1000x680")
        self.minsize(800, 600)

        self._worker_thread: Optional[threading.Thread] = None
        self._cancel_export = threading.Event()
        self._cancel_excavator = threading.Event()
        self._i18n: list = []

        self._build_ui()
        self._apply_theme_colors()
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        self._poll_queues()

    def _tr(self, key: str) -> str:
        return TEXTS.get(self.lang, TEXTS["zh"]).get(key, key)

    def _build_ui(self):
        # 侧边栏
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=SIDEBAR_DARK)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self._label_sidebar_title = ctk.CTkLabel(
            self.sidebar, text=self._tr("sidebar_title"), font=ctk.CTkFont(size=18, weight="bold")
        )
        self._label_sidebar_title.pack(pady=(24, 32), padx=20, anchor="w")
        self._i18n.append((self._label_sidebar_title, "text", "sidebar_title"))

        def _make_sidebar_btn(text_key: str, command, width=160):
            """可点击的侧边栏行：整块区域（含前方 emoji）均响应点击，避免 Windows 下 emoji 区域不触发。"""
            f = ctk.CTkFrame(self.sidebar, fg_color="transparent", corner_radius=6, cursor="hand2", height=36)
            lbl = ctk.CTkLabel(f, text=self._tr(text_key), anchor="w")
            lbl.pack(side="left", fill="x", expand=True, padx=12, pady=8)
            f.pack_propagate(False)

            def _on_click(event=None):
                command()

            f.bind("<Button-1>", _on_click)
            lbl.bind("<Button-1>", _on_click)
            f.pack(pady=6, padx=20, fill="x")
            return f, lbl, text_key

        self._sidebar_export_frame, self._sidebar_export_label, _ = _make_sidebar_btn("btn_export", self._show_export)
        self._i18n.append((self._sidebar_export_label, "text", "btn_export"))
        self._sidebar_excavator_frame, self._sidebar_excavator_label, _ = _make_sidebar_btn("btn_excavator", self._show_excavator)
        self._i18n.append((self._sidebar_excavator_label, "text", "btn_excavator"))
        self._sidebar_settings_frame, self._sidebar_settings_label, _ = _make_sidebar_btn("btn_settings", self._show_settings)
        self._i18n.append((self._sidebar_settings_label, "text", "btn_settings"))

        self.btn_export = self._sidebar_export_frame
        self.btn_excavator = self._sidebar_excavator_frame
        self.btn_settings = self._sidebar_settings_frame

        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(side="left", fill="both", expand=True, padx=16, pady=16)

        self.content_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)

        self._label_log = ctk.CTkLabel(main_container, text=self._tr("log_label"), font=ctk.CTkFont(size=12, weight="bold"))
        self._label_log.pack(anchor="w", pady=(14, 0))
        self._i18n.append((self._label_log, "text", "log_label"))
        self.log_text = ctk.CTkTextbox(
            main_container, height=180,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color=LOG_DARK, border_width=1, corner_radius=6,
        )
        self.log_text.pack(fill="x", pady=(4, 12))

        self.settings_frame, i18n_s = create_settings_frame(self.content_frame, self)
        self._i18n.extend(i18n_s)
        self.export_frame, i18n_e = create_export_frame(self.content_frame, self)
        self._i18n.extend(i18n_e)
        self.excavator_frame, i18n_x = create_excavator_frame(self.content_frame, self)
        self._i18n.extend(i18n_x)

        self._load_config()
        self._show_export()

    def _apply_theme_colors(self):
        """根据当前外观设置侧栏与 Log 颜色。"""
        mode = ctk.get_appearance_mode().lower()
        if mode == "light":
            self.sidebar.configure(fg_color=SIDEBAR_LIGHT)
            self.log_text.configure(fg_color=LOG_LIGHT)
        else:
            self.sidebar.configure(fg_color=SIDEBAR_DARK)
            self.log_text.configure(fg_color=LOG_DARK)

    def _show_frame(self, frame):
        for child in self.content_frame.winfo_children():
            child.pack_forget()
        frame.pack(fill="both", expand=True)

    def _show_export(self):
        self._show_frame(self.export_frame)

    def _show_excavator(self):
        self._show_frame(self.excavator_frame)

    def _show_settings(self):
        self._show_frame(self.settings_frame)
        self._load_config()

    def _on_appearance_change(self, value: str):
        mode = "light" if value == self._tr("appearance_light") else "dark"
        ctk.set_appearance_mode(mode)
        self.config["appearance_mode"] = mode
        save_config(self.config)
        self._apply_theme_colors()

    def _on_language_change(self, value: str):
        new_lang = "zh" if value == self._tr("lang_zh") else "en"
        if new_lang == self.lang:
            return
        self.lang = new_lang
        self.config["language"] = self.lang
        save_config(self.config)
        self.title(self._tr("title"))
        for w, attr, key in self._i18n:
            try:
                w.configure(**{attr: self._tr(key)})
            except Exception:
                pass
        self.opt_appearance.configure(values=[self._tr("appearance_light"), self._tr("appearance_dark")])
        self.opt_appearance.set(self._tr("appearance_dark") if self.config.get("appearance_mode") == "dark" else self._tr("appearance_light"))
        self.opt_language.configure(values=[self._tr("lang_zh"), self._tr("lang_en")])
        self.opt_language.set(self._tr("lang_zh") if self.lang == "zh" else self._tr("lang_en"))

    def _import_session(self):
        path = filedialog.askopenfilename(
            title=self._tr("dialog_select_session"),
            filetypes=[("Session", "*.session"), ("All", "*.*")],
            initialdir=SCRIPT_DIR,
        )
        if not path or not os.path.isfile(path):
            return
        session_name = (self.entry_session_name.get() or "").strip() or "my_session"
        dest = os.path.join(SCRIPT_DIR, f"{session_name}.session")
        tmp = dest + ".tmp"
        try:
            with open(path, "rb") as f:
                data = f.read()
            with open(tmp, "wb") as f:
                f.write(data)
            if os.path.exists(dest):
                try:
                    os.remove(dest)
                except OSError as e:
                    if getattr(e, "winerror", e.errno) == 32 or e.errno == 13:
                        try:
                            os.remove(tmp)
                        except Exception:
                            pass
                        _log_message(
                            "❌ 导入失败: 目标 Session 文件正被占用。请关闭使用该 Session 的程序（如本程序的导出/提取任务），或重启本程序后再试。"
                            if self.lang == "zh"
                            else f"❌ Import failed: {e}. Close any program using the session file or restart this app."
                        )
                        return
                    raise
            os.rename(tmp, dest)
            _log_message(f"✅ Session 已导入: {dest}")
        except Exception as e:
            for p in (tmp,):
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass
            _log_message(f"❌ 导入失败: {e}")

    def _export_session(self):
        session_name = (self.entry_session_name.get() or "").strip() or self.config.get("session_name", "my_session")
        src = os.path.join(SCRIPT_DIR, f"{session_name}.session")
        if not os.path.isfile(src):
            _log_message(f"❌ 未找到 Session 文件: {src}")
            return
        path = filedialog.asksaveasfilename(
            title=self._tr("dialog_save_session"),
            defaultextension=".session",
            filetypes=[("Session", "*.session"), ("All", "*.*")],
            initialdir=SCRIPT_DIR,
        )
        if not path:
            return
        try:
            shutil.copy2(src, path)
            _log_message(f"✅ Session 已导出: {path}")
        except Exception as e:
            _log_message(f"❌ 导出失败: {e}")

    def _import_config(self):
        """从 JSON 文件导入配置（API ID、API Hash、代理、保存目录、Session 名称等），并写入当前配置。"""
        path = filedialog.askopenfilename(
            title=self._tr("dialog_select_config"),
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
            initialdir=SCRIPT_DIR,
        )
        if not path or not os.path.isfile(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            _log_message(f"❌ 配置文件读取失败: {e}")
            return
        allowed = {"api_id", "api_hash", "proxy_scheme", "proxy_host", "proxy_port", "save_directory", "session_name", "appearance_mode", "language"}
        for k, v in data.items():
            if k not in allowed:
                continue
            if v is None:
                v = ""
            self.config[k] = str(v).strip() if isinstance(v, str) else v
        if "api_id" in data:
            self.config["api_id"] = str(self.config.get("api_id", ""))
        self.config["session_name"] = self.config.get("session_name", "").strip() or "my_session"
        self.config["proxy_scheme"] = self.config.get("proxy_scheme", "").strip() or "http"
        self.config["save_directory"] = self.config.get("save_directory", "").strip() or DEFAULT_SAVE_DIR
        save_config(self.config)
        self._load_config()
        _log_message("✅ 配置已导入（API ID、API Hash 等已更新）" if self.lang == "zh" else "✅ Config imported (API ID, API Hash, etc. updated)")

    def _export_config(self):
        """将当前配置导出为 JSON 文件（含 API ID、API Hash、代理等），便于备份或迁移。"""
        path = filedialog.asksaveasfilename(
            title=self._tr("dialog_save_config"),
            defaultextension=".json",
            initialfile="my_config",
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
            initialdir=SCRIPT_DIR,
        )
        if not path:
            return
        cfg = self._get_effective_config()
        out = {k: cfg.get(k) for k in ("api_id", "api_hash", "proxy_scheme", "proxy_host", "proxy_port", "save_directory", "session_name", "appearance_mode", "language")}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=2)
            _log_message(f"✅ 配置已导出: {path}" if self.lang == "zh" else f"✅ Config exported: {path}")
        except Exception as e:
            _log_message(f"❌ 导出失败: {e}")

    def _load_config(self):
        self.config = load_config()
        self.lang = self.config.get("language", "zh")
        if self.lang not in ("zh", "en"):
            self.lang = "zh"
        for attr in ("entry_api_id", "entry_api_hash", "entry_proxy_scheme", "entry_proxy_host", "entry_proxy_port", "entry_save_dir", "entry_session_name"):
            w = getattr(self, attr, None)
            if w and hasattr(w, "delete"):
                w.delete(0, "end")
        self.entry_api_id.insert(0, str(self.config.get("api_id", "")))
        self.entry_api_hash.insert(0, self.config.get("api_hash", ""))
        self.entry_proxy_scheme.insert(0, self.config.get("proxy_scheme", "http"))
        self.entry_proxy_host.insert(0, self.config.get("proxy_host", ""))
        self.entry_proxy_port.insert(0, str(self.config.get("proxy_port", "")))
        self.entry_save_dir.insert(0, self.config.get("save_directory", ""))
        self.entry_session_name.insert(0, self.config.get("session_name", "my_session"))
        ctk.set_appearance_mode(self.config.get("appearance_mode", "dark"))
        self._apply_theme_colors()
        self.opt_appearance.configure(values=[self._tr("appearance_light"), self._tr("appearance_dark")])
        self.opt_appearance.set(self._tr("appearance_dark") if self.config.get("appearance_mode") == "dark" else self._tr("appearance_light"))
        self.opt_language.configure(values=[self._tr("lang_zh"), self._tr("lang_en")])
        self.opt_language.set(self._tr("lang_zh") if self.lang == "zh" else self._tr("lang_en"))

    def _save_config_from_ui(self):
        """从当前控件写入 config 并保存（关闭窗口时调用）。"""
        self.config["api_id"] = self.entry_api_id.get().strip()
        self.config["api_hash"] = self.entry_api_hash.get().strip()
        self.config["proxy_scheme"] = self.entry_proxy_scheme.get().strip() or "http"
        self.config["proxy_host"] = self.entry_proxy_host.get().strip()
        self.config["proxy_port"] = self.entry_proxy_port.get().strip()
        self.config["save_directory"] = self.entry_save_dir.get().strip() or DEFAULT_SAVE_DIR
        self.config["session_name"] = self.entry_session_name.get().strip() or "my_session"
        self.config["appearance_mode"] = "dark" if self.opt_appearance.get() == self._tr("appearance_dark") else "light"
        self.config["language"] = "zh" if self.opt_language.get() == self._tr("lang_zh") else "en"
        save_config(self.config)

    def _on_closing(self):
        self._save_config_from_ui()
        self.destroy()

    def _get_effective_config(self):
        cfg = self.config.copy()
        cfg["api_id"] = self.entry_api_id.get().strip()
        cfg["api_hash"] = self.entry_api_hash.get().strip()
        cfg["proxy_scheme"] = self.entry_proxy_scheme.get().strip() or "http"
        cfg["proxy_host"] = self.entry_proxy_host.get().strip()
        cfg["proxy_port"] = self.entry_proxy_port.get().strip()
        cfg["save_directory"] = self.entry_save_dir.get().strip() or DEFAULT_SAVE_DIR
        cfg["session_name"] = self.entry_session_name.get().strip() or "my_session"
        return cfg

    def _parse_date(self, s: str) -> Optional[datetime]:
        if not (s and s.strip()):
            return None
        s = s.strip()
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(s, fmt)
            except ValueError:
                continue
        return None

    def _stop_export(self):
        self._cancel_export.set()

    def _stop_excavator(self):
        self._cancel_excavator.set()

    def _start_export(self):
        cfg = self._get_effective_config()
        try:
            api_id = int(cfg["api_id"])
        except (TypeError, ValueError):
            self._append_log("❌ 请填写有效的 API ID。" if self.lang == "zh" else "Please enter a valid API ID.")
            return
        if not cfg["api_hash"]:
            self._append_log("❌ 请填写 API Hash。" if self.lang == "zh" else "Please enter API Hash.")
            return
        target = self.entry_export_target.get().strip()
        limit_str = self.entry_export_limit.get().strip()
        limit = int(limit_str) if limit_str.isdigit() else 0
        date_start = self._parse_date(self.entry_export_date_start.get())
        date_end = self._parse_date(self.entry_export_date_end.get())
        save_dir = cfg["save_directory"] or DEFAULT_SAVE_DIR
        proxy = config_to_proxy(cfg)
        session_name = cfg.get("session_name", "my_session")

        self._cancel_export.clear()
        self._btn_start_export.configure(state="disabled")
        self._btn_stop_export.configure(state="normal")
        self._append_log("=" * 40)
        self._append_log("📤 开始导出..." if self.lang == "zh" else "📤 Starting export...")

        def on_done():
            _task_finished_queue.put("export")

        def task():
            import telegram_worker as tw
            tw.log_message = _log_message
            tw.login_request = _login_request
            run_async_task(
                run_chat_export(
                    api_id=api_id,
                    api_hash=cfg["api_hash"],
                    session_name=session_name,
                    workdir=SCRIPT_DIR,
                    proxy=proxy,
                    target_input=target,
                    limit=limit,
                    date_start=date_start,
                    date_end=date_end,
                    save_dir=save_dir,
                    cancel_event=self._cancel_export,
                    on_finished=on_done,
                )
            )

        self._worker_thread = threading.Thread(target=task, daemon=True)
        self._worker_thread.start()

    def _start_excavator(self):
        cfg = self._get_effective_config()
        try:
            api_id = int(cfg["api_id"])
        except (TypeError, ValueError):
            self._append_log("❌ 请填写有效的 API ID。" if self.lang == "zh" else "Please enter a valid API ID.")
            return
        if not cfg["api_hash"]:
            self._append_log("❌ 请填写 API Hash。" if self.lang == "zh" else "Please enter API Hash.")
            return
        target = self.entry_excavator_target.get().strip()
        limit_str = self.entry_excavator_limit.get().strip()
        limit = int(limit_str) if limit_str.isdigit() else 100
        save_dir = self.entry_excavator_save.get().strip() or os.path.join(cfg["save_directory"] or DEFAULT_SAVE_DIR, "History_TTL_Downloads")
        proxy = config_to_proxy(cfg)
        session_name = cfg.get("session_name", "my_session")

        self._cancel_excavator.clear()
        self._btn_start_excavator.configure(state="disabled")
        self._btn_stop_excavator.configure(state="normal")
        self._append_log("=" * 40)
        self._append_log("🕵️ 开始自毁文件提取..." if self.lang == "zh" else "🕵️ Starting extract...")

        def on_done():
            _task_finished_queue.put("excavator")

        def task():
            import telegram_worker as tw
            tw.log_message = _log_message
            tw.login_request = _login_request
            run_async_task(
                run_media_excavator(
                    api_id=api_id,
                    api_hash=cfg["api_hash"],
                    session_name=session_name,
                    workdir=SCRIPT_DIR,
                    proxy=proxy,
                    target_input=target,
                    limit=limit,
                    save_dir=save_dir,
                    cancel_event=self._cancel_excavator,
                    on_finished=on_done,
                )
            )

        self._worker_thread = threading.Thread(target=task, daemon=True)
        self._worker_thread.start()

    def _append_log(self, msg: str):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")

    def _poll_queues(self):
        try:
            while True:
                kind, payload = _log_queue.get_nowait()
                if kind == "log":
                    self.after(0, lambda m=payload: self._append_log(m))
        except queue.Empty:
            pass
        try:
            task_type = _task_finished_queue.get_nowait()
            if task_type == "export":
                self._btn_start_export.configure(state="normal")
                self._btn_stop_export.configure(state="disabled")
            elif task_type == "excavator":
                self._btn_start_excavator.configure(state="normal")
                self._btn_stop_excavator.configure(state="disabled")
        except queue.Empty:
            pass
        try:
            req = _login_request_queue.get_nowait()
            if req == "need_phone":
                dialog = ctk.CTkInputDialog(text=self._tr("login_phone_prompt"), title=self._tr("login_phone_title"))
                value = dialog.get_input()
                _login_response_queue.put(value or "")
            elif req == "need_code":
                dialog = ctk.CTkInputDialog(text=self._tr("login_code_prompt"), title=self._tr("login_code_title"))
                value = dialog.get_input()
                _login_response_queue.put(value or "")
            elif req == "need_password":
                dialog = ctk.CTkInputDialog(text=self._tr("login_password_prompt"), title=self._tr("login_password_title"))
                value = dialog.get_input()
                _login_response_queue.put(value or "")
        except queue.Empty:
            pass
        self.after(100, self._poll_queues)


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    app = TelegramToolApp()
    app.mainloop()


if __name__ == "__main__":
    main()
