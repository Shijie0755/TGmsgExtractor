# config.py - 配置加载/保存
import os
import json

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# 默认保存目录：同路径下 downloads，不存在则创建
DEFAULT_SAVE_DIR = os.path.join(SCRIPT_DIR, "downloads")
os.makedirs(DEFAULT_SAVE_DIR, exist_ok=True)

DEFAULT_CONFIG = {
    "api_id": "",
    "api_hash": "",
    "proxy_scheme": "http",
    "proxy_host": "127.0.0.1",
    "proxy_port": "7897",
    "save_directory": DEFAULT_SAVE_DIR,
    "session_name": "my_session",
    "appearance_mode": "light",
    "language": "en",
}


def load_config():
    """从 config.json 加载配置，不存在则返回默认配置。"""
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                out = DEFAULT_CONFIG.copy()
                for k, v in data.items():
                    if k in out:
                        out[k] = v
                return out
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    """将配置写入 config.json。"""
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def config_to_proxy(cfg):
    """从配置生成 Pyrogram 使用的 proxy 字典；未配置则返回 None。"""
    host = (cfg.get("proxy_host") or "").strip()
    if not host:
        return None
    scheme = (cfg.get("proxy_scheme") or "http").strip().lower()
    try:
        port = int(cfg.get("proxy_port") or 0)
    except (TypeError, ValueError):
        port = 7897
    if port <= 0:
        return None
    return {"scheme": scheme, "hostname": host, "port": port}
