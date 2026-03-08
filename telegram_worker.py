# -*- coding: utf-8 -*-
"""
Telegram 异步任务：聊天导出、自毁文件提取。
运行在独立线程的 asyncio 中，支持 cancel_event 立即终止。
"""
import os
import json
import asyncio
from datetime import datetime
from typing import Optional, Callable

from pyrogram import Client
from pyrogram.errors import (
    PeerIdInvalid,
    FloodWait,
    SessionPasswordNeeded,
    RPCError,
)

# 由 app 注入
def _noop(*args, **kwargs):
    pass


log_message: Callable[[str], None] = _noop
login_request: Callable[[str], str] = lambda k: ""
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def parse_target(target_input: str):
    """将用户输入解析为 chat_id 或 username。"""
    s = (target_input or "").strip()
    if not s:
        return None
    if s.startswith("https://t.me/"):
        s = s.replace("https://t.me/", "").lstrip("@")
    if s.lstrip("-").isdigit():
        return int(s)
    return s if s.startswith("@") else f"@{s}"


async def ensure_authorized(client: Client, workdir: str) -> bool:
    """若未登录则通过 login_request 向 GUI 要 phone/code/password。"""
    is_authorized = await client.connect()
    if is_authorized:
        return True

    phone = login_request("need_phone")
    if not phone:
        log_message("❌ 未输入手机号，登录取消。")
        return False

    phone = phone.strip().replace(" ", "").replace("-", "")
    if not phone.startswith("+"):
        phone = "+" + phone

    try:
        sent_code = await client.send_code(phone)
    except Exception as e:
        log_message(f"❌ 发送验证码失败: {e}")
        return False

    code = login_request("need_code")
    if not code:
        log_message("❌ 未输入验证码，登录取消。")
        return False

    try:
        await client.sign_in(phone, sent_code.phone_code_hash, code.strip())
    except SessionPasswordNeeded:
        password = login_request("need_password")
        if not password:
            log_message("❌ 未输入两步验证密码，登录取消。")
            return False
        try:
            await client.check_password(password)
        except Exception as e:
            log_message(f"❌ 两步验证失败: {e}")
            return False
    except Exception as e:
        log_message(f"❌ 登录失败: {e}")
        return False

    log_message("✅ 登录成功。")
    return True


async def run_chat_export(
    api_id: int,
    api_hash: str,
    session_name: str,
    workdir: str,
    proxy: Optional[dict],
    target_input: str,
    limit: int,
    date_start: Optional[datetime],
    date_end: Optional[datetime],
    save_dir: str,
    cancel_event: Optional[object] = None,
    on_finished: Optional[Callable[[], None]] = None,
) -> None:
    """导出聊天记录为 JSON。cancel_event 为 threading.Event，set 后下一轮循环退出。"""
    app = Client(
        name=session_name,
        api_id=api_id,
        api_hash=api_hash,
        workdir=workdir,
        proxy=proxy,
    )
    try:
        if not await ensure_authorized(app, workdir):
            return
        target = parse_target(target_input)
        if not target:
            log_message("❌ 请输入目标 ID 或 Username。")
            return
        try:
            chat = await app.get_chat(target)
            chat_name = chat.title or (getattr(chat, "first_name", None) or "Unknown")
            log_message(f"✅ 目标: {chat_name} (ID: {chat.id})")
        except PeerIdInvalid as e:
            log_message(f"❌ 无法找到目标: {e}")
            return
        except RPCError as e:
            log_message(f"❌ 连接/RPC 错误: {e}")
            return

        get_kwargs = {"chat_id": chat.id}
        if limit > 0:
            get_kwargs["limit"] = limit

        log_message("⏳ 正在拉取聊天记录...")
        chat_records = []
        msg_count = 0

        async for message in app.get_chat_history(**get_kwargs):
            if cancel_event and getattr(cancel_event, "is_set", lambda: False)():
                log_message("⏹ 已按用户请求停止导出。")
                break
            msg_count += 1
            if msg_count % 200 == 0:
                log_message(f"🔄 已拉取 {msg_count} 条消息...")

            if date_start and message.date < date_start:
                continue
            if date_end and message.date > date_end:
                continue

            if message.from_user:
                if message.from_user.is_self:
                    name = "我"
                else:
                    name = message.from_user.first_name or "Unknown"
                    if getattr(message.from_user, "last_name", None):
                        name += f" {message.from_user.last_name}"
            elif message.sender_chat:
                name = message.sender_chat.title
            else:
                name = "Unknown"

            time_str = message.date.strftime("%Y-%m-%d %H:%M:%S")
            content = message.text or message.caption or ""
            if message.photo:
                content = f"[图片] {content}".strip()
            elif message.video:
                content = f"[视频] {content}".strip()
            elif message.voice:
                content = f"[语音消息] {content}".strip()
            elif message.document:
                content = f"[文件: {message.document.file_name}] {content}".strip()
            elif message.sticker:
                content = f"[贴纸] {getattr(message.sticker, 'emoji', '') or ''}".strip()
            if not content:
                content = "[系统消息或其他无文本内容]"

            chat_records.append({"name": name, "time": time_str, "content": content})

        if not (cancel_event and getattr(cancel_event, "is_set", lambda: False)()):
            chat_records.reverse()
            safe_name = f"chat_{chat.id}.json"
            out_path = os.path.join(save_dir, safe_name)
            os.makedirs(save_dir, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(chat_records, f, ensure_ascii=False, indent=4)
            log_message(f"🎉 导出完成，共 {len(chat_records)} 条。")
            log_message(f"📁 保存至: {out_path}")
    except FloodWait as e:
        log_message(f"❌ 触发限流，请 {e.value} 秒后再试。")
    except Exception as e:
        log_message(f"❌ 导出异常: {e}")
    finally:
        await app.disconnect()
        if callable(on_finished):
            on_finished()


async def run_media_excavator(
    api_id: int,
    api_hash: str,
    session_name: str,
    workdir: str,
    proxy: Optional[dict],
    target_input: str,
    limit: int,
    save_dir: str,
    cancel_event: Optional[object] = None,
    on_finished: Optional[Callable[[], None]] = None,
) -> None:
    """扫描并下载自毁照片/视频。cancel_event 为 threading.Event。"""
    app = Client(
        name=session_name,
        api_id=api_id,
        api_hash=api_hash,
        workdir=workdir,
        proxy=proxy,
    )
    try:
        if not await ensure_authorized(app, workdir):
            return
        target = parse_target(target_input)
        if not target:
            log_message("❌ 请输入目标 ID 或 Username。")
            return
        try:
            chat = await app.get_chat(target)
            chat_title = chat.first_name or chat.title or "Unknown"
            log_message(f"✅ 目标: {chat_title} (ID: {chat.id})")
        except (PeerIdInvalid, RPCError) as e:
            log_message(f"❌ 错误: {e}")
            return

        os.makedirs(save_dir, exist_ok=True)
        log_message(f"⏳ 扫描最近 {limit} 条消息中的自毁媒体...")
        stats = {"found": 0, "success": 0, "failed": 0}

        async for message in app.get_chat_history(chat.id, limit=limit):
            if cancel_event and getattr(cancel_event, "is_set", lambda: False)():
                log_message("⏹ 已按用户请求停止提取。")
                break
            media = message.photo or message.video
            if not media:
                continue
            ttl = getattr(media, "ttl_seconds", None)
            if not ttl:
                continue

            stats["found"] += 1
            msg_time = message.date.strftime("%Y-%m-%d %H:%M:%S")
            media_type = "照片" if message.photo else "视频"
            log_message(f"[{msg_time}] 🔍 自毁{media_type} | ID: {message.id} | TTL: {ttl}s")

            ext = ".jpg" if message.photo else ".mp4"
            file_name = f"{message.id}_{int(message.date.timestamp())}_{ttl}s{ext}"
            file_path = os.path.join(save_dir, file_name)

            try:
                log_message("   ⬇️ 下载中...")
                await app.download_media(message, file_name=file_path)
                if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                    log_message(f"   ✅ 成功 ({os.path.getsize(file_path)} Bytes)")
                    stats["success"] += 1
                else:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    log_message("   ❌ 失败 (空文件)")
                    stats["failed"] += 1
            except Exception as e:
                log_message(f"   ❌ 错误: {e}")
                stats["failed"] += 1

        log_message("=" * 40)
        log_message(f"📊 发现自毁: {stats['found']} | 成功: {stats['success']} | 失败: {stats['failed']}")
        log_message(f"📁 保存目录: {os.path.abspath(save_dir)}")
    except FloodWait as e:
        log_message(f"❌ 限流，请 {e.value} 秒后再试。")
    except Exception as e:
        log_message(f"❌ 挖掘异常: {e}")
    finally:
        await app.disconnect()
        if callable(on_finished):
            on_finished()


def run_async_task(coro):
    """在独立线程中运行 asyncio 协程。"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(coro)
    finally:
        loop.close()
