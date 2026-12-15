from __future__ import annotations

import argparse
import ipaddress
import json
import hashlib
import hmac
import os
import re
import secrets
import ctypes
import shutil
import socket
import subprocess
import threading
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import devagent
import imagegen
import websearch

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
MAX_BODY = 2 * 1024 * 1024
MAX_HISTORY_BODY = 12 * 1024 * 1024
PROVIDERS = {
    "openrouter": {
        "models": "https://openrouter.ai/api/v1/models",
        "chat": "https://openrouter.ai/api/v1/chat/completions",
    },
    "openai": {
        "models": "https://api.openai.com/v1/models",
        "chat": "https://api.openai.com/v1/chat/completions",
    },
    "anthropic": {
        "models": "https://api.anthropic.com/v1/models",
        "chat": "https://api.anthropic.com/v1/messages",
    },
    "google": {
        "models": "https://generativelanguage.googleapis.com/v1beta/models",
        "chat": "https://generativelanguage.googleapis.com/v1beta/models/",
    },
    "meta": {
        "models": "https://api.meta.ai/v1/models",
        "chat": "https://api.meta.ai/v1/chat/completions",
    },
    "antigravity": {
        "local_cli": True,
    },
}
CLOUD_PROVIDERS = ("openrouter", "openai", "anthropic", "google", "meta")
BILLING_PROVIDERS = ("openrouter", "openai", "anthropic")
SEARCH_PROVIDERS = ("tavily", "brave", "naver_id", "naver_secret")


def _search_web_with_naver_keys(*args, **kwargs):
    with KEYS_LOCK:
        naver_id = SEARCH_KEYS.get("naver_id", "")
        naver_secret = SEARCH_KEYS.get("naver_secret", "")
    kwargs.pop("naver_client_id", None)
    kwargs.pop("naver_client_secret", None)
    return websearch.search_web(*args, naver_client_id=naver_id, naver_client_secret=naver_secret, **kwargs)

APP_DATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "Orbit AI Studio"
CONVERSATIONS_FILE = APP_DATA / "conversations.json"
SETTINGS_FILE = APP_DATA / "settings.json"
KEYS_FILE = APP_DATA / "api-keys.bin"
USAGE_FILE = APP_DATA / "usage.json"
SEARCH_USAGE_FILE = APP_DATA / "search-usage.json"
MYBOX_TOKEN_FILE = APP_DATA / "mybox-token.bin"
MYBOX_SYNC_FILE = APP_DATA / "mybox-sync.json"
AWS_TOKEN_FILE = APP_DATA / "aws-sync-token.bin"
AWS_SYNC_FILE = APP_DATA / "aws-sync.json"
AWS_SYNC_LOCK = threading.RLock()
AWS_SYNC_TOKEN = ""
AWS_SYNC_STATE = {"endpoint": "", "last_sync_at": "", "last_error": "", "settings_updated_at": "", "remote_revision": 0, "known_ids": []}
MYBOX_API = "https://open-api.mybox.naver.com/v1"
MYBOX_FOLDER_NAME = "ORBIT AI Studio"
MYBOX_SYNC_NAME = "orbit-ai-studio-sync.json"
DEFAULT_SETTINGS = {
    "provider": "openrouter",
    "model": "",
    "reasoning_effort": "auto",
    "compare_provider": "meta",
    "compare_model": "muse-ember-1.1",
    "compare_reasoning_effort": "auto",
    "theme": "dark",
    "background": "space",
    "sound_preset": "off",
    "language": "ko",
    "enter_to_send": True,
    "remember_api_keys": False,
}
SETTINGS_LOCK = threading.RLock()
CONVERSATIONS_LOCK = threading.RLock()
APP_SETTINGS = DEFAULT_SETTINGS.copy()
CONVERSATIONS: list[dict] = []

DEV_MODE_ENABLED = False
DEV_PASS_FILE = APP_DATA / "dev-pass.json"
DEV_PASSWORD_ITERATIONS = 310000
_EPHEMERAL_DEV_PASSWORD = ""
DEV_AUTH_LOCK = threading.RLock()
DEV_SESSIONS: dict[str, dict[str, float]] = {}
DEV_SESSION_IDLE_SECONDS = 2 * 60 * 60
DEV_SESSION_ABS_SECONDS = 8 * 60 * 60
DEV_LOGIN_FAILURES: list[float] = []


def _load_dev_password_verifier():
    plain = os.environ.get("ORBIT_DEV_PASSWORD", "").strip()
    if plain:
        return ("plain", plain, None, 0)
    env_hash = os.environ.get("ORBIT_DEV_PASSWORD_HASH", "").strip()
    env_salt = os.environ.get("ORBIT_DEV_PASSWORD_SALT", "").strip()
    if env_hash and env_salt:
        try:
            return ("pbkdf2", bytes.fromhex(env_hash), bytes.fromhex(env_salt), DEV_PASSWORD_ITERATIONS)
        except ValueError:
            pass
    try:
        if DEV_PASS_FILE.is_file():
            raw = json.loads(DEV_PASS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and raw.get("salt") and raw.get("hash"):
                iters = max(100_000, int(raw.get("iterations") or DEV_PASSWORD_ITERATIONS))
                return ("pbkdf2", bytes.fromhex(str(raw["hash"])), bytes.fromhex(str(raw["salt"])), iters)
    except (OSError, ValueError, TypeError):
        pass
    if _EPHEMERAL_DEV_PASSWORD:
        return ("plain", _EPHEMERAL_DEV_PASSWORD, None, 0)
    return None


def _issue_dev_session(password: str) -> tuple[str | None, str | None]:
    if not DEV_MODE_ENABLED:
        return None, "개발 모드가 비활성화되어 있습니다. `python server.py --dev-mode`로 실행해 주세요."
    now = time.monotonic()
    with DEV_AUTH_LOCK:
        DEV_LOGIN_FAILURES[:] = [stamp for stamp in DEV_LOGIN_FAILURES if now - stamp < 600]
        if len(DEV_LOGIN_FAILURES) >= 5:
            return None, "암호 입력 횟수가 많습니다. 10분 뒤 다시 시도해 주세요."
        verifier = _load_dev_password_verifier()
        if verifier is None:
            return None, "개발 모드 암호가 설정되지 않았습니다. ORBIT_DEV_PASSWORD 환경 변수를 설정해 주세요."
        kind, expected, salt, iters = verifier
        if kind == "plain":
            matched = hmac.compare_digest(
                hashlib.sha256(password.encode("utf-8")).digest(),
                hashlib.sha256(expected.encode("utf-8")).digest(),
            )
        else:
            candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
            matched = hmac.compare_digest(candidate, expected)
        if not matched:
            DEV_LOGIN_FAILURES.append(now)
            return None, "암호가 올바르지 않습니다."
        DEV_LOGIN_FAILURES.clear()
        for token, meta in list(DEV_SESSIONS.items()):
            if meta["abs"] <= now or meta["idle"] <= now:
                DEV_SESSIONS.pop(token, None)
        while len(DEV_SESSIONS) >= 4:
            oldest = min(DEV_SESSIONS, key=lambda k: DEV_SESSIONS[k]["abs"])
            DEV_SESSIONS.pop(oldest, None)
        token = secrets.token_urlsafe(32)
        DEV_SESSIONS[token] = {"abs": now + DEV_SESSION_ABS_SECONDS, "idle": now + DEV_SESSION_IDLE_SECONDS}
        return token, None


def _valid_dev_session(token: str) -> bool:
    if not token or len(token) > 256:
        return False
    now = time.monotonic()
    with DEV_AUTH_LOCK:
        meta = DEV_SESSIONS.get(token)
        if not meta or meta["abs"] <= now or meta["idle"] <= now:
            DEV_SESSIONS.pop(token, None)
            return False
        meta["idle"] = min(meta["abs"], now + DEV_SESSION_IDLE_SECONDS)
        return True

# API keys are kept in memory and, when enabled, in a Windows DPAPI-encrypted file.
API_KEYS: dict[str, str] = {}
BILLING_KEYS: dict[str, str] = {}
SEARCH_KEYS: dict[str, str] = {}
LOCAL_USAGE: dict[str, dict[str, int | float]] = {}
SEARCH_USAGE: dict[str, object] = {"month": "", "tavily": 0, "brave": 0, "free": 0, "total": 0}
KEYS_LOCK = threading.Lock()
USAGE_LOCK = threading.RLock()
MYBOX_LOCK = threading.RLock()
MYBOX_TOKEN = ""
MYBOX_SYNC_META = {
    "folder_id": "",
    "file_id": "",
    "last_sync_at": "",
    "settings_updated_at": "",
    "tombstones": {},
}


def _load_json(path: Path, fallback):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError, TypeError):
        return fallback


def _save_json(path: Path, value) -> None:
    APP_DATA.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def _dpapi(data: bytes, protect: bool) -> bytes:
    if os.name != "nt":
        raise OSError("Windows 암호화 저장소를 사용할 수 없습니다.")
    from ctypes import wintypes

    source_buffer = ctypes.create_string_buffer(data, len(data))
    source = _DataBlob(len(data), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_ubyte)))
    result = _DataBlob()
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    function = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    function.restype = wintypes.BOOL
    if protect:
        function.argtypes = [ctypes.POINTER(_DataBlob), wintypes.LPCWSTR, ctypes.POINTER(_DataBlob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DataBlob)]
        ok = function(ctypes.byref(source), "ORBIT AI Studio API keys", None, None, None, 0x1, ctypes.byref(result))
    else:
        description = wintypes.LPWSTR()
        function.argtypes = [ctypes.POINTER(_DataBlob), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(_DataBlob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_DataBlob)]
        ok = function(ctypes.byref(source), ctypes.byref(description), None, None, None, 0x1, ctypes.byref(result))
    if not ok:
        raise OSError(ctypes.get_last_error(), "Windows 데이터 보호에 실패했습니다.")
    try:
        return ctypes.string_at(result.pbData, result.cbData)
    finally:
        local_free = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
        local_free.argtypes = [ctypes.c_void_p]
        local_free.restype = ctypes.c_void_p
        local_free(ctypes.cast(result.pbData, ctypes.c_void_p))


def _load_saved_keys() -> None:
    if not APP_SETTINGS.get("remember_api_keys") or not KEYS_FILE.exists():
        return
    try:
        value = json.loads(_dpapi(KEYS_FILE.read_bytes(), False).decode("utf-8"))
        if isinstance(value, dict):
            with KEYS_LOCK:
                # Older releases stored provider keys as a flat dictionary.
                api_value = value.get("api") if isinstance(value.get("api"), dict) else value
                billing_value = value.get("billing", {})
                search_value = value.get("search", {})
                API_KEYS.update({key: secret for key, secret in api_value.items() if key in PROVIDERS and isinstance(secret, str)})
                if isinstance(billing_value, dict):
                    BILLING_KEYS.update({key: secret for key, secret in billing_value.items() if key in ("openrouter", "openai", "anthropic") and isinstance(secret, str)})
                if isinstance(search_value, dict):
                    SEARCH_KEYS.update({key: secret for key, secret in search_value.items() if key in SEARCH_PROVIDERS and isinstance(secret, str)})
    except Exception:
        pass


def _save_keys() -> None:
    with KEYS_LOCK:
        value = {"api": API_KEYS.copy(), "billing": BILLING_KEYS.copy(), "search": SEARCH_KEYS.copy()}
    if not APP_SETTINGS.get("remember_api_keys") or not any(value.values()):
        try:
            KEYS_FILE.unlink(missing_ok=True)
        except OSError:
            pass
        return
    APP_DATA.mkdir(parents=True, exist_ok=True)
    try:
        encrypted = _dpapi(json.dumps(value, ensure_ascii=False).encode("utf-8"), True)
    except Exception as exc:
        raise OSError("Windows 데이터 보호에 실패했습니다.") from exc
    temporary = KEYS_FILE.with_name(f"{KEYS_FILE.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_bytes(encrypted)
        if os.name != "nt":
            os.chmod(temporary, 0o600)
        temporary.replace(KEYS_FILE)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def _load_app_data() -> None:
    global CONVERSATIONS
    settings = _load_json(SETTINGS_FILE, {})
    if isinstance(settings, dict):
        for key, default in DEFAULT_SETTINGS.items():
            value = settings.get(key, default)
            if key == "provider" or key == "compare_provider":
                if value in PROVIDERS:
                    APP_SETTINGS[key] = value
            elif key in ("reasoning_effort", "compare_reasoning_effort"):
                if value in ("auto", "low", "medium", "high", "xhigh", "max"):
                    APP_SETTINGS[key] = value
            elif key == "theme":
                if value in ("dark", "light"):
                    APP_SETTINGS[key] = value
            elif key == "background":
                if value in ("space", "nebula", "snow", "aurora", "arctic", "rain", "minimal"):
                    APP_SETTINGS[key] = value
            elif key == "sound_preset":
                if value in ("off", "soft", "chime", "cockpit", "marimba", "pulse", "winter", "retro"):
                    APP_SETTINGS[key] = value
            elif key == "language":
                if value in ("ko", "en", "ja"):
                    APP_SETTINGS[key] = value
            elif key in ("model", "compare_model"):
                if isinstance(value, str) and len(value) <= 300:
                    APP_SETTINGS[key] = value
            elif isinstance(value, bool):
                APP_SETTINGS[key] = value
    saved = _load_json(CONVERSATIONS_FILE, [])
    if isinstance(saved, list):
        CONVERSATIONS = saved[:500]
    usage = _load_json(USAGE_FILE, {})
    if isinstance(usage, dict):
        for provider, stats in usage.items():
            if provider not in PROVIDERS or not isinstance(stats, dict):
                continue
            LOCAL_USAGE[provider] = {
                key: max(0, value) for key, value in stats.items()
                if key in ("requests", "input", "output", "total") and isinstance(value, int) and not isinstance(value, bool)
            }
            if isinstance(stats.get("cost_usd"), (int, float)) and not isinstance(stats.get("cost_usd"), bool):
                LOCAL_USAGE[provider]["cost_usd"] = max(0.0, float(stats["cost_usd"]))
    _load_saved_keys()


_load_app_data()


class ProviderError(Exception):
    pass


def _validate_conversations(value: object) -> list[dict]:
    if not isinstance(value, list) or len(value) > 500:
        raise ValueError("대화 기록 형식이 올바르지 않습니다.")
    result = []
    for conversation in value:
        if not isinstance(conversation, dict):
            raise ValueError("대화 기록 형식이 올바르지 않습니다.")
        identifier = conversation.get("id")
        title = conversation.get("title")
        if not isinstance(identifier, str) or not identifier or len(identifier) > 80:
            raise ValueError("대화 ID를 확인해 주세요.")
        if not isinstance(title, str) or len(title) > 160:
            raise ValueError("대화 제목을 확인해 주세요.")
        messages = conversation.get("messages", [])
        entries = conversation.get("entries", [])
        if not isinstance(messages, list) or len(messages) > 1000 or not isinstance(entries, list) or len(entries) > 1000:
            raise ValueError("대화 기록이 너무 깁니다.")
        safe_messages = []
        for item in messages:
            if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
                raise ValueError("대화 메시지 형식을 확인해 주세요.")
            content = item.get("content")
            if not isinstance(content, str) or len(content) > 200_000:
                raise ValueError("대화 메시지가 너무 깁니다.")
            safe_messages.append({"role": item["role"], "content": content})
        safe_entries = []
        for item in entries:
            if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
                raise ValueError("화면 표시 기록을 확인해 주세요.")
            text = item.get("text")
            if not isinstance(text, str) or len(text) > 200_000:
                raise ValueError("화면 표시 메시지가 너무 깁니다.")
            entry = {"role": item["role"], "text": text}
            for field in ("displayName", "avatarLabel"):
                field_value = item.get(field)
                if isinstance(field_value, str):
                    entry[field] = field_value[:300]
            usage = item.get("usage")
            if isinstance(usage, dict):
                entry["usage"] = {key: value for key, value in usage.items() if key in ("input", "output", "total", "cost") and isinstance(value, (int, float))}
            action = item.get("action")
            if isinstance(action, dict):
                config = action.get("primaryConfig")
                length = action.get("historyLength")
                if isinstance(config, dict) and config.get("provider") in PROVIDERS and isinstance(config.get("model"), str) and isinstance(length, int) and 0 <= length <= len(safe_messages):
                    safe_action = {"primaryConfig": {"provider": config["provider"], "model": config["model"][:300]}, "historyLength": length, "reviewed": bool(action.get("reviewed"))}
                    if config.get("reasoning_effort") in ("low", "medium", "high", "xhigh", "max"):
                        safe_action["primaryConfig"]["reasoning_effort"] = config["reasoning_effort"]
                    entry["action"] = safe_action
            sources = item.get("sources")
            if isinstance(sources, list):
                safe_sources = []
                for src in sources[:8]:
                    if not isinstance(src, dict):
                        continue
                    s_url = src.get("url")
                    s_title = src.get("title")
                    if isinstance(s_url, str) and (s_url.startswith("https://") or s_url.startswith("http://")) and isinstance(s_title, str):
                        safe_sources.append({
                            "title": s_title[:160],
                            "url": s_url[:500],
                            "kind": src.get("kind") if src.get("kind") in ("finance", "wiki", "news", "web") else "web",
                        })
                if safe_sources:
                    entry['sources'] = safe_sources
            images = item.get('images')
            if isinstance(images, list):
                safe_images = []
                for img in images[:6]:
                    if not isinstance(img, dict):
                        continue
                    i_url = img.get('url')
                    if not isinstance(i_url, str) or not i_url.startswith('https://') or len(i_url) > 2000 or any(ch.isspace() for ch in i_url):
                        continue
                    s_url = img.get('source_url')
                    safe_source = s_url if isinstance(s_url, str) and (s_url.startswith('https://') or s_url.startswith('http://')) and len(s_url) <= 2000 and not any(ch.isspace() for ch in s_url) else ''
                    img_title = img.get('title')
                    safe_images.append({'url': i_url, 'title': img_title[:160] if isinstance(img_title, str) else '', 'source_url': safe_source})
                if safe_images:
                    entry['images'] = safe_images
            gen_images = item.get("generatedImages")
            if isinstance(gen_images, list):
                safe_gen = []
                for gimg in gen_images[:2]:
                    if not isinstance(gimg, dict):
                        continue
                    d_url = gimg.get("data_url")
                    if (
                        not isinstance(d_url, str)
                        or len(d_url) > 110_000
                        or not re.match(r"^data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+$", d_url)
                    ):
                        continue
                    safe_gen.append({
                        "data_url": d_url,
                        "prompt": str(gimg.get("prompt") or "")[:500],
                        "engine": str(gimg.get("engine") or "")[:60],
                        "model": str(gimg.get("model") or "")[:100],
                        "aspect": str(gimg.get("aspect") or "1:1")[:10],
                    })
                if safe_gen:
                    entry["generatedImages"] = safe_gen
            safe_entries.append(entry)
        config = conversation.get("config")
        safe_config = {}
        if isinstance(config, dict):
            for key in ("provider", "compare_provider"):
                if config.get(key) in PROVIDERS:
                    safe_config[key] = config[key]
            for key in ("model", "compare_model"):
                if isinstance(config.get(key), str):
                    safe_config[key] = config[key][:300]
            for key in ("reasoning_effort", "compare_reasoning_effort"):
                if config.get(key) in ("auto", "low", "medium", "high", "xhigh", "max"):
                    safe_config[key] = config[key]
        result.append({
            "id": identifier,
            "title": title,
            "createdAt": str(conversation.get("createdAt", ""))[:40],
            "updatedAt": str(conversation.get("updatedAt", ""))[:40],
            "messages": safe_messages,
            "entries": safe_entries,
            "config": safe_config,
        })
    encoded = json.dumps(result, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_HISTORY_BODY - 65536:
        raise ValueError("대화 기록이 저장 한도(약 12MB)를 넘었습니다. 오래된 대화를 내보내고 정리해 주세요.")
    return result


class MyBoxError(Exception):
    pass


def _load_mybox_state() -> None:
    global MYBOX_TOKEN, MYBOX_SYNC_META
    try:
        if MYBOX_TOKEN_FILE.exists():
            MYBOX_TOKEN = _dpapi(MYBOX_TOKEN_FILE.read_bytes(), False).decode("utf-8").strip()
    except Exception:
        MYBOX_TOKEN = ""
    saved = _load_json(MYBOX_SYNC_FILE, {})
    if isinstance(saved, dict):
        MYBOX_SYNC_META.update({
            key: saved[key] for key in ("folder_id", "file_id", "last_sync_at", "settings_updated_at")
            if isinstance(saved.get(key), str)
        })
        tombstones = saved.get("tombstones")
        if isinstance(tombstones, dict):
            MYBOX_SYNC_META["tombstones"] = {
                key[:80]: value[:40] for key, value in tombstones.items()
                if isinstance(key, str) and isinstance(value, str)
            }


def _save_mybox_meta() -> None:
    _save_json(MYBOX_SYNC_FILE, MYBOX_SYNC_META)


def _save_mybox_token(token: str) -> None:
    global MYBOX_TOKEN
    with MYBOX_LOCK:
        if not token:
            MYBOX_TOKEN_FILE.unlink(missing_ok=True)
            MYBOX_TOKEN = ""
            return
        APP_DATA.mkdir(parents=True, exist_ok=True)
        encrypted = _dpapi(token.encode("utf-8"), True)
        temporary = MYBOX_TOKEN_FILE.with_name(f"{MYBOX_TOKEN_FILE.name}.{uuid.uuid4().hex}.tmp")
        try:
            temporary.write_bytes(encrypted)
            temporary.replace(MYBOX_TOKEN_FILE)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        MYBOX_TOKEN = token


def _load_aws_sync_state() -> None:
    global AWS_SYNC_TOKEN
    try:
        if AWS_TOKEN_FILE.exists():
            AWS_SYNC_TOKEN = _dpapi(AWS_TOKEN_FILE.read_bytes(), False).decode("utf-8").strip()
    except Exception:
        AWS_SYNC_TOKEN = ""
    saved = _load_json(AWS_SYNC_FILE, {})
    if isinstance(saved, dict):
        endpoint = saved.get("endpoint", "")
        synced = saved.get("last_sync_at", "")
        last_error = saved.get("last_error", "")
        settings_updated = saved.get("settings_updated_at", "")
        remote_revision = saved.get("remote_revision", 0)
        known = saved.get("known_ids", [])
        if isinstance(endpoint, str) and len(endpoint) <= 500:
            AWS_SYNC_STATE["endpoint"] = endpoint
        if isinstance(synced, str):
            AWS_SYNC_STATE["last_sync_at"] = synced
        if isinstance(last_error, str):
            AWS_SYNC_STATE["last_error"] = last_error[:500]
        if isinstance(settings_updated, str):
            AWS_SYNC_STATE["settings_updated_at"] = settings_updated
        if isinstance(remote_revision, int) and not isinstance(remote_revision, bool) and remote_revision >= 0:
            AWS_SYNC_STATE["remote_revision"] = remote_revision
        if isinstance(known, list):
            AWS_SYNC_STATE["known_ids"] = [item for item in known if isinstance(item, str) and len(item) <= 80][:500]


def _save_aws_sync_state() -> None:
    _save_json(AWS_SYNC_FILE, AWS_SYNC_STATE)


def _save_aws_sync_token(token: str) -> None:
    global AWS_SYNC_TOKEN
    with AWS_SYNC_LOCK:
        if not token:
            AWS_TOKEN_FILE.unlink(missing_ok=True)
            AWS_SYNC_TOKEN = ""
            return
        APP_DATA.mkdir(parents=True, exist_ok=True)
        encrypted = _dpapi(token.encode("utf-8"), True)
        temporary = AWS_TOKEN_FILE.with_name(f"{AWS_TOKEN_FILE.name}.{uuid.uuid4().hex}.tmp")
        try:
            temporary.write_bytes(encrypted)
            temporary.replace(AWS_TOKEN_FILE)
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        AWS_SYNC_TOKEN = token


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _is_public_ip(raw_ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(raw_ip)
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return bool(
        addr.is_global
        and not addr.is_private
        and not addr.is_loopback
        and not addr.is_link_local
        and not addr.is_multicast
        and not addr.is_reserved
        and not addr.is_unspecified
    )


def _assert_safe_public_https_url(
    raw_url: str,
    *,
    allow_hosts: tuple[str, ...] | None = None,
    require_root_path: bool = False,
) -> urllib.parse.SplitResult:
    if not isinstance(raw_url, str) or not raw_url or len(raw_url) > 2000:
        raise ValueError("허용되지 않는 URL 형식입니다.")
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw_url):
        raise ValueError("URL에 허용되지 않는 문자가 포함되어 있습니다.")
    parsed = urllib.parse.urlsplit(raw_url)
    try:
        port = parsed.port
    except ValueError:
        raise ValueError("URL 포트가 올바르지 않습니다.") from None
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if (
        parsed.scheme != "https"
        or not host
        or parsed.username
        or parsed.password
        or port not in (None, 443)
    ):
        raise ValueError("HTTPS 공용 주소만 허용됩니다.")
    if require_root_path and (parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise ValueError("루트 HTTPS 주소만 허용됩니다.")
    if host in ("localhost",) or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("내부 네트워크 주소는 허용되지 않습니다.")
    if allow_hosts is not None and host not in allow_hosts:
        raise ValueError("허용되지 않은 호스트입니다.")
    try:
        ipaddress.ip_address(host)
        if not _is_public_ip(host):
            raise ValueError("사설·루프백 IP 주소는 허용되지 않습니다.")
        return parsed
    except ValueError as exc:
        if "사설" in str(exc):
            raise
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        raise ValueError("호스트 주소를 확인할 수 없습니다.") from None
    ips = {info[4][0] for info in infos if info and info[4]}
    if not ips or not all(_is_public_ip(ip_str) for ip_str in ips):
        raise ValueError("사설·내부망으로 해석되는 주소는 차단되었습니다.")
    return parsed


def _aws_sync_call(endpoint: str, token: str, path: str, method: str = "GET", payload: dict | None = None) -> dict:
    try:
        _assert_safe_public_https_url(endpoint.strip().rstrip("/"), require_root_path=True)
    except ValueError as exc:
        raise OSError("AWS 앱 주소 보안 검증 실패: " + str(exc)) from None
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json", "Authorization": "Bearer " + token, "User-Agent": "OrbitAIStudio/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(endpoint.rstrip("/") + path, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(request, timeout=60) as response:
            raw = response.read(MAX_HISTORY_BODY + 65536)
    except urllib.error.HTTPError as exc:
        try:
            value = json.loads(exc.read(65536).decode("utf-8", errors="replace"))
            message = str(value.get("error", "")) if isinstance(value, dict) else ""
        except Exception:
            message = ""
        if exc.code == 401:
            raise OSError("AWS 연결 암호가 유효하지 않습니다. 설정에서 다시 연결해 주세요.") from None
        if exc.code == 413:
            raise OSError(message or "AWS 동기화 데이터가 너무 큽니다. 오래된 대화를 내보낸 뒤 정리해 주세요.") from None
        raise OSError(message[:500] or "AWS 동기화 요청에 실패했습니다.") from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        if isinstance(exc, OSError) and str(exc).startswith("AWS "):
            raise
        raise OSError("AWS 클라우드에 연결할 수 없습니다. 인터넷과 주소를 확인해 주세요.") from None
    try:
        value = json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise OSError("AWS 응답 형식이 올바르지 않습니다.") from None
    if not isinstance(value, dict):
        raise OSError("AWS 응답 형식이 올바르지 않습니다.")
    return value


def _aws_record_push_revision(result: dict) -> None:
    rev = result.get("sync_revision")
    if isinstance(rev, int) and not isinstance(rev, bool) and rev >= 0:
        seen = int(AWS_SYNC_STATE.get("remote_revision", 0) or 0)
        if rev <= seen + 1 and rev > seen:
            AWS_SYNC_STATE["remote_revision"] = rev


def _aws_cloud_push_conversations(conversations: list[dict], known_ids: list[str] | None = None) -> None:
    if not AWS_SYNC_TOKEN or not AWS_SYNC_STATE.get("endpoint"):
        return
    with AWS_SYNC_LOCK:
        ids = list(AWS_SYNC_STATE.get("known_ids", []))
        if not ids and isinstance(known_ids, list):
            ids = [item for item in known_ids if isinstance(item, str) and len(item) <= 80][:500]
        result = _aws_sync_call(AWS_SYNC_STATE["endpoint"], AWS_SYNC_TOKEN, "/api/conversations", "POST", {"conversations": conversations, "known_ids": ids})
        AWS_SYNC_STATE["known_ids"] = [item.get("id", "") for item in conversations if isinstance(item, dict) and isinstance(item.get("id"), str)][:500]
        _aws_record_push_revision(result)
        AWS_SYNC_STATE["last_sync_at"] = datetime.now(timezone.utc).isoformat()
        AWS_SYNC_STATE["last_error"] = ""
        _save_aws_sync_state()


def _aws_cloud_push_settings(settings: dict) -> None:
    if not AWS_SYNC_TOKEN or not AWS_SYNC_STATE.get("endpoint"):
        return
    with AWS_SYNC_LOCK:
        result = _aws_sync_call(AWS_SYNC_STATE["endpoint"], AWS_SYNC_TOKEN, "/api/settings", "POST", {"settings": settings})
        AWS_SYNC_STATE["settings_updated_at"] = result.get("updated_at", AWS_SYNC_STATE.get("settings_updated_at", ""))
        _aws_record_push_revision(result)
        AWS_SYNC_STATE["last_sync_at"] = datetime.now(timezone.utc).isoformat()
        AWS_SYNC_STATE["last_error"] = ""
        _save_aws_sync_state()


def _merge_conversation_lists(primary: list[dict], secondary: list[dict], tombstones: dict[str, str]) -> list[dict]:
    records: dict[str, dict] = {}
    for item in primary + secondary:
        cid = item.get("id")
        if not isinstance(cid, str) or not cid:
            continue
        current = records.get(cid)
        if current is None or _time_value(item.get("updatedAt") or item.get("createdAt")) >= _time_value(current.get("updatedAt") or current.get("createdAt")):
            records[cid] = item
    merged = [
        item for item in records.values()
        if _time_value(item.get("updatedAt") or item.get("createdAt")) > _time_value(tombstones.get(item["id"]))
    ]
    merged.sort(key=lambda item: _time_value(item.get("updatedAt") or item.get("createdAt")), reverse=True)
    return merged[:500]


def _aws_cloud_sync() -> dict:
    global CONVERSATIONS
    endpoint, token = AWS_SYNC_STATE.get("endpoint", ""), AWS_SYNC_TOKEN
    if not endpoint or not token:
        return {"connected": False, "endpoint": endpoint, "last_sync_at": AWS_SYNC_STATE.get("last_sync_at", ""), "last_error": AWS_SYNC_STATE.get("last_error", "")}
    with AWS_SYNC_LOCK:
        remote_settings = _aws_sync_call(endpoint, token, "/api/settings")
        remote_conversations = _aws_sync_call(endpoint, token, "/api/conversations")
        if not isinstance(remote_conversations.get("conversations"), list):
            raise OSError("AWS 대화 기록 형식이 올바르지 않습니다.")
        with CONVERSATIONS_LOCK:
            local_conversations = json.loads(json.dumps(CONVERSATIONS, ensure_ascii=False))
        with SETTINGS_LOCK:
            local_settings = APP_SETTINGS.copy()
        remote = {
            "settings": remote_settings.get("settings", {}),
            "settings_updated_at": remote_settings.get("updated_at", ""),
            "conversations": remote_conversations["conversations"],
            "tombstones": remote_conversations.get("deleted", {}),
        }
        with MYBOX_LOCK:
            local_tombstones = dict(MYBOX_SYNC_META.get("tombstones", {}))
        tombstones: dict[str, str] = dict(local_tombstones)
        remote_tombstones = remote.get("tombstones", {}) if isinstance(remote.get("tombstones"), dict) else {}
        for cid, stamp in remote_tombstones.items():
            if isinstance(cid, str) and isinstance(stamp, str):
                tombstones[cid] = _latest_timestamp(tombstones.get(cid), stamp)
        records: dict[str, dict] = {}
        for item in remote["conversations"] + local_conversations:
            cid = item.get("id")
            if not isinstance(cid, str) or not cid:
                continue
            current = records.get(cid)
            if current is None or _time_value(item.get("updatedAt") or item.get("createdAt")) >= _time_value(current.get("updatedAt") or current.get("createdAt")):
                records[cid] = item
        merged_conversations = [
            item for item in records.values()
            if _time_value(item.get("updatedAt") or item.get("createdAt")) > _time_value(tombstones.get(item["id"]))
        ]
        merged_conversations = sorted(
            merged_conversations,
            key=lambda item: _time_value(item.get("updatedAt") or item.get("createdAt")),
            reverse=True,
        )[:500]
        local_settings_stamp = AWS_SYNC_STATE.get("settings_updated_at", "")
        remote_settings_stamp = remote.get("settings_updated_at", "")
        use_remote_settings = bool(remote_settings_stamp) and (not local_settings_stamp or _time_value(remote_settings_stamp) > _time_value(local_settings_stamp))
        merged_settings = _cloud_settings(remote["settings"] if use_remote_settings else local_settings)
        recent_tombstones = sorted(local_tombstones.keys(), key=lambda cid: _time_value(local_tombstones.get(cid)), reverse=True)
        previous_ids = list(dict.fromkeys(recent_tombstones + list(AWS_SYNC_STATE.get("known_ids", []))))[:500]
        settings_result = _aws_sync_call(endpoint, token, "/api/settings", "POST", {"settings": merged_settings})
        settings_stamp = settings_result.get("updated_at", remote_settings_stamp)
        _aws_sync_call(endpoint, token, "/api/conversations", "POST", {"conversations": merged_conversations, "known_ids": previous_ids})
        canonical = _aws_sync_call(endpoint, token, "/api/conversations")
        if not isinstance(canonical.get("conversations"), list):
            raise OSError("AWS 대화 기록 형식이 올바르지 않습니다.")
        canonical_conversations = _validate_conversations(canonical["conversations"])
        canonical_deleted = canonical.get("deleted", {}) if isinstance(canonical.get("deleted"), dict) else {}
        remote_sync_state = _aws_sync_call(endpoint, token, "/api/sync-state")
        with MYBOX_LOCK:
            latest_tombstones = dict(MYBOX_SYNC_META.get("tombstones", {}))
            for cid, stamp in canonical_deleted.items():
                if isinstance(cid, str) and isinstance(stamp, str):
                    latest_tombstones[cid] = _latest_timestamp(latest_tombstones.get(cid), stamp)
            with CONVERSATIONS_LOCK:
                merged_conversations = _validate_conversations(_merge_conversation_lists(canonical_conversations, CONVERSATIONS, latest_tombstones))
                CONVERSATIONS = merged_conversations
                _save_json(CONVERSATIONS_FILE, CONVERSATIONS)
        with SETTINGS_LOCK:
            APP_SETTINGS.update(merged_settings)
            _save_json(SETTINGS_FILE, APP_SETTINGS)
        now = datetime.now(timezone.utc).isoformat()
        AWS_SYNC_STATE.update({"last_sync_at": now, "last_error": "", "settings_updated_at": settings_stamp, "remote_revision": int(remote_sync_state.get("revision", 0) or 0), "known_ids": [item["id"] for item in merged_conversations]})
        _save_aws_sync_state()
        return {"connected": True, "endpoint": endpoint, "last_sync_at": now, "conversations": len(merged_conversations), "deleted": canonical.get("deleted", {}), "settings": APP_SETTINGS.copy(), "settings_updated_at": settings_stamp, "remote_revision": AWS_SYNC_STATE["remote_revision"]}


def _aws_cloud_pull_changes() -> dict:
    global CONVERSATIONS
    endpoint, token = AWS_SYNC_STATE.get("endpoint", ""), AWS_SYNC_TOKEN
    if not endpoint or not token:
        return {"connected": False, "changed": False, "last_error": AWS_SYNC_STATE.get("last_error", "")}
    with AWS_SYNC_LOCK:
        state = _aws_sync_call(endpoint, token, "/api/sync-state")
        revision = state.get("revision", 0)
        if not isinstance(revision, int) or isinstance(revision, bool):
            revision = 0
        seen_revision = AWS_SYNC_STATE.get("remote_revision", 0)
        if revision <= seen_revision:
            return {"connected": True, "changed": False, "revision": seen_revision}

        remote_settings = _aws_sync_call(endpoint, token, "/api/settings")
        remote_data = _aws_sync_call(endpoint, token, "/api/conversations")
        if not isinstance(remote_data.get("conversations"), list):
            raise OSError("AWS 대화 기록 형식이 올바르지 않습니다.")
        remote_conversations = _validate_conversations(remote_data["conversations"])
        deleted = remote_data.get("deleted", {})
        if not isinstance(deleted, dict):
            deleted = {}
        with MYBOX_LOCK:
            local_tombstones = dict(MYBOX_SYNC_META.get("tombstones", {}))
        combined_deleted: dict[str, str] = dict(local_tombstones)
        for cid, stamp in deleted.items():
            if isinstance(cid, str) and isinstance(stamp, str):
                combined_deleted[cid] = _latest_timestamp(combined_deleted.get(cid), stamp)
        with CONVERSATIONS_LOCK:
            local_conversations = json.loads(json.dumps(CONVERSATIONS, ensure_ascii=False))
        records: dict[str, dict] = {}
        for item in local_conversations + remote_conversations:
            current = records.get(item["id"])
            if current is None or _time_value(item.get("updatedAt") or item.get("createdAt")) >= _time_value(current.get("updatedAt") or current.get("createdAt")):
                records[item["id"]] = item
        merged_conversations = [
            item for item in records.values()
            if _time_value(item.get("updatedAt") or item.get("createdAt")) > _time_value(combined_deleted.get(item["id"]))
        ]
        merged_conversations.sort(key=lambda item: _time_value(item.get("updatedAt") or item.get("createdAt")), reverse=True)
        merged_conversations = _validate_conversations(merged_conversations[:500])

        remote_settings_stamp = remote_settings.get("updated_at", "")
        settings_changed = isinstance(remote_settings_stamp, str) and _time_value(remote_settings_stamp) > _time_value(AWS_SYNC_STATE.get("settings_updated_at", ""))
        if settings_changed:
            merged_settings = _cloud_settings(remote_settings.get("settings", {}))
            with SETTINGS_LOCK:
                APP_SETTINGS.update(merged_settings)
                _save_json(SETTINGS_FILE, APP_SETTINGS)
            AWS_SYNC_STATE["settings_updated_at"] = remote_settings_stamp
        with MYBOX_LOCK:
            latest_tombstones = dict(MYBOX_SYNC_META.get("tombstones", {}))
            for cid, stamp in combined_deleted.items():
                latest_tombstones[cid] = _latest_timestamp(latest_tombstones.get(cid), stamp)
            with CONVERSATIONS_LOCK:
                merged_conversations = _validate_conversations(_merge_conversation_lists(remote_conversations, CONVERSATIONS, latest_tombstones))
                CONVERSATIONS = merged_conversations
                _save_json(CONVERSATIONS_FILE, CONVERSATIONS)
        now = datetime.now(timezone.utc).isoformat()
        AWS_SYNC_STATE.update({"remote_revision": revision, "last_sync_at": now, "last_error": "", "known_ids": [item["id"] for item in merged_conversations]})
        _save_aws_sync_state()
        return {"connected": True, "changed": True, "revision": revision, "conversations": merged_conversations, "deleted": combined_deleted, "settings": APP_SETTINGS.copy(), "settings_updated_at": AWS_SYNC_STATE.get("settings_updated_at", ""), "settings_changed": settings_changed}


def _mybox_request(token: str, method: str, path: str, payload: dict | None = None, timeout: int = 45) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json", "Authorization": "Bearer " + token, "User-Agent": "OrbitAIStudio/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(MYBOX_API + path, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_HISTORY_BODY + 65536)
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(64 * 1024)
            details = json.loads(raw.decode("utf-8", errors="replace"))
            message = str(details.get("message", "")) if isinstance(details, dict) else ""
        except Exception:
            message = ""
        if exc.code == 401:
            raise MyBoxError("MYBOX 토큰이 만료되었거나 유효하지 않습니다. MYBOX 설정에서 새 토큰을 발급해 연결해 주세요.") from None
        if exc.code == 507:
            raise MyBoxError("MYBOX 저장 공간이 부족합니다.") from None
        raise MyBoxError(message[:300] or "MYBOX 요청에 실패했습니다. 잠시 후 다시 시도해 주세요.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise MyBoxError("MYBOX에 연결할 수 없습니다. 네트워크 연결을 확인해 주세요.") from None
    if not raw:
        return {}
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise MyBoxError("MYBOX 응답을 읽을 수 없습니다.") from None
    if not isinstance(value, dict):
        raise MyBoxError("MYBOX 응답 형식이 올바르지 않습니다.")
    return value


def _mybox_list_resources(token: str, folder_id: str = "") -> list[dict]:
    resources: list[dict] = []
    cursor = ""
    base = "/drive/folders/" + urllib.parse.quote(folder_id, safe="") + "/resources" if folder_id else "/drive/resources"
    for _ in range(20):
        query = {"count": "1000"}
        if cursor:
            query["cursor"] = cursor
        result = _mybox_request(token, "GET", base + "?" + urllib.parse.urlencode(query))
        page = result.get("resources", [])
        if isinstance(page, list):
            resources.extend(item for item in page if isinstance(item, dict))
        metadata = result.get("responseMetaData", {})
        cursor = metadata.get("nextCursor", "") if isinstance(metadata, dict) else ""
        if not cursor:
            break
    return resources


def _mybox_folder(token: str) -> str:
    cached = MYBOX_SYNC_META.get("folder_id", "")
    if cached:
        try:
            item = _mybox_request(token, "GET", "/drive/resources/" + urllib.parse.quote(cached, safe=""))
            if item.get("type") == "folder":
                return cached
        except MyBoxError:
            MYBOX_SYNC_META["folder_id"] = ""
    for item in _mybox_list_resources(token):
        if item.get("name") == MYBOX_FOLDER_NAME and item.get("type") == "folder" and isinstance(item.get("resourceId"), str):
            MYBOX_SYNC_META["folder_id"] = item["resourceId"]
            return item["resourceId"]
    created = _mybox_request(token, "POST", "/drive/folders", {"folderName": MYBOX_FOLDER_NAME})
    folder_id = created.get("resourceId")
    if not isinstance(folder_id, str) or not folder_id:
        raise MyBoxError("MYBOX 동기화 폴더를 만들지 못했습니다.")
    MYBOX_SYNC_META["folder_id"] = folder_id
    return folder_id


def _mybox_read_sync_file(token: str, file_id: str) -> dict | None:
    result = _mybox_request(token, "GET", "/drive/files/" + urllib.parse.quote(file_id, safe="") + "/download")
    download_url = result.get("downloadUrl")
    if not isinstance(download_url, str):
        raise MyBoxError("MYBOX 다운로드 주소가 올바르지 않습니다.")
    try:
        _assert_safe_public_https_url(download_url)
    except ValueError:
        raise MyBoxError("MYBOX 다운로드 주소 보안 검증에 실패했습니다.") from None
    request = urllib.request.Request(download_url, headers={"User-Agent": "OrbitAIStudio/1.0"})
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(request, timeout=60) as response:
            raw = response.read(MAX_HISTORY_BODY + 65536)
    except (urllib.error.URLError, TimeoutError, OSError):
        raise MyBoxError("MYBOX 동기화 파일을 내려받지 못했습니다.") from None
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise MyBoxError("MYBOX 동기화 파일 형식이 올바르지 않습니다.") from None
    if not isinstance(value, dict) or value.get("format") != "orbit-ai-studio-sync":
        raise MyBoxError("이 MYBOX 파일은 ORBIT 동기화 파일이 아닙니다.")
    return value


def _mybox_upload_sync_file(token: str, folder_id: str, file_id: str, raw: bytes) -> str:
    request_info = {"fileName": MYBOX_SYNC_NAME, "fileSize": len(raw), "parentId": folder_id}
    if file_id:
        request_info["isOverwrite"] = True
    result = _mybox_request(token, "POST", "/drive/files", request_info)
    upload_url = result.get("uploadUrl")
    if not isinstance(upload_url, str):
        raise MyBoxError("MYBOX 업로드 주소가 올바르지 않습니다.")
    try:
        _assert_safe_public_https_url(upload_url)
    except ValueError:
        raise MyBoxError("MYBOX 업로드 주소 보안 검증에 실패했습니다.") from None
    boundary = "----OrbitAIStudio" + uuid.uuid4().hex
    multipart = (
        ("--" + boundary + "\r\n").encode("ascii")
        + ("Content-Disposition: form-data; name=\"Filedata\"; filename=\"" + MYBOX_SYNC_NAME + "\"\r\n").encode("ascii")
        + b"Content-Type: application/json; charset=utf-8\r\n\r\n"
        + raw
        + ("\r\n--" + boundary + "--\r\n").encode("ascii")
    )
    upload_request = urllib.request.Request(upload_url, data=multipart, headers={
        "Content-Type": "multipart/form-data; boundary=" + boundary,
        "Content-Length": str(len(multipart)),
        "User-Agent": "OrbitAIStudio/1.0",
    }, method="POST")
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(upload_request, timeout=90) as response:
            response.read(64 * 1024)
    except urllib.error.HTTPError as exc:
        raise MyBoxError("MYBOX에 동기화 파일을 올리지 못했습니다. 저장 공간을 확인해 주세요.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise MyBoxError("MYBOX에 동기화 파일을 올리지 못했습니다. 네트워크를 확인해 주세요.") from None
    for item in _mybox_list_resources(token, folder_id):
        if item.get("name") == MYBOX_SYNC_NAME and item.get("type") == "file" and isinstance(item.get("resourceId"), str):
            return item["resourceId"]
    raise MyBoxError("MYBOX 업로드 완료 후 동기화 파일을 찾지 못했습니다.")


def _cloud_settings(value: object) -> dict:
    incoming = value if isinstance(value, dict) else {}
    safe = {}
    for key in ("provider", "compare_provider"):
        if incoming.get(key) in CLOUD_PROVIDERS:
            safe[key] = incoming[key]
    for key in ("model", "compare_model"):
        if isinstance(incoming.get(key), str):
            safe[key] = incoming[key][:300]
    for key in ("reasoning_effort", "compare_reasoning_effort"):
        if incoming.get(key) in ("auto", "low", "medium", "high", "xhigh", "max"):
            safe[key] = incoming[key]
    if incoming.get("theme") in ("dark", "light"):
        safe["theme"] = incoming["theme"]
    if incoming.get("background") in ("space", "nebula", "snow", "aurora", "arctic", "rain", "minimal"):
        safe["background"] = incoming["background"]
    if incoming.get("sound_preset") in ("off", "soft", "chime", "cockpit", "marimba", "pulse", "winter", "retro"):
        safe["sound_preset"] = incoming["sound_preset"]
    if incoming.get("language") in ("ko", "en", "ja"):
        safe["language"] = incoming["language"]
    if isinstance(incoming.get("enter_to_send"), bool):
        safe["enter_to_send"] = incoming["enter_to_send"]
    return safe


def _time_value(value: object) -> float:
    if not isinstance(value, str) or not value:
        return 0.0
    try:
        text = value[:-1] + "+00:00" if value.endswith("Z") else value
        return datetime.fromisoformat(text).timestamp()
    except (ValueError, OverflowError):
        return 0.0


def _latest_timestamp(*values: object) -> str:
    candidates = [value[:40] for value in values if isinstance(value, str) and value]
    return max(candidates, key=_time_value, default="")


def _merge_cloud_state(remote: dict | None, local_conversations: list[dict], local_settings: dict) -> tuple[list[dict], dict, dict]:
    remote = remote if isinstance(remote, dict) else {}
    remote_conversations = _validate_conversations(remote.get("conversations", []))
    remote_settings = _cloud_settings(remote.get("settings", {}))
    remote_tombstones = remote.get("tombstones", {})
    if not isinstance(remote_tombstones, dict):
        remote_tombstones = {}
    with MYBOX_LOCK:
        tombstones = dict(MYBOX_SYNC_META.get("tombstones", {}))
        local_settings_stamp = MYBOX_SYNC_META.get("settings_updated_at", "")
    merged_tombstones = dict(tombstones)
    for key, value in remote_tombstones.items():
        if isinstance(key, str) and isinstance(value, str):
            merged_tombstones[key[:80]] = _latest_timestamp(merged_tombstones.get(key), value)
    records: dict[str, dict] = {}
    for item in remote_conversations + local_conversations:
        current = records.get(item["id"])
        if current is None or _time_value(item.get("updatedAt") or item.get("createdAt")) >= _time_value(current.get("updatedAt") or current.get("createdAt")):
            records[item["id"]] = item
    merged = [item for identifier, item in records.items() if _time_value(item.get("updatedAt") or item.get("createdAt")) > _time_value(merged_tombstones.get(identifier))]
    merged.sort(key=lambda item: _time_value(item.get("updatedAt") or item.get("createdAt")), reverse=True)
    merged = merged[:500]
    remote_settings_stamp = remote.get("settings_updated_at", "")
    if not local_settings_stamp:
        try:
            settings_stamp = datetime.fromtimestamp(SETTINGS_FILE.stat().st_mtime, timezone.utc).isoformat()
        except OSError:
            settings_stamp = datetime.now(timezone.utc).isoformat()
    else:
        settings_stamp = local_settings_stamp
    settings = _cloud_settings(remote_settings if isinstance(remote_settings_stamp, str) and _time_value(remote_settings_stamp) > _time_value(settings_stamp) else local_settings)
    settings_stamp = _latest_timestamp(settings_stamp, remote_settings_stamp)
    return merged, settings, {"tombstones": merged_tombstones, "settings_updated_at": settings_stamp}


def _mybox_sync(token: str | None = None) -> dict:
    global CONVERSATIONS
    with MYBOX_LOCK:
        access_token = token or MYBOX_TOKEN
        if not access_token:
            raise MyBoxError("MYBOX 개인 액세스 토큰을 먼저 연결해 주세요.")
        folder_id = _mybox_folder(access_token)
        resources = _mybox_list_resources(access_token, folder_id)
        file_id = ""
        for item in resources:
            if item.get("name") == MYBOX_SYNC_NAME and item.get("type") == "file" and isinstance(item.get("resourceId"), str):
                file_id = item["resourceId"]
                break
        remote = _mybox_read_sync_file(access_token, file_id) if file_id else None
        with CONVERSATIONS_LOCK:
            local_conversations = json.loads(json.dumps(CONVERSATIONS, ensure_ascii=False))
        with SETTINGS_LOCK:
            local_settings = APP_SETTINGS.copy()
        merged_conversations, merged_settings, merge_meta = _merge_cloud_state(remote, local_conversations, local_settings)
        now = datetime.now(timezone.utc).isoformat()
        envelope = {
            "format": "orbit-ai-studio-sync",
            "version": 1,
            "updated_at": now,
            "settings_updated_at": merge_meta["settings_updated_at"],
            "settings": merged_settings,
            "conversations": merged_conversations,
            "tombstones": merge_meta["tombstones"],
        }
        raw = json.dumps(envelope, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(raw) > MAX_HISTORY_BODY - 65536:
            raise MyBoxError("MYBOX 동기화 데이터가 12MB를 넘었습니다. 오래된 대화를 내보낸 뒤 정리해 주세요.")
        new_file_id = _mybox_upload_sync_file(access_token, folder_id, file_id, raw)
        with CONVERSATIONS_LOCK:
            merged_conversations = _validate_conversations(_merge_conversation_lists(merged_conversations, CONVERSATIONS, merge_meta["tombstones"]))
            CONVERSATIONS = merged_conversations
            _save_json(CONVERSATIONS_FILE, CONVERSATIONS)
        with SETTINGS_LOCK:
            APP_SETTINGS.update(merged_settings)
            _save_json(SETTINGS_FILE, APP_SETTINGS)
        MYBOX_SYNC_META.update({
            "folder_id": folder_id,
            "file_id": new_file_id,
            "last_sync_at": now,
            "settings_updated_at": merge_meta["settings_updated_at"],
            "tombstones": merge_meta["tombstones"],
        })
        _save_mybox_meta()
        return {"ok": True, "settings": APP_SETTINGS.copy(), "conversations": merged_conversations, "last_sync_at": now}


_load_mybox_state()
_load_aws_sync_state()


def _headers(provider: str, key: str) -> dict[str, str]:
    headers = {"Accept": "application/json", "User-Agent": "OrbitAIStudio/1.0"}
    if provider in ("openrouter", "openai", "meta"):
        headers["Authorization"] = "Bearer " + key
    elif provider == "anthropic":
        headers["x-api-key"] = key
        headers["anthropic-version"] = "2023-06-01"
    return headers


_SECRET_LEAK_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,}|tvly-[A-Za-z0-9_-]{12,}|BSA[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{16,})"
)


def _redact_error_secrets(message: str, key: str = "") -> str:
    text = str(message or "")
    if key:
        text = text.replace(key, "[키 숨김]")
    return _SECRET_LEAK_RE.sub("[키 숨김]", text)[:1200]


def _error_message(body: bytes, provider: str, key: str) -> str:
    message = ""
    try:
        value = json.loads(body.decode("utf-8", errors="replace"))
        error = value.get("error", {})
        message = str(error.get("message", "")) if isinstance(error, dict) else str(error)
    except Exception:
        pass
    if not message:
        message = "제공사에서 요청을 거부했습니다. API 키, 모델 이름, 사용량 한도를 확인해 주세요."
    return _redact_error_secrets(message, key)


def _request_json(url: str, provider: str, key: str, payload: dict | None = None, timeout: int = 120, extra_headers: dict[str, str] | None = None) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = _headers(provider, key)
    if extra_headers:
        headers.update(extra_headers)
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(12 * 1024 * 1024)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(256 * 1024)
        except Exception:
            body = b""
        raise ProviderError(_error_message(body, provider, key)) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError("제공사에 연결하지 못했습니다. 네트워크 연결을 확인해 주세요.") from None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ProviderError("제공사 응답을 읽지 못했습니다.") from None


def _record_usage(provider: str, usage: dict) -> None:
    stats = {"requests": 1}
    for name in ("input", "output", "total"):
        value = usage.get(name)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            stats[name] = value
    cost = usage.get("cost")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool) and cost >= 0:
        stats["cost_usd"] = float(cost)
    with USAGE_LOCK:
        current = LOCAL_USAGE.setdefault(provider, {"requests": 0, "input": 0, "output": 0, "total": 0, "cost_usd": 0.0})
        for name, value in stats.items():
            current[name] = current.get(name, 0) + value
        try:
            _save_json(USAGE_FILE, LOCAL_USAGE)
        except OSError:
            pass


def _current_usage_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def _load_search_usage() -> dict:
    month = _current_usage_month()
    with USAGE_LOCK:
        if SEARCH_USAGE.get("month") != month:
            saved = _load_json(SEARCH_USAGE_FILE, {})
            if isinstance(saved, dict) and saved.get("month") == month:
                SEARCH_USAGE.update({
                    "month": month,
                    "tavily": max(0, int(saved.get("tavily", 0) or 0)),
                    "brave": max(0, int(saved.get("brave", 0) or 0)),
                    "free": max(0, int(saved.get("free", 0) or 0)),
                    "total": max(0, int(saved.get("total", 0) or 0)),
                })
            else:
                SEARCH_USAGE.update({"month": month, "tavily": 0, "brave": 0, "free": 0, "total": 0})
        return {
            "month": month,
            "tavily": int(SEARCH_USAGE.get("tavily", 0)),
            "tavily_limit": websearch.TAVILY_MONTHLY_LIMIT,
            "brave": int(SEARCH_USAGE.get("brave", 0)),
            "brave_limit": websearch.BRAVE_MONTHLY_LIMIT,
            "brave_safe_cap": websearch.BRAVE_DEFAULT_SAFE_CAP,
            "brave_max_cap": websearch.BRAVE_MAX_SAFE_CAP,
            "free": int(SEARCH_USAGE.get("free", 0)),
            "total": int(SEARCH_USAGE.get("total", 0)),
        }


def _record_search_usage(engine_id: str) -> dict:
    eng = engine_id if engine_id in ("tavily", "brave", "free") else "free"
    with USAGE_LOCK:
        _load_search_usage()
        SEARCH_USAGE[eng] = int(SEARCH_USAGE.get(eng, 0)) + 1
        SEARCH_USAGE["total"] = int(SEARCH_USAGE.get("total", 0)) + 1
        try:
            _save_json(SEARCH_USAGE_FILE, SEARCH_USAGE)
        except OSError:
            pass
        return _load_search_usage()


def _local_usage(provider: str) -> dict:
    with USAGE_LOCK:
        stats = LOCAL_USAGE.get(provider, {})
        return {
            "requests": int(stats.get("requests", 0)),
            "input_tokens": int(stats.get("input", 0)),
            "output_tokens": int(stats.get("output", 0)),
            "total_tokens": int(stats.get("total", 0)),
            "reported_cost_usd": round(float(stats.get("cost_usd", 0.0)), 6),
        }



_AGY_LOCK = threading.Lock()
_AGY_STATUS_CACHE: dict = {"checked_at": 0.0, "data": None}
_AGY_EFFORT_SUFFIX_RE = re.compile(r"-(?:none|low|medium|high|xhigh|max)$", re.IGNORECASE)
_AGY_SLUG_RE = re.compile(r"\b((?:gemini|claude|gpt-oss|orchestrator)[a-z0-9._-]*)\b", re.IGNORECASE)
_AGY_FALLBACK_MODELS = [
    {"id": "gemini-4-hydrogen-medium", "label": "Gemini 4 Hydrogen (Medium · 빠른 기본)"},
    {"id": "gemini-4-hydrogen-high", "label": "Gemini 4 Hydrogen (High)"},
    {"id": "gemini-4-neon-medium", "label": "Gemini 4 Neon (Medium · AI Pro)"},
    {"id": "gemini-4-neon-high", "label": "Gemini 4 Neon (High · AI Pro)"},
    {"id": "gemini-4-carbon-medium", "label": "Gemini 4 Carbon (Medium · AI Pro)"},
    {"id": "gemini-4-carbon-high", "label": "Gemini 4 Carbon (High · AI Pro)"},
    {"id": "gemini-pro-orchestrator", "label": "Gemini Pro Orchestrator (AI Pro)"},
    {"id": "claude-sonnet-5-5-medium", "label": "Claude Sonnet 5.5 (Medium · AI Pro)"},
    {"id": "claude-sonnet-5-5-high", "label": "Claude Sonnet 5.5 (High · AI Pro)"},
    {"id": "claude-opus-5-5-medium", "label": "Claude Opus 5.5 (Medium · AI Pro)"},
    {"id": "claude-opus-5-5-high", "label": "Claude Opus 5.5 (High · AI Pro)"},
]


def _agy_creationflags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def _find_agy_exe() -> str | None:
    found = shutil.which("agy")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Antigravity" / "agy.exe",
        Path.home() / ".local" / "bin" / ("agy.exe" if os.name == "nt" else "agy"),
    ]
    for path in candidates:
        try:
            if str(path) and path.is_file():
                return str(path)
        except OSError:
            continue
    return None


def _agy_env() -> dict[str, str]:
    env = os.environ.copy()
    # Keep agy on the user's cached Google AI Pro login instead of API-key billing.
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        env.pop(var, None)
    return env


def _agy_chat_workdir() -> Path:
    workdir = APP_DATA / "antigravity-chat-sandbox"
    workdir.mkdir(parents=True, exist_ok=True)
    return workdir


def _agy_status(force: bool = False) -> dict:
    now = time.monotonic()
    with _AGY_LOCK:
        cached = _AGY_STATUS_CACHE.get("data")
        if not force and cached is not None and now - float(_AGY_STATUS_CACHE.get("checked_at", 0.0)) < 10.0:
            return dict(cached)
    exe = _find_agy_exe()
    if not exe:
        result = {
            "installed": False,
            "logged_in": False,
            "path": "",
            "detail": "Antigravity CLI(agy)가 설치되어 있지 않습니다.",
        }
    else:
        try:
            completed = subprocess.run(
                [exe, "login", "--status"],
                cwd=str(_agy_chat_workdir()),
                env=_agy_env(),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=8,
                stdin=subprocess.DEVNULL,
                creationflags=_agy_creationflags(),
            )
            combined = ((completed.stdout or "") + " " + (completed.stderr or "")).strip()
            not_logged = bool(re.search(r"not\s+(?:logged|signed)|unauthenticated|login\s+required|no\s+credentials", combined, re.IGNORECASE))
            logged_in = completed.returncode == 0 and not not_logged
            detail = (combined.splitlines()[0][:180] if combined else ("Google 계정으로 연결됨" if logged_in else "agy login 실행 필요"))
            result = {
                "installed": True,
                "logged_in": logged_in,
                "path": exe,
                "detail": detail,
            }
        except subprocess.TimeoutExpired:
            result = {
                "installed": True,
                "logged_in": False,
                "path": exe,
                "detail": "agy 상태 확인 시간이 초과되었습니다.",
            }
        except OSError as exc:
            result = {
                "installed": False,
                "logged_in": False,
                "path": exe,
                "detail": "agy를 실행할 수 없습니다: " + str(exc)[:160],
            }
    with _AGY_LOCK:
        _AGY_STATUS_CACHE["checked_at"] = now
        _AGY_STATUS_CACHE["data"] = dict(result)
    return result


def _agy_require_exe() -> str:
    exe = _find_agy_exe()
    if not exe:
        raise ProviderError("PC에 Google Antigravity CLI(agy)가 설치되어 있지 않습니다. PowerShell에서 설치 후 agy login을 실행해 주세요.")
    return exe


def _agy_error_from_process(returncode: int, text: str) -> str:
    clean = (text or "").strip()
    if returncode == 3 or re.search(r"quota|rate\s*limit|usage\s*limit|exceeded", clean, re.IGNORECASE):
        return "Google Antigravity 할당량(5시간/주간 한도)에 도달했습니다. 잠시 후 다시 시도하거나 다른 제공사를 이용해 주세요."
    if re.search(r"auth|login|sign\s*in|credential|unauthenticated", clean, re.IGNORECASE):
        return "Google Antigravity 로그인이 필요합니다. PowerShell에서 ‘agy login’을 실행해 Google AI Pro 계정으로 로그인해 주세요."
    if clean:
        return "Antigravity CLI 오류: " + clean[:800]
    return f"Antigravity CLI가 비정상 종료되었습니다(코드 {returncode})."


def _agy_list_models() -> list[dict[str, str]]:
    exe = _agy_require_exe()
    try:
        completed = subprocess.run(
            [exe, "models"],
            cwd=str(_agy_chat_workdir()),
            env=_agy_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            stdin=subprocess.DEVNULL,
            creationflags=_agy_creationflags(),
        )
    except subprocess.TimeoutExpired:
        raise ProviderError("Antigravity 모델 목록 조회 시간이 초과되었습니다.") from None
    except OSError as exc:
        raise ProviderError("Antigravity CLI 실행 실패: " + str(exc)[:200]) from None
    if completed.returncode != 0:
        raise ProviderError(_agy_error_from_process(completed.returncode, completed.stderr or completed.stdout))
    raw = (completed.stdout or "").strip()
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    try:
        parsed = json.loads(raw)
        items = parsed if isinstance(parsed, list) else parsed.get("models", []) if isinstance(parsed, dict) else []
        for entry in items:
            if isinstance(entry, str):
                slug, label = entry.strip(), entry.strip()
            elif isinstance(entry, dict):
                slug = str(entry.get("id") or entry.get("slug") or entry.get("name") or "").strip()
                label = str(entry.get("label") or entry.get("display_name") or entry.get("displayName") or slug).strip()
            else:
                continue
            if slug and slug not in seen:
                seen.add(slug)
                found.append({"id": slug, "label": label or slug})
    except ValueError:
        for line in raw.splitlines():
            line_clean = line.strip()
            if not line_clean or line_clean.startswith("#"):
                continue
            match = _AGY_SLUG_RE.search(line_clean)
            if not match:
                continue
            slug = match.group(1).strip()
            if slug and slug not in seen:
                seen.add(slug)
                extra = line_clean[match.end():].strip(" -|:·\t")
                label = f"{slug} · {extra[:90]}" if extra else slug
                found.append({"id": slug, "label": label})
    if not found:
        return list(_AGY_FALLBACK_MODELS)
    return found[:300]


def _agy_format_prompt(messages: list[dict[str, str]]) -> str:
    if len(messages) == 1 and messages[0].get("role") == "user":
        return messages[0]["content"]
    parts = [
        "Continue the following conversation naturally and answer the latest User message directly. "
        "Do not edit or create any files."
    ]
    for item in messages[:-1]:
        role = "User" if item["role"] == "user" else "Assistant"
        parts.append(f"[{role}]\n{item['content']}")
    latest = messages[-1]
    parts.append(f"[Latest User Message]\n{latest['content']}")
    return "\n\n".join(parts)


def _agy_build_cmd(exe: str, model: str, reasoning_effort: str | None, output_format: str, prompt: str) -> tuple[list[str], str | None]:
    cmd = [exe, "--mode", "plan", "--output-format", output_format, "--print-timeout", "180s"]
    clean_model = (model or "").strip()
    if clean_model and clean_model.lower() != "default":
        cmd.extend(["--model", clean_model])
    if reasoning_effort and not _AGY_EFFORT_SUFFIX_RE.search(clean_model):
        cmd.extend(["--effort", reasoning_effort])
    if len(prompt) <= 6000 and "\x00" not in prompt:
        cmd.extend(["-p", prompt])
        return cmd, None
    cmd.extend(["--print", "--input-format", "text"])
    return cmd, prompt


def _agy_extract_usage(container: object) -> dict:
    if not isinstance(container, dict):
        return {}
    raw = container.get("usage") if isinstance(container.get("usage"), dict) else container
    if not isinstance(raw, dict):
        return {}
    inp = raw.get("input_tokens", raw.get("prompt_tokens", raw.get("input")))
    out = raw.get("output_tokens", raw.get("completion_tokens", raw.get("output")))
    tot = raw.get("total_tokens", raw.get("total"))
    result = {}
    for key, val in (("input", inp), ("output", out), ("total", tot)):
        if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
            result[key] = val
    return result


def _agy_chat(model: str, messages: list[dict[str, str]], reasoning_effort: str | None = None) -> dict:
    exe = _agy_require_exe()
    prompt = _agy_format_prompt(messages)
    cmd, stdin_text = _agy_build_cmd(exe, model, reasoning_effort, "json", prompt)
    try:
        completed = subprocess.run(
            cmd,
            input=stdin_text,
            cwd=str(_agy_chat_workdir()),
            env=_agy_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=200,
            stdin=None if stdin_text is not None else subprocess.DEVNULL,
            creationflags=_agy_creationflags(),
        )
    except subprocess.TimeoutExpired:
        raise ProviderError("Antigravity 응답 시간이 초과되었습니다(200초). 프롬프트를 줄이거나 다시 시도해 주세요.") from None
    except OSError as exc:
        raise ProviderError("Antigravity CLI를 실행하지 못했습니다: " + str(exc)[:240]) from None
    raw_out = (completed.stdout or "").strip()
    data = None
    if raw_out:
        try:
            data = json.loads(raw_out)
        except ValueError:
            for line in reversed(raw_out.splitlines()):
                line = line.strip()
                if line.startswith("{") and line.endswith("}"):
                    try:
                        data = json.loads(line)
                        break
                    except ValueError:
                        continue
    if isinstance(data, dict):
        payload = data.get("result") if isinstance(data.get("result"), dict) else data
        status = str(payload.get("status", "")).upper()
        if status == "ERROR" or (completed.returncode != 0 and not payload.get("response")):
            err = str(payload.get("error") or completed.stderr or raw_out)
            raise ProviderError(_agy_error_from_process(completed.returncode or 1, err))
        text = str(payload.get("response") or payload.get("text") or "")
        return {"text": text, "usage": _agy_extract_usage(payload)}
    if completed.returncode != 0:
        raise ProviderError(_agy_error_from_process(completed.returncode, completed.stderr or raw_out))
    return {"text": raw_out, "usage": {}}


def _agy_stream(model: str, messages: list[dict[str, str]], reasoning_effort: str | None = None):
    exe = _agy_require_exe()
    prompt = _agy_format_prompt(messages)
    cmd, stdin_text = _agy_build_cmd(exe, model, reasoning_effort, "stream-json", prompt)
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(_agy_chat_workdir()),
            env=_agy_env(),
            stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=_agy_creationflags(),
        )
    except OSError as exc:
        raise ProviderError("Antigravity CLI를 실행하지 못했습니다: " + str(exc)[:240]) from None

    stderr_chunks: list[str] = []

    def _drain_stderr():
        try:
            if proc.stderr is not None:
                data = proc.stderr.read(65536)
                if data:
                    stderr_chunks.append(data)
        except OSError:
            pass

    def _feed_stdin():
        try:
            if proc.stdin is not None and stdin_text is not None:
                proc.stdin.write(stdin_text)
                proc.stdin.close()
        except OSError:
            pass

    stderr_thread = threading.Thread(target=_drain_stderr, daemon=True)
    stderr_thread.start()
    if stdin_text is not None:
        threading.Thread(target=_feed_stdin, daemon=True).start()

    usage: dict = {}
    emitted_any = False
    result_error = ""
    try:
        assert proc.stdout is not None
        for raw_line in proc.stdout:
            line = raw_line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            kind = str(event.get("event") or event.get("type") or "")
            if kind == "step_update":
                step = event.get("step_update") if isinstance(event.get("step_update"), dict) else event
                delta = step.get("text_delta")
                if isinstance(delta, str) and delta:
                    emitted_any = True
                    yield {"type": "delta", "text": delta}
            elif kind == "result":
                res = event.get("result") if isinstance(event.get("result"), dict) else event
                usage.update(_agy_extract_usage(res))
                res_text = res.get("response")
                if not emitted_any and isinstance(res_text, str) and res_text:
                    emitted_any = True
                    yield {"type": "delta", "text": res_text}
                if str(res.get("status", "")).upper() == "ERROR":
                    result_error = str(res.get("error") or "")
            elif isinstance(event.get("text_delta"), str) and event["text_delta"]:
                emitted_any = True
                yield {"type": "delta", "text": event["text_delta"]}
        proc.wait(timeout=15)
        stderr_thread.join(timeout=2)
        if result_error and not emitted_any:
            raise ProviderError(_agy_error_from_process(proc.returncode or 1, result_error))
        if proc.returncode != 0 and not emitted_any:
            raise ProviderError(_agy_error_from_process(proc.returncode, "".join(stderr_chunks)))
        _record_usage("antigravity", usage)
        yield {"type": "done", "usage": usage}
    finally:
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        for stream in (proc.stdout, proc.stderr, proc.stdin):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass


def _agy_billing_report(local: dict) -> dict:
    status = _agy_status(force=True)
    if not status["installed"]:
        return {
            "provider": "antigravity",
            "kind": "quota",
            "headline": "CLI 미설치",
            "summary": "PC에 Antigravity CLI(agy)를 설치하고 agy login을 실행하면 Google AI Pro 할당량으로 사용할 수 있어요.",
            "local_usage": local,
        }
    if not status["logged_in"]:
        return {
            "provider": "antigravity",
            "kind": "quota",
            "headline": "로그인 필요",
            "summary": "PowerShell에서 ‘agy login’으로 Google AI Pro 계정에 로그인해 주세요.",
            "local_usage": local,
        }
    try:
        completed = subprocess.run(
            [status["path"], "usage", "--json"],
            cwd=str(_agy_chat_workdir()),
            env=_agy_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=12,
            stdin=subprocess.DEVNULL,
            creationflags=_agy_creationflags(),
        )
        raw = (completed.stdout or "").strip()
        summary = "Google AI Pro 로컬 CLI 연결됨 · 5시간/주간 구독 할당량 적용"
        if completed.returncode == 0 and raw:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    bits = []
                    for key in ("plan", "tier", "five_hour_remaining", "weekly_remaining", "remaining_percent", "reset_at"):
                        if parsed.get(key) is not None:
                            bits.append(f"{key}: {parsed[key]}")
                    if bits:
                        summary = " · ".join(bits[:4])
            except ValueError:
                summary = raw.splitlines()[0][:180]
        return {
            "provider": "antigravity",
            "kind": "quota",
            "headline": "AI Pro 연결됨",
            "summary": summary,
            "local_usage": local,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception:
        return {
            "provider": "antigravity",
            "kind": "quota",
            "headline": "AI Pro 연결됨",
            "summary": "로컬 agy CLI가 연결되어 있습니다. 세부 할당량은 터미널에서 ‘agy usage’로 확인하세요.",
            "local_usage": local,
        }


def _billing_report(provider: str) -> dict:
    with KEYS_LOCK:
        key = BILLING_KEYS.get(provider, "")
    local = _local_usage(provider)
    if provider == "antigravity":
        return _agy_billing_report(local)
    if provider not in BILLING_PROVIDERS:
        return {"provider": provider, "kind": "local", "local_usage": local}
    if not key:
        raise ProviderError("먼저 이 제공사의 조회용 관리 키를 등록해 주세요.")

    if provider == "openrouter":
        response = _request_json("https://openrouter.ai/api/v1/credits", provider, key, timeout=30)
        data = response.get("data", {})
        try:
            total_credits = float(data["total_credits"])
            total_usage = float(data["total_usage"])
        except (KeyError, TypeError, ValueError):
            raise ProviderError("OpenRouter 크레딧 응답을 읽을 수 없습니다.") from None
        return {
            "provider": provider, "kind": "balance", "currency": "USD",
            "total_credits": total_credits, "total_usage": total_usage,
            "remaining": max(0.0, total_credits - total_usage), "local_usage": local,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    end_time = int(time.time())
    start_time = end_time - 30 * 24 * 60 * 60
    amount = 0.0
    if provider == "openai":
        page = None
        for _ in range(10):
            query = {"start_time": start_time, "end_time": end_time, "bucket_width": "1d", "limit": 31}
            if page:
                query["page"] = page
            url = "https://api.openai.com/v1/organization/costs?" + urllib.parse.urlencode(query)
            response = _request_json(url, provider, key, timeout=30)
            for bucket in response.get("data", []):
                for row in bucket.get("results", []):
                    amount_value = row.get("amount", {}).get("value")
                    if isinstance(amount_value, (int, float)) and not isinstance(amount_value, bool):
                        amount += float(amount_value)
            page = response.get("next_page") if response.get("has_more") else None
            if not page:
                break
        return {
            "provider": provider, "kind": "spend", "period_days": 30,
            "currency": "USD", "amount": round(amount, 6), "local_usage": local,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    starting_at = (datetime.now(timezone.utc) - timedelta(days=30)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    ending_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    page = None
    for _ in range(10):
        query = {"starting_at": starting_at, "ending_at": ending_at, "limit": 1000}
        if page:
            query["page"] = page
        url = "https://api.anthropic.com/v1/organizations/analytics/cost?" + urllib.parse.urlencode(query)
        response = _request_json(
            url, provider, key, timeout=30,
            extra_headers={"anthropic-beta": "analytics-usage-cost-2026-08-24"},
        )
        for row in response.get("data", []):
            try:
                # Anthropic reports analytics amounts in cents.
                amount += float(row.get("cost", {}).get("amount", "0")) / 100.0
            except (TypeError, ValueError):
                continue
        page = response.get("next_page") if response.get("has_more") else None
        if not page:
            break
    return {
        "provider": provider, "kind": "spend", "period_days": 30,
        "currency": "USD", "amount": round(amount, 6), "local_usage": local,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "data_refreshed_at": response.get("data_refreshed_at"),
    }


def _get_key(provider: str) -> str:
    with KEYS_LOCK:
        key = API_KEYS.get(provider, "")
    if not key:
        raise ProviderError("먼저 API 키 설정에서 이 제공사의 키를 등록해 주세요.")
    return key


def _list_models(provider: str) -> list[dict[str, str]]:
    if provider == "antigravity":
        return _agy_list_models()
    key = _get_key(provider)
    url = PROVIDERS[provider]["models"]
    if provider == "google":
        url += "?" + urllib.parse.urlencode({"key": key, "pageSize": "1000"})
    response = _request_json(url, provider, key, timeout=45)
    result = []
    if provider == "google":
        for item in response.get("models", []):
            if "generateContent" not in item.get("supportedGenerationMethods", []):
                continue
            model_id = str(item.get("name", ""))
            if model_id:
                result.append({"id": model_id, "label": str(item.get("displayName") or model_id)})
    elif provider == "anthropic":
        for item in response.get("data", []):
            model_id = str(item.get("id", ""))
            if model_id:
                result.append({"id": model_id, "label": str(item.get("display_name") or model_id)})
    else:
        for item in response.get("data", []):
            model_id = str(item.get("id", ""))
            if not model_id:
                continue
            label = model_id
            pricing = item.get("pricing")
            if provider == "openrouter" and isinstance(pricing, dict):
                try:
                    in_cost = float(pricing.get("prompt", pricing.get("input", "0"))) * 1_000_000
                    out_cost = float(pricing.get("completion", pricing.get("output", "0"))) * 1_000_000
                    label += " · 입력 $" + format(in_cost, ".3g") + "/M, 출력 $" + format(out_cost, ".3g") + "/M"
                except (TypeError, ValueError):
                    pass
            result.append({"id": model_id, "label": label})
    result.sort(key=lambda item: item["id"].lower())
    return result[:3000]


_ALLOWED_IMAGE_MIMES = ("image/jpeg", "image/png", "image/webp")
_BASE64_RE = re.compile(r"^[A-Za-z0-9+/=\r\n]+$")


def _validate_messages(value: object) -> list[dict]:
    if not isinstance(value, list) or not value or len(value) > 100:
        raise ProviderError("대화 내용을 확인해 주세요.")
    result = []
    for item in value:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant"):
            raise ProviderError("대화 내용을 확인해 주세요.")
        content = item.get("content")
        if not isinstance(content, str) or len(content) > 200_000:
            raise ProviderError("메시지가 너무 깁니다.")
        entry: dict = {"role": item["role"], "content": content}
        raw_images = item.get("images")
        if isinstance(raw_images, list) and raw_images and item["role"] == "user":
            clean_imgs = []
            for img in raw_images[:3]:
                if not isinstance(img, dict):
                    continue
                mime = str(img.get("mime") or "").strip().lower()
                b64 = str(img.get("data") or "").strip()
                if mime not in _ALLOWED_IMAGE_MIMES or not b64 or len(b64) > 1_600_000 or not _BASE64_RE.fullmatch(b64):
                    raise ProviderError("첨부 이미지 형식 또는 크기를 확인해 주세요.")
                clean_imgs.append({"mime": mime, "data": b64})
            if clean_imgs:
                entry["images"] = clean_imgs
        result.append(entry)
    return result


def _format_provider_messages(provider: str, messages: list[dict]) -> list[dict]:
    if provider in ("openrouter", "openai", "meta"):
        out = []
        for item in messages:
            imgs = item.get("images") or []
            if imgs and item["role"] == "user":
                parts: list[dict] = [{"type": "text", "text": item["content"] or " "}]
                for img in imgs:
                    parts.append({"type": "image_url", "image_url": {"url": f"data:{img['mime']};base64,{img['data']}"}})
                out.append({"role": item["role"], "content": parts})
            else:
                out.append({"role": item["role"], "content": item["content"]})
        return out
    if provider == "anthropic":
        out = []
        for item in messages:
            imgs = item.get("images") or []
            if imgs and item["role"] == "user":
                parts = [
                    {"type": "image", "source": {"type": "base64", "media_type": img["mime"], "data": img["data"]}}
                    for img in imgs
                ]
                parts.append({"type": "text", "text": item["content"] or " "})
                out.append({"role": item["role"], "content": parts})
            else:
                out.append({"role": item["role"], "content": item["content"]})
        return out
    out = []
    for item in messages:
        parts = [{"text": item["content"] or " "}]
        if item["role"] == "user":
            for img in (item.get("images") or []):
                parts.append({"inlineData": {"mimeType": img["mime"], "data": img["data"]}})
        out.append({"role": "model" if item["role"] == "assistant" else "user", "parts": parts})
    return out


def _chat(provider: str, model: str, messages: list[dict], reasoning_effort: str | None = None) -> dict:
    if provider == "antigravity":
        return _agy_chat(model, [{"role": m["role"], "content": m["content"]} for m in messages], reasoning_effort)
    key = _get_key(provider)
    if not model or len(model) > 300 or any(ord(char) < 32 for char in model):
        raise ProviderError("모델 ID를 확인해 주세요.")

    if provider in ("openrouter", "openai", "meta"):
        payload = {"model": model, "messages": _format_provider_messages(provider, messages)}
        if provider in ("openrouter", "openai", "meta") and reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort
        response = _request_json(
            PROVIDERS[provider]["chat"], provider, key,
            payload,
        )
        try:
            answer = response["choices"][0]["message"]["content"]
            if isinstance(answer, list):
                answer = "".join(str(part.get("text", "")) for part in answer if isinstance(part, dict))
            usage = response.get("usage", {})
            values = {
                "input": usage.get("prompt_tokens"),
                "output": usage.get("completion_tokens"),
                "total": usage.get("total_tokens"),
                "cost": usage.get("cost"),
            }
            return {"text": str(answer or ""), "usage": {k: v for k, v in values.items() if v is not None}}
        except (KeyError, IndexError, TypeError):
            raise ProviderError("모델 응답에 답변이 없었습니다.") from None

    if provider == "anthropic":
        response = _request_json(
            PROVIDERS[provider]["chat"], provider, key,
            {"model": model, "max_tokens": 4096, "messages": _format_provider_messages(provider, messages)},
        )
        answer = "".join(
            str(block.get("text", "")) for block in response.get("content", [])
            if block.get("type") == "text"
        )
        usage = response.get("usage", {})
        values = {"input": usage.get("input_tokens"), "output": usage.get("output_tokens")}
        return {"text": answer, "usage": {k: v for k, v in values.items() if v is not None}}

    contents = _format_provider_messages("google", messages)
    url = PROVIDERS["google"]["chat"] + urllib.parse.quote(model, safe="/") + ":generateContent?"
    url += urllib.parse.urlencode({"key": key})
    response = _request_json(url, provider, key, {"contents": contents})
    try:
        answer = "".join(str(part.get("text", "")) for part in response["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        if response.get("promptFeedback", {}).get("blockReason"):
            raise ProviderError("Google이 안전성 기준에 따라 이 요청을 차단했습니다.") from None
        raise ProviderError("모델 응답에 답변이 없었습니다.") from None
    usage = response.get("usageMetadata", {})
    values = {
        "input": usage.get("promptTokenCount"),
        "output": usage.get("candidatesTokenCount"),
        "total": usage.get("totalTokenCount"),
    }
    return {"text": answer, "usage": {k: v for k, v in values.items() if v is not None}}


def _sse_events(response):
    event_name, data_lines = "message", []
    for raw_line in response:
        line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
        if not line:
            if data_lines:
                yield event_name, "\n".join(data_lines)
            event_name, data_lines = "message", []
        elif line.startswith("event:"):
            event_name = line[6:].strip() or "message"
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
    if data_lines:
        yield event_name, "\n".join(data_lines)


def _provider_stream(url: str, provider: str, key: str, payload: dict, extra_headers: dict[str, str] | None = None):
    headers = _headers(provider, key)
    headers["Accept"] = "text/event-stream"
    if extra_headers:
        headers.update(extra_headers)
    headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers=headers)
    try:
        return urllib.request.urlopen(request, timeout=110)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(256 * 1024)
        except Exception:
            body = b""
        raise ProviderError(_error_message(body, provider, key)) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError("제공사에 연결하지 못했습니다. 네트워크 연결을 확인해 주세요.") from None


def _stream_error_message(value: object, key: str) -> str:
    return _redact_error_secrets(str(value or "제공사에서 스트리밍을 중단했습니다."), key)


def _chat_stream_events(provider: str, model: str, messages: list[dict], reasoning_effort: str | None = None):
    if provider == "antigravity":
        if not model or len(model) > 300 or any(ord(char) < 32 for char in model):
            raise ProviderError("모델 ID를 확인해 주세요.")
        if reasoning_effort is not None and reasoning_effort not in ("low", "medium", "high", "xhigh", "max"):
            raise ProviderError("추론 강도 설정을 확인해 주세요.")
        return _agy_stream(model, [{"role": m["role"], "content": m["content"]} for m in messages], reasoning_effort)
    key = _get_key(provider)
    if not model or len(model) > 300 or any(ord(char) < 32 for char in model):
        raise ProviderError("모델 ID를 확인해 주세요.")
    if reasoning_effort is not None and reasoning_effort not in ("low", "medium", "high", "xhigh", "max"):
        raise ProviderError("추론 강도 설정을 확인해 주세요.")
    if provider in ("openrouter", "openai", "meta"):
        payload = {"model": model, "messages": _format_provider_messages(provider, messages), "stream": True}
        if reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort
        if provider in ("openrouter", "openai"):
            payload["stream_options"] = {"include_usage": True}
        url, extra_headers = PROVIDERS[provider]["chat"], None
    elif provider == "anthropic":
        payload = {"model": model, "max_tokens": 4096, "messages": _format_provider_messages(provider, messages), "stream": True}
        url, extra_headers = PROVIDERS[provider]["chat"], {"anthropic-version": "2023-06-01"}
    else:
        contents = _format_provider_messages("google", messages)
        payload = {"contents": contents}
        url = PROVIDERS["google"]["chat"] + urllib.parse.quote(model, safe="/") + ":streamGenerateContent?"
        url += urllib.parse.urlencode({"key": key, "alt": "sse"})
        extra_headers = None
    return _iter_chat_stream(provider, key, url, payload, extra_headers)


def _iter_chat_stream(provider: str, key: str, url: str, payload: dict, extra_headers: dict[str, str] | None):
    usage: dict = {}
    with _provider_stream(url, provider, key, payload, extra_headers) as response:
        for event_name, raw_data in _sse_events(response):
            if raw_data == "[DONE]":
                break
            try:
                data = json.loads(raw_data)
            except json.JSONDecodeError:
                continue
            if provider in ("openrouter", "openai", "meta"):
                if isinstance(data.get("error"), dict):
                    raise ProviderError(_stream_error_message(data["error"].get("message"), key))
                choices = data.get("choices") or []
                if choices:
                    delta = choices[0].get("delta", {}).get("content")
                    if isinstance(delta, list):
                        delta = "".join(str(part.get("text", "")) for part in delta if isinstance(part, dict))
                    if isinstance(delta, str) and delta:
                        yield {"type": "delta", "text": delta}
                raw_usage = data.get("usage")
                if isinstance(raw_usage, dict):
                    values = {"input": raw_usage.get("prompt_tokens"), "output": raw_usage.get("completion_tokens"), "total": raw_usage.get("total_tokens"), "cost": raw_usage.get("cost")}
                    usage.update({name: value for name, value in values.items() if value is not None})
            elif provider == "anthropic":
                kind = data.get("type") or event_name
                if kind == "error":
                    error = data.get("error") or {}
                    raise ProviderError(_stream_error_message(error.get("message") or "Anthropic 스트리밍 요청이 중단됐습니다.", key))
                if kind == "message_start":
                    raw_usage = data.get("message", {}).get("usage", {})
                    if raw_usage.get("input_tokens") is not None:
                        usage["input"] = raw_usage["input_tokens"]
                elif kind == "content_block_delta":
                    delta = data.get("delta", {})
                    text = delta.get("text") if delta.get("type") == "text_delta" else None
                    if isinstance(text, str) and text:
                        yield {"type": "delta", "text": text}
                elif kind == "message_delta":
                    raw_usage = data.get("usage", {})
                    if raw_usage.get("output_tokens") is not None:
                        usage["output"] = raw_usage["output_tokens"]
            else:
                if isinstance(data.get("error"), dict):
                    raise ProviderError(_stream_error_message(data["error"].get("message") or "Google 스트리밍 요청이 중단됐습니다.", key))
                if data.get("promptFeedback", {}).get("blockReason"):
                    raise ProviderError("Google이 안전성 기준에 따라 이 요청을 차단했습니다.")
                for candidate in data.get("candidates", []):
                    for part in candidate.get("content", {}).get("parts", []):
                        text = part.get("text")
                        if isinstance(text, str) and text:
                            yield {"type": "delta", "text": text}
                raw_usage = data.get("usageMetadata", {})
                values = {"input": raw_usage.get("promptTokenCount"), "output": raw_usage.get("candidatesTokenCount"), "total": raw_usage.get("totalTokenCount")}
                usage.update({name: value for name, value in values.items() if value is not None})
    _record_usage(provider, usage)
    yield {"type": "done", "usage": usage}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Nelta"
    sys_version = ""

    def log_message(self, _format: str, *args: object) -> None:
        return

    def _security_headers(self, cache_control: str = "no-store") -> None:
        self.send_header("Cache-Control", cache_control)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(self), microphone=(self), geolocation=(), payment=(), usb=()")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; connect-src 'self'; img-src 'self' data: https:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' data: https://fonts.gstatic.com; "
            "script-src 'self'; object-src 'none'; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        )
        self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:" + str(self.server.server_port))
        self.send_header("Vary", "Origin")

    def _json(self, status: int, value: dict) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self.close_connection = True

    def _write_sse_chunk(self, value: dict) -> None:
        body = ("data: " + json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n\n").encode("utf-8")
        self.wfile.write((format(len(body), "x") + "\r\n").encode("ascii") + body + b"\r\n")
        self.wfile.flush()

    def _stream_chat(self, provider: str, model: str, messages: list[dict[str, str]], reasoning_effort: str | None) -> None:
        try:
            events = _chat_stream_events(provider, model.strip(), messages, reasoning_effort)
        except ProviderError as exc:
            self._json(400, {"error": str(exc)})
            return
        disconnected = False
        writing_to_client = True
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Transfer-Encoding", "chunked")
            self._security_headers("no-cache, no-store, no-transform")
            self.end_headers()
            self._write_sse_chunk({"type": "status", "text": "모델에 연결했어요. 답변을 작성하고 있습니다."})
            writing_to_client = False
            for item in events:
                writing_to_client = True
                self._write_sse_chunk(item)
                writing_to_client = False
        except OSError:
            if writing_to_client:
                disconnected = True
                self.close_connection = True
            else:
                try:
                    self._write_sse_chunk({"type": "error", "error": "답변 스트림이 중단됐습니다. 다시 시도해 주세요."})
                except OSError:
                    disconnected = True
                    self.close_connection = True
        except ProviderError as exc:
            try:
                self._write_sse_chunk({"type": "error", "error": str(exc)})
            except OSError:
                disconnected = True
                self.close_connection = True
        except Exception:
            try:
                self._write_sse_chunk({"type": "error", "error": "답변 스트림이 중단됐습니다. 다시 시도해 주세요."})
            except OSError:
                disconnected = True
                self.close_connection = True
        finally:
            try:
                events.close()
            except Exception:
                pass
            if not disconnected:
                try:
                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
                except OSError:
                    self.close_connection = True


    def _stream_dev_auto_loop(self, body: dict) -> None:
        worker_cfg = body.get("worker") if isinstance(body.get("worker"), dict) else {}
        sub_worker_cfg = body.get("sub_worker") if isinstance(body.get("sub_worker"), dict) else None
        planner_cfg = body.get("planner") if isinstance(body.get("planner"), dict) else {}
        reviewer_cfg = body.get("reviewer") if isinstance(body.get("reviewer"), dict) else None
        try:
            max_iters = int(body.get("max_iters", 3))
        except (TypeError, ValueError):
            max_iters = 3
        run_review = body.get("run_review") is not False
        try:
            events = devagent.iter_auto_loop(
                body.get("task", ""),
                body.get("files"),
                worker_cfg,
                planner_cfg,
                _chat,
                usage_callback=_record_usage,
                extra_context=body.get("context", ""),
                max_iters=max_iters,
                run_review=run_review,
                sub_worker_cfg=sub_worker_cfg,
                reviewer_cfg=reviewer_cfg,
            )
        except devagent.AgentError as exc:
            self._json(400, {"error": str(exc)})
            return
        disconnected = False
        writing_to_client = True
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Transfer-Encoding", "chunked")
            self._security_headers("no-cache, no-store, no-transform")
            self.end_headers()
            writing_to_client = False
            for item in events:
                writing_to_client = True
                self._write_sse_chunk(item)
                writing_to_client = False
        except OSError:
            if writing_to_client:
                disconnected = True
                self.close_connection = True
            else:
                try:
                    self._write_sse_chunk({"type": "error", "error": "자동 루프 실행 중 네트워크/파일 오류가 발생했습니다."})
                except OSError:
                    disconnected = True
                    self.close_connection = True
        except devagent.AgentError as exc:
            try:
                self._write_sse_chunk({"type": "error", "error": str(exc)})
            except OSError:
                disconnected = True
                self.close_connection = True
        except ProviderError as exc:
            try:
                self._write_sse_chunk({"type": "error", "error": str(exc)})
            except OSError:
                disconnected = True
                self.close_connection = True
        except Exception:
            try:
                self._write_sse_chunk({"type": "error", "error": "자동 수정 루프가 중단되었습니다. 모델 설정과 선택 파일을 확인해 주세요."})
            except OSError:
                disconnected = True
                self.close_connection = True
        finally:
            try:
                events.close()
            except Exception:
                pass
            if not disconnected:
                try:
                    self.wfile.write(b"0\r\n\r\n")
                    self.wfile.flush()
                except OSError:
                    self.close_connection = True

    def _local_host(self) -> bool:
        expected = "127.0.0.1:" + str(self.server.server_port)
        if self.headers.get("Host", "").lower() != expected:
            self._json(403, {"error": "이 로컬 앱에서 시작된 요청만 허용됩니다."})
            return False
        fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if fetch_site and fetch_site not in ("same-origin", "none"):
            self._json(403, {"error": "외부 사이트에서 시작된 로컬 요청은 차단되었습니다."})
            return False
        return True

    def _local_write(self) -> bool:
        if not self._local_host():
            return False
        expected = "http://127.0.0.1:" + str(self.server.server_port)
        if self.headers.get("Origin") != expected:
            self._json(403, {"error": "이 로컬 앱에서 시작된 요청만 허용됩니다."})
            return False
        return True

    def do_OPTIONS(self) -> None:
        if not self._local_write():
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Orbit-Dev-Session")
        self._security_headers()
        self.end_headers()

    def _dev_mode_allowed(self) -> bool:
        if DEV_MODE_ENABLED:
            return True
        self._json(403, {"error": "개발 모드가 비활성화되어 있습니다. `python server.py --dev-mode`로 실행해 주세요.", "dev_mode_disabled": True})
        return False

    def _developer_authorized(self) -> bool:
        if not self._dev_mode_allowed():
            return False
        token = self.headers.get("X-Orbit-Dev-Session", "")
        if _valid_dev_session(token):
            return True
        self._json(401, {"error": "개발 모드 잠금이 만료됐습니다. 암호를 다시 입력해 주세요."})
        return False

    def _body(self, max_bytes: int = MAX_BODY) -> dict | None:
        if self.headers.get_all("Transfer-Encoding"):
            self._json(411, {"error": "Content-Length 헤더가 필요합니다."})
            return None
        cl_values = [v.strip() for v in (self.headers.get_all("Content-Length") or []) if v.strip()]
        if len(cl_values) > 1:
            self._json(400, {"error": "요청 형식이 올바르지 않습니다."})
            return None
        if cl_values:
            if not cl_values[0].isascii() or not cl_values[0].isdigit():
                self._json(400, {"error": "요청 형식이 올바르지 않습니다."})
                return None
            length = int(cl_values[0])
        else:
            length = 0
        if length < 0 or length > max_bytes:
            self._json(413, {"error": "요청이 너무 큽니다."})
            return None
        conn = getattr(self, "connection", None)
        prev_timeout = None
        timeout_set = False
        try:
            if length and conn is not None:
                prev_timeout = conn.gettimeout()
                conn.settimeout(30.0)
                timeout_set = True
            raw = self.rfile.read(length) if length else b""
            if len(raw) != length:
                self._json(400, {"error": "요청 본문이 불완전합니다."})
                return None
            value = json.loads(raw.decode("utf-8"))
            if not isinstance(value, dict):
                raise ValueError()
            return value
        except TimeoutError:
            self._json(408, {"error": "요청 본문 수신 시간이 초과되었습니다."})
            return None
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            self._json(400, {"error": "요청 형식이 올바르지 않습니다."})
            return None
        finally:
            if timeout_set and conn is not None:
                try:
                    conn.settimeout(prev_timeout)
                except OSError:
                    pass

    def do_GET(self) -> None:
        if not self._local_host():
            return
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path.startswith("/api/") and self.headers.get("Origin") not in (
            None, "http://127.0.0.1:" + str(self.server.server_port)
        ):
            self._json(403, {"error": "이 로컬 앱에서 시작된 요청만 허용됩니다."})
            return
        if parsed.path == "/api/image-proxy":
            target_url = urllib.parse.parse_qs(parsed.query).get("url", [""])[0]
            try:
                _assert_safe_public_https_url(target_url, allow_hosts=("search.pstatic.net",))
            except ValueError:
                self._json(400, {"error": "허용되지 않는 이미지 주소입니다."})
                return
            class _AllowedImageRedirectHandler(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, req, fp, code, msg, headers, newurl):
                    try:
                        _assert_safe_public_https_url(newurl, allow_hosts=("search.pstatic.net",))
                    except ValueError:
                        return None
                    return super().redirect_request(req, fp, code, msg, headers, newurl)
            opener = urllib.request.build_opener(_AllowedImageRedirectHandler())
            request = urllib.request.Request(target_url, headers={"User-Agent": "OrbitAIStudio/1.0", "Accept": "image/jpeg,image/png,image/webp,image/gif"}, method="GET")
            try:
                with opener.open(request, timeout=5.0) as upstream:
                    content_type = (upstream.headers.get("Content-Type", "") or "").split(";")[0].strip().lower()
                    if content_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
                        self._json(415, {"error": "허용되지 않는 이미지 형식입니다."})
                        return
                    body_bytes = upstream.read(2 * 1024 * 1024 + 1)
                if len(body_bytes) > 2 * 1024 * 1024:
                    self._json(413, {"error": "이미지가 너무 큽니다."})
                    return
                if not body_bytes:
                    self._json(502, {"error": "이미지를 불러오지 못했습니다."})
                    return
            except (urllib.error.URLError, TimeoutError, OSError, ValueError):
                self._json(502, {"error": "이미지를 불러오지 못했습니다."})
                return
            try:
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body_bytes)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Cache-Control", "private, max-age=3600")
                self.send_header("Content-Security-Policy", "default-src 'none'")
                self.end_headers()
                self.wfile.write(body_bytes)
            except OSError:
                self.close_connection = True
            return
        if parsed.path.startswith("/api/dev/") and not self._developer_authorized():
            return
        if parsed.path == "/api/dev/workspace":
            try:
                self._json(200, devagent.get_workspace())
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if parsed.path == "/api/dev/commands":
            try:
                self._json(200, {"commands": devagent.suggested_commands()})
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if parsed.path == "/api/status":
            with KEYS_LOCK:
                configured = list(API_KEYS.keys())
            agy = _agy_status(force=False)
            if agy.get("installed") and agy.get("logged_in") and "antigravity" not in configured:
                configured.append("antigravity")
            self._json(200, {"configured": configured, "remember_api_keys": bool(APP_SETTINGS.get("remember_api_keys")), "antigravity": agy, "dev_mode_enabled": bool(DEV_MODE_ENABLED)})
            return
        if parsed.path == "/api/antigravity/status":
            agy = _agy_status(force=True)
            with KEYS_LOCK:
                configured = list(API_KEYS.keys())
            if agy.get("installed") and agy.get("logged_in") and "antigravity" not in configured:
                configured.append("antigravity")
            self._json(200, {"antigravity": agy, "configured": configured})
            return
        if parsed.path == "/api/mybox/status":
            self._json(200, {
                "connected": bool(MYBOX_TOKEN),
                "last_sync_at": MYBOX_SYNC_META.get("last_sync_at", ""),
            })
            return
        if parsed.path == "/api/cloud/status":
            self._json(200, {
                "connected": bool(AWS_SYNC_TOKEN and AWS_SYNC_STATE.get("endpoint")),
                "endpoint": AWS_SYNC_STATE.get("endpoint", ""),
                "last_sync_at": AWS_SYNC_STATE.get("last_sync_at", ""),
                "last_error": AWS_SYNC_STATE.get("last_error", ""),
            })
            return
        if parsed.path == "/api/cloud/updates":
            try:
                self._json(200, _aws_cloud_pull_changes())
            except (OSError, ValueError) as exc:
                with AWS_SYNC_LOCK:
                    AWS_SYNC_STATE["last_error"] = str(exc)[:500]
                    err_msg = AWS_SYNC_STATE["last_error"]
                    connected = bool(AWS_SYNC_TOKEN and AWS_SYNC_STATE.get("endpoint"))
                self._json(200, {"connected": connected, "changed": False, "last_error": err_msg})
            return
        if parsed.path == "/api/search/status":
            with KEYS_LOCK:
                search_configured = list(SEARCH_KEYS.keys())
            self._json(200, {
                "configured": search_configured,
                "free_enabled": True,
                "remember_api_keys": bool(APP_SETTINGS.get("remember_api_keys")),
                "usage": _load_search_usage(),
            })
            return
        if parsed.path == "/api/billing/status":
            with KEYS_LOCK:
                billing_configured = list(BILLING_KEYS.keys())
            self._json(200, {
                "configured": billing_configured,
                "usage": {provider: _local_usage(provider) for provider in PROVIDERS},
                "remember_api_keys": bool(APP_SETTINGS.get("remember_api_keys")),
            })
            return
        if parsed.path == "/api/billing":
            provider = urllib.parse.parse_qs(parsed.query).get("provider", [""])[0]
            if provider not in PROVIDERS:
                self._json(400, {"error": "제공사를 확인해 주세요."})
                return
            try:
                self._json(200, _billing_report(provider))
            except ProviderError as exc:
                self._json(400, {"error": str(exc), "provider": provider, "local_usage": _local_usage(provider)})
            except Exception:
                self._json(502, {"error": "사용량 정보를 불러오지 못했습니다. 키 권한과 제공사 응답을 확인해 주세요."})
            return
        if parsed.path == "/api/settings":
            with SETTINGS_LOCK:
                self._json(200, {"settings": APP_SETTINGS.copy()})
            return
        if parsed.path == "/api/conversations":
            with CONVERSATIONS_LOCK:
                self._json(200, {"conversations": CONVERSATIONS})
            return
        if parsed.path == "/api/models":
            provider = urllib.parse.parse_qs(parsed.query).get("provider", [""])[0]
            if provider not in PROVIDERS:
                self._json(400, {"error": "제공사를 확인해 주세요."})
                return
            try:
                self._json(200, {"models": _list_models(provider)})
            except ProviderError as exc:
                self._json(400, {"error": str(exc)})
            except Exception:
                self._json(502, {"error": "모델 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."})
            return
        if parsed.path == "/version.json":
            self._json(200, {"version": "pc-local-v29", "deployed_at": ""})
            return
        if parsed.path == "/manifest.webmanifest":
            manifest = {
                "id": "/",
                "name": "Nelta",
                "short_name": "Nelta",
                "start_url": "/",
                "scope": "/",
                "display": "standalone",
                "background_color": "#090b10",
                "theme_color": "#090b10",
                "icons": [
                    {"src": "/orbit-splash-512.png?v=nelta8", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                    {"src": "/orbit-512.png?v=nelta8", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
                ],
                "share_target": {
                    "action": "/",
                    "method": "GET",
                    "params": {"title": "share_title", "text": "share_text", "url": "share_url"},
                },
            }
            body = json.dumps(manifest, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)
            return
        icons = {
            "/orbit.ico": ("image/x-icon", "orbit.ico"),
            "/orbit-256.png": ("image/png", "orbit-256.png"),
            "/orbit-512.png": ("image/png", "orbit-512.png"),
            "/orbit-splash-512.png": ("image/png", "orbit-splash-512.png"),
            "/orbit.svg": ("image/svg+xml", "orbit.svg"),
            "/NeltaSans-Regular.woff2": ("font/woff2", "NeltaSans-Regular.woff2"),
            "/NeltaSans-Bold.woff2": ("font/woff2", "NeltaSans-Bold.woff2"),
            "/styles.css": ("text/css; charset=utf-8", "styles.css"),
            "/i18n.js": ("application/javascript; charset=utf-8", "i18n.js"),
            "/app-chat.js": ("application/javascript; charset=utf-8", "app-chat.js"),
            "/app-dev.js": ("application/javascript; charset=utf-8", "app-dev.js"),
        }
        if parsed.path in icons:
            mime, filename = icons[parsed.path]
            try:
                body = (ROOT / filename).read_bytes()
            except OSError:
                self._json(404, {"error": "아이콘 파일을 찾을 수 없습니다."})
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path in ("/", "/index.html"):
            try:
                body = (ROOT / "index.html").read_bytes()
            except OSError:
                self._json(500, {"error": "화면 파일을 읽지 못했습니다."})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)
            return
        self._json(404, {"error": "페이지를 찾을 수 없습니다."})

    def do_POST(self) -> None:
        global CONVERSATIONS
        if not self._local_write():
            return
        path = urllib.parse.urlsplit(self.path).path
        if path.startswith("/api/dev/") and not self._dev_mode_allowed():
            return
        if path == "/api/dev/unlock":
            body = self._body(MAX_BODY)
            if body is None:
                return
            password = body.get("password")
            if not isinstance(password, str) or not 1 <= len(password) <= 256:
                self._json(400, {"error": "암호를 입력해 주세요."})
                return
            token, error = _issue_dev_session(password)
            if error:
                self._json(429 if error.startswith("암호 입력 횟수") else 401, {"error": error})
                return
            self._json(200, {"token": token, "expires_in": 8 * 60 * 60})
            return
        if path.startswith("/api/dev/") and not self._developer_authorized():
            return
        body = self._body(MAX_HISTORY_BODY if path == "/api/conversations" else MAX_BODY)
        if body is None:
            return
        if path == "/api/dev/workspace":
            action = body.get("action")
            try:
                if action == "choose":
                    result = devagent.choose_workspace()
                    self._json(200, result if result is not None else {"cancelled": True})
                elif action == "set":
                    self._json(200, devagent.set_workspace(body.get("path", "")))
                else:
                    self._json(400, {"error": "작업 폴더 선택 요청을 확인해 주세요."})
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "작업 폴더 정보를 저장하지 못했습니다."})
            return
        if path == "/api/dev/gemini-prompt":
            try:
                prompt, redacted_count = devagent.build_gemini_handoff_prompt(
                    body.get("task"), body.get("files"), body.get("context", ""), body.get("plan_preview", ""), smart_context=bool(body.get("smart_context")), search_hints=body.get("search_hints")
                )
                self._json(200, {"prompt": prompt, "redacted_count": redacted_count})
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "Gemini에 전달할 프로젝트 파일을 읽지 못했습니다."})
            return
        if path == "/api/dev/meeting-context":
            try:
                mode = body.get("mode", "structured")
                if mode not in ("structured", "debate"):
                    mode = "structured"
                context, redacted_count, meta = devagent.build_meeting_context(
                    body.get("task"), body.get("files", []), body.get("context", ""), mode=mode, smart_context=bool(body.get("smart_context"))
                )
                self._json(200, {
                    "context": context,
                    "redacted_count": redacted_count,
                    "compressed": meta.get("compressed", False),
                    "original_chars": meta.get("original_chars", 0),
                    "final_chars": meta.get("final_chars", 0),
                    "compression_notes": meta.get("notes", []),
                })
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "회의에 포함할 프로젝트 파일을 읽지 못했습니다."})
            return
        if path == "/api/dev/gemini-approve":
            try:
                result = devagent.approve_plan_with_gemini(body.get("plan_id", ""), body.get("review_text", ""))
                self._json(200, result)
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if path == "/api/dev/gemini-revoke":
            try:
                result = devagent.revoke_plan_gemini_approval(body.get("plan_id", ""))
                self._json(200, result)
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if path == "/api/dev/plan":
            provider, model, effort = body.get("provider"), body.get("model"), body.get("reasoning_effort")
            if not isinstance(provider, str) or not isinstance(model, str):
                self._json(400, {"error": "제공사와 모델 ID를 확인해 주세요."})
                return
            if effort == "auto":
                effort = None
            if effort is not None and effort not in ("low", "medium", "high", "xhigh", "max"):
                self._json(400, {"error": "추론 강도 설정을 확인해 주세요."})
                return
            try:
                result = devagent.make_plan(
                    body.get("task"), body.get("files"), provider, model.strip(), effort,
                    _chat, body.get("context", ""), smart_context=bool(body.get("smart_context")),
                )
                _record_usage(provider, result.get("usage", {}))
                self._json(200, result)
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "프로젝트 파일을 읽는 중 오류가 발생했습니다."})
            except Exception:
                self._json(502, {"error": "AI 변경안을 준비하지 못했습니다. API 키와 모델 설정을 확인해 주세요."})
            return
        if path == "/api/dev/auto-loop":
            self._stream_dev_auto_loop(body)
            return
        if path == "/api/dev/apply":
            try:
                self._json(
                    200,
                    devagent.apply_plan(
                        body.get("plan_id", ""),
                        user_confirmed=bool(body.get("user_confirmed")),
                        plan_digest=str(body.get("plan_digest") or ""),
                    ),
                )
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "변경안을 프로젝트 파일에 적용하지 못했습니다."})
            return
        if path == "/api/dev/undo":
            try:
                self._json(200, devagent.undo_plan(body.get("plan_id", "")))
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "변경 내용을 되돌리지 못했습니다."})
            return
        if path == "/api/dev/run":
            try:
                result = devagent.run_command(body.get("command_id", ""), body.get("confirmed") is True)
                self._json(200, result)
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if path == "/api/dev/deploy-mobile":
            try:
                result = devagent.deploy_mobile_aws(body.get("region", ""), body.get("confirmed") is True)
                self._json(200, result)
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if path == "/api/dev/install-pc":
            try:
                result = devagent.apply_pc_install(body.get("confirmed") is True)
                self._json(200, result)
            except devagent.AgentError as exc:
                self._json(400, {"error": str(exc)})
            return
        if path == "/api/cloud/connect":
            endpoint, token = body.get("endpoint"), body.get("token")
            if not isinstance(endpoint, str) or not isinstance(token, str):
                self._json(400, {"error": "AWS 앱 주소와 개인 연결 암호를 확인해 주세요."})
                return
            endpoint = endpoint.strip().rstrip("/")
            token = token.strip()
            try:
                _assert_safe_public_https_url(endpoint, require_root_path=True)
            except ValueError as exc:
                self._json(400, {"error": "AWS 앱 주소 보안 검증 실패: " + str(exc)})
                return
            if len(token) < 32 or len(token) > 256 or any(ord(char) < 33 or ord(char) > 126 for char in token):
                self._json(400, {"error": "개인 연결 암호 형식을 확인해 주세요."})
                return
            try:
                _aws_sync_call(endpoint, token, "/api/status")
                with AWS_SYNC_LOCK:
                    AWS_SYNC_STATE["endpoint"] = endpoint
                    _save_aws_sync_token(token)
                    _save_aws_sync_state()
                result = _aws_cloud_sync()
                self._json(200, result)
            except (OSError, urllib.error.URLError) as exc:
                AWS_SYNC_STATE["last_error"] = str(exc)[:500]
                try:
                    _save_aws_sync_state()
                except OSError:
                    pass
                self._json(400, {"error": str(exc)[:500] or "AWS에 연결하지 못했습니다."})
            return
        if path == "/api/cloud/sync":
            try:
                self._json(200, _aws_cloud_sync())
            except (OSError, urllib.error.URLError) as exc:
                AWS_SYNC_STATE["last_error"] = str(exc)[:500]
                try:
                    _save_aws_sync_state()
                except OSError:
                    pass
                self._json(400, {"error": str(exc)[:500] or "AWS 동기화에 실패했습니다."})
            return
        if path == "/api/settings":
            incoming = body.get("settings")
            if not isinstance(incoming, dict):
                self._json(400, {"error": "설정 형식이 올바르지 않습니다."})
                return
            updated = APP_SETTINGS.copy()
            for key, value in incoming.items():
                if key in ("provider", "compare_provider") and value in PROVIDERS:
                    updated[key] = value
                elif key in ("reasoning_effort", "compare_reasoning_effort") and value in ("auto", "low", "medium", "high", "xhigh", "max"):
                    updated[key] = value
                elif key == "theme" and value in ("dark", "light"):
                    updated[key] = value
                elif key == "background" and value in ("space", "nebula", "snow", "aurora", "arctic", "rain", "minimal"):
                    updated[key] = value
                elif key == "sound_preset" and value in ("off", "soft", "chime", "cockpit", "marimba", "pulse", "winter", "retro"):
                    updated[key] = value
                elif key == "language" and value in ("ko", "en", "ja"):
                    updated[key] = value
                elif key in ("model", "compare_model") and isinstance(value, str) and len(value) <= 300:
                    updated[key] = value
                elif key in ("enter_to_send", "remember_api_keys") and isinstance(value, bool):
                    updated[key] = value
            try:
                with SETTINGS_LOCK:
                    APP_SETTINGS.update(updated)
                    _save_json(SETTINGS_FILE, APP_SETTINGS)
                if any(key in incoming for key in ("provider", "model", "reasoning_effort", "compare_provider", "compare_model", "compare_reasoning_effort", "theme", "background", "sound_preset", "language", "enter_to_send")):
                    now_settings = datetime.now(timezone.utc).isoformat()
                    with MYBOX_LOCK:
                        MYBOX_SYNC_META["settings_updated_at"] = now_settings
                        _save_mybox_meta()
                    with AWS_SYNC_LOCK:
                        AWS_SYNC_STATE["settings_updated_at"] = now_settings
                        _save_aws_sync_state()
                if not APP_SETTINGS.get("remember_api_keys"):
                    KEYS_FILE.unlink(missing_ok=True)
                else:
                    _save_keys()
            except OSError:
                self._json(500, {"error": "설정을 저장하지 못했습니다. 앱 데이터 폴더의 쓰기 권한을 확인해 주세요."})
                return
            try:
                _aws_cloud_push_settings(APP_SETTINGS.copy())
            except OSError as exc:
                AWS_SYNC_STATE["last_error"] = str(exc)[:500]
                try:
                    _save_aws_sync_state()
                except OSError:
                    pass
            self._json(200, {"ok": True, "settings": APP_SETTINGS.copy()})
            return
        if path == "/api/conversations":
            try:
                conversations = _validate_conversations(body.get("conversations"))
                with MYBOX_LOCK:
                    with CONVERSATIONS_LOCK:
                        now = datetime.now(timezone.utc).isoformat()
                        incoming_ids = {item["id"] for item in conversations}
                        tombstones = MYBOX_SYNC_META.setdefault("tombstones", {})
                        for item in CONVERSATIONS:
                            if item["id"] not in incoming_ids:
                                tombstones[item["id"]] = now
                        for item in conversations:
                            tomb = tombstones.get(item["id"])
                            if tomb and _time_value(item.get("updatedAt") or item.get("createdAt")) > _time_value(tomb):
                                tombstones.pop(item["id"], None)
                        _save_mybox_meta()
                        _save_json(CONVERSATIONS_FILE, conversations)
                        CONVERSATIONS = conversations
                try:
                    _aws_cloud_push_conversations(conversations, body.get("known_ids"))
                except OSError as exc:
                    AWS_SYNC_STATE["last_error"] = str(exc)[:500]
                    try:
                        _save_aws_sync_state()
                    except OSError:
                        pass
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return
            except OSError:
                self._json(500, {"error": "대화 기록을 저장하지 못했습니다. 디스크 공간과 앱 데이터 폴더를 확인해 주세요."})
                return
            self._json(200, {"ok": True})
            return
        if path == "/api/mybox/connect":
            token = body.get("token")
            if not isinstance(token, str):
                self._json(400, {"error": "MYBOX 개인 액세스 토큰을 확인해 주세요."})
                return
            token = token.strip()
            if not token.startswith("mbx_pat_") or len(token) > 4096 or any(ord(char) < 32 for char in token):
                self._json(400, {"error": "MYBOX 개인 액세스 토큰 형식이 올바르지 않습니다."})
                return
            try:
                _mybox_request(token, "GET", "/drive/storage", timeout=30)
                _save_mybox_token(token)
                result = _mybox_sync(token)
                self._json(200, result)
            except MyBoxError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "MYBOX 토큰을 Windows 암호화 저장소에 저장하지 못했습니다."})
            return
        if path == "/api/mybox/sync":
            try:
                self._json(200, _mybox_sync())
            except MyBoxError as exc:
                self._json(400, {"error": str(exc)})
            except OSError:
                self._json(500, {"error": "동기화 데이터를 이 PC에 저장하지 못했습니다."})
            return
        if path == "/api/keys":
            provider, key = body.get("provider"), body.get("key")
            if provider == "antigravity":
                self._json(400, {"error": "Google Antigravity는 API 키 대신 PC의 ‘agy login’ 계정 인증을 사용합니다."})
                return
            if provider not in PROVIDERS or not isinstance(key, str):
                self._json(400, {"error": "제공사와 API 키를 확인해 주세요."})
                return
            key = key.strip()
            if not key or len(key) > 4096 or any(ord(char) < 32 for char in key):
                self._json(400, {"error": "API 키를 확인해 주세요."})
                return
            with KEYS_LOCK:
                previous = API_KEYS.get(provider)
                API_KEYS[provider] = key
            try:
                _save_keys()
            except OSError:
                with KEYS_LOCK:
                    if previous is None:
                        API_KEYS.pop(provider, None)
                    else:
                        API_KEYS[provider] = previous
                self._json(500, {"error": "키를 Windows 암호화 저장소에 보관하지 못했습니다. 설정에서 ‘API 키 기억하기’를 끄고 다시 시도해 주세요."})
                return
            self._json(200, {"ok": True})
            return
        if path == "/api/search":
            query = body.get("query")
            if not isinstance(query, str) or not query.strip():
                self._json(400, {"error": "검색할 질문을 입력해 주세요."})
                return
            with KEYS_LOCK:
                tavily_key = SEARCH_KEYS.get("tavily", "")
                brave_key = SEARCH_KEYS.get("brave", "")
            brave_cap = websearch.normalize_brave_cap(body.get("brave_cap"))
            current_usage = _load_search_usage()
            try:
                result = _search_web_with_naver_keys(
                    query,
                    tavily_key=tavily_key,
                    brave_key=brave_key,
                    brave_used=int(current_usage.get("brave", 0)),
                    brave_cap=brave_cap,
                )
                result["usage"] = _record_search_usage(str(result.get("engine_id") or "free"))
                self._json(200, result)
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
            except Exception:
                self._json(502, {"error": "웹 검색 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."})
            return
        if path == "/api/search/keys":
            provider, key = body.get("provider"), body.get("key")
            if provider not in SEARCH_PROVIDERS or not isinstance(key, str):
                self._json(400, {"error": "검색 제공사와 API 키를 확인해 주세요."})
                return
            key = key.strip()
            if not key or len(key) > 4096 or any(ord(char) < 32 for char in key):
                self._json(400, {"error": "검색 API 키를 확인해 주세요."})
                return
            with KEYS_LOCK:
                previous = SEARCH_KEYS.get(provider)
                SEARCH_KEYS[provider] = key
            try:
                _save_keys()
            except OSError:
                with KEYS_LOCK:
                    if previous is None:
                        SEARCH_KEYS.pop(provider, None)
                    else:
                        SEARCH_KEYS[provider] = previous
                self._json(500, {"error": "검색 키를 Windows 암호화 저장소에 보관하지 못했습니다."})
                return
            self._json(200, {"ok": True})
            return
        if path == "/api/billing/keys":
            provider, key = body.get("provider"), body.get("key")
            if provider not in BILLING_PROVIDERS or not isinstance(key, str):
                self._json(400, {"error": "조회할 제공사와 관리 키를 확인해 주세요."})
                return
            key = key.strip()
            if not key or len(key) > 4096 or any(ord(char) < 32 for char in key):
                self._json(400, {"error": "관리 키를 확인해 주세요."})
                return
            with KEYS_LOCK:
                previous = BILLING_KEYS.get(provider)
                BILLING_KEYS[provider] = key
            try:
                _save_keys()
            except OSError:
                with KEYS_LOCK:
                    if previous is None:
                        BILLING_KEYS.pop(provider, None)
                    else:
                        BILLING_KEYS[provider] = previous
                self._json(500, {"error": "키를 Windows 암호화 저장소에 보관하지 못했습니다. 설정에서 ‘API 키 기억하기’를 켜거나 저장을 끄고 다시 시도해 주세요."})
                return
            self._json(200, {"ok": True})
            return
        if path == "/api/image/generate":
            prompt_text = body.get("prompt")
            engine = body.get("engine", "auto")
            aspect = body.get("aspect", "1:1")
            style = body.get("style", "none")
            with KEYS_LOCK:
                img_keys = {
                    "google": API_KEYS.get("google", ""),
                    "openrouter": API_KEYS.get("openrouter", ""),
                    "openai": API_KEYS.get("openai", ""),
                }
            try:
                result = imagegen.generate_image(
                    prompt_text,
                    engine=engine,
                    aspect=aspect,
                    style=style,
                    keys=img_keys,
                )
                self._json(200, result)
            except imagegen.ImageGenError as exc:
                self._json(exc.status, {"error": str(exc)})
            except Exception:
                self._json(502, {"error": "이미지 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."})
            return
        if path == "/api/chat":
            provider, model = body.get("provider"), body.get("model")
            if provider not in PROVIDERS or not isinstance(model, str):
                self._json(400, {"error": "제공사와 모델 ID를 확인해 주세요."})
                return
            reasoning_effort = body.get("reasoning_effort") if provider in ("openrouter", "openai", "meta", "antigravity") else None
            if reasoning_effort is not None and reasoning_effort not in (
                "low", "medium", "high", "xhigh", "max"
            ):
                self._json(400, {"error": "추론 강도 설정을 확인해 주세요."})
                return
            try:
                messages = _validate_messages(body.get("messages"))
                if "text/event-stream" in self.headers.get("Accept", ""):
                    self._stream_chat(provider, model, messages, reasoning_effort)
                    return
                result = _chat(provider, model.strip(), messages, reasoning_effort)
                _record_usage(provider, result.get("usage", {}))
                self._json(200, result)
            except ProviderError as exc:
                self._json(400, {"error": str(exc)})
            except Exception:
                self._json(502, {"error": "응답을 처리하지 못했습니다. 설정과 모델 ID를 확인해 주세요."})
            return
        self._json(404, {"error": "요청을 찾을 수 없습니다."})

    def do_PUT(self) -> None:
        if not self._local_write():
            return
        self._json(405, {"error": "허용되지 않는 HTTP 메서드입니다."})

    def do_DELETE(self) -> None:
        if not self._local_write():
            return
        path = urllib.parse.urlsplit(self.path).path
        if path.startswith("/api/dev/") and not self._dev_mode_allowed():
            return
        if path == "/api/mybox/disconnect":
            try:
                _save_mybox_token("")
            except OSError:
                self._json(500, {"error": "MYBOX 연결 정보를 삭제하지 못했습니다."})
                return
            self._json(200, {"ok": True})
            return
        if path == "/api/cloud/disconnect":
            try:
                with AWS_SYNC_LOCK:
                    _save_aws_sync_token("")
                    AWS_SYNC_STATE.update({"endpoint": "", "last_sync_at": "", "last_error": "", "known_ids": []})
                    _save_aws_sync_state()
            except OSError:
                self._json(500, {"error": "AWS 연결 정보를 삭제하지 못했습니다."})
                return
            self._json(200, {"ok": True})
            return
        search_prefix = "/api/search/keys/"
        if path.startswith(search_prefix):
            provider = path[len(search_prefix):]
            if provider not in SEARCH_PROVIDERS:
                self._json(404, {"error": "검색 제공사를 찾을 수 없습니다."})
                return
            with KEYS_LOCK:
                SEARCH_KEYS.pop(provider, None)
            try:
                _save_keys()
            except OSError:
                self._json(500, {"error": "검색 키를 저장소에서 삭제하지 못했습니다."})
                return
            self._json(200, {"ok": True})
            return
        billing_prefix = "/api/billing/keys/"
        if path.startswith(billing_prefix):
            provider = path[len(billing_prefix):]
            if provider not in BILLING_PROVIDERS:
                self._json(404, {"error": "제공사를 찾을 수 없습니다."})
                return
            with KEYS_LOCK:
                BILLING_KEYS.pop(provider, None)
            try:
                _save_keys()
            except OSError:
                self._json(500, {"error": "조회용 키를 저장소에서 삭제하지 못했습니다."})
                return
            self._json(200, {"ok": True})
            return
        prefix = "/api/keys/"
        provider = path[len(prefix):] if path.startswith(prefix) else ""
        if provider not in PROVIDERS:
            self._json(404, {"error": "제공사를 찾을 수 없습니다."})
            return
        with KEYS_LOCK:
            API_KEYS.pop(provider, None)
        try:
            _save_keys()
        except OSError:
            self._json(500, {"error": "키를 저장소에서 삭제하지 못했습니다."})
            return
        self._json(200, {"ok": True})


def _apply_native_window_icon(browser_pid: int) -> None:
    if os.name != "nt":
        return
    ico_path = ROOT / "nelta-icon.ico"
    if not ico_path.is_file():
        ico_path = ROOT / "nelta.ico"
    if not ico_path.is_file():
        ico_path = ROOT / "orbit.ico"
    if not ico_path.is_file():
        return
    try:
        user32 = ctypes.windll.user32
        user32.LoadImageW.restype = ctypes.c_void_p
        user32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        user32.SendMessageW.restype = ctypes.c_ssize_t
        user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
        user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
        user32.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
        user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
        user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        get_dpi = getattr(user32, "GetDpiForWindow", None)
        if get_dpi is not None:
            get_dpi.argtypes = [ctypes.c_void_p]
            get_dpi.restype = ctypes.c_uint
        enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        loaded: dict[int, int] = {}

        def _hicon(px: int) -> int:
            if px not in loaded:
                h = user32.LoadImageW(None, str(ico_path), 1, px, px, 0x0010)
                loaded[px] = int(h or 0)
            return loaded[px]

        def _find_targets() -> list[int]:
            found: list[int] = []
            buf_title = ctypes.create_unicode_buffer(256)
            buf_cls = ctypes.create_unicode_buffer(128)
            pid = ctypes.c_ulong(0)

            def _cb(hwnd: int, _lp: int) -> bool:
                if not user32.IsWindowVisible(hwnd):
                    return True
                user32.GetClassNameW(hwnd, buf_cls, 128)
                if buf_cls.value != "Chrome_WidgetWin_1":
                    return True
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                user32.GetWindowTextW(hwnd, buf_title, 256)
                if pid.value == browser_pid or buf_title.value == "Nelta":
                    found.append(hwnd)
                return True

            user32.EnumWindows(enum_proc(_cb), 0)
            return found

        for delay in (0.7, 1.0, 1.5, 2.5, 4.0):
            time.sleep(delay)
            for hwnd in _find_targets():
                dpi = int(get_dpi(hwnd)) if get_dpi is not None else 96
                if dpi < 96:
                    dpi = 96
                big_px = max(32, int(round(32 * dpi / 96.0)))
                small_px = max(16, int(round(16 * dpi / 96.0)))
                hb = _hicon(big_px)
                hs = _hicon(small_px)
                if hb:
                    user32.SendMessageW(hwnd, 0x0080, 1, hb)
                if hs:
                    user32.SendMessageW(hwnd, 0x0080, 0, hs)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> None:
    global DEV_MODE_ENABLED, _EPHEMERAL_DEV_PASSWORD
    parser = argparse.ArgumentParser(description="Nelta local AI workbench server (127.0.0.1 only).")
    parser.add_argument("--dev-mode", action="store_true", help="Enable Developer Mode API routes (/api/dev/*). Disabled by default.")
    parser.add_argument("--port", type=int, default=0, help="Local TCP port to bind on 127.0.0.1 (default: ephemeral port).")
    parser.add_argument("--no-browser", action="store_true", help="Start local server without launching a browser window.")
    args = parser.parse_args(argv)
    DEV_MODE_ENABLED = bool(args.dev_mode)
    if DEV_MODE_ENABLED and _load_dev_password_verifier() is None:
        _EPHEMERAL_DEV_PASSWORD = secrets.token_urlsafe(9)
    port = args.port if 0 <= args.port <= 65535 else 0
    server = ThreadingHTTPServer((HOST, port), Handler)
    server.daemon_threads = True
    server_thread = None
    url = "http://" + HOST + ":" + str(server.server_port)
    print("Nelta is running at " + url)
    if DEV_MODE_ENABLED:
        print("Developer Mode: ENABLED (--dev-mode)")
        if _EPHEMERAL_DEV_PASSWORD:
            print("One-time Dev Mode passphrase (this session): " + _EPHEMERAL_DEV_PASSWORD)
    else:
        print("Developer Mode: DISABLED (run with `python server.py --dev-mode` to opt in)")
    if args.no_browser:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            with KEYS_LOCK:
                API_KEYS.clear()
                BILLING_KEYS.clear()
                SEARCH_KEYS.clear()
            server.server_close()
        return
    print("Nelta desktop window is opening. Close the window to stop the app.")
    try:
        edge = shutil.which("msedge")
        if not edge:
            for candidate in (
                Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
                Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            ):
                if candidate.is_file():
                    edge = str(candidate)
                    break
        if edge:
            profile = APP_DATA / "EdgeProfile"
            profile.mkdir(parents=True, exist_ok=True)
            server_thread = threading.Thread(target=server.serve_forever, daemon=True)
            server_thread.start()
            console = 0
            if os.name == "nt":
                try:
                    console = ctypes.windll.kernel32.GetConsoleWindow()
                    if console:
                        ctypes.windll.user32.ShowWindow(console, 0)
                except Exception:
                    pass
            try:
                browser = subprocess.Popen([edge, "--app=" + url, "--no-first-run", "--no-default-browser-check", "--disable-background-mode", "--user-data-dir=" + str(profile)])
                if os.name == "nt":
                    threading.Thread(target=_apply_native_window_icon, args=(browser.pid,), daemon=True).start()
                browser.wait()
                server.shutdown()
            except OSError:
                if console:
                    ctypes.windll.user32.ShowWindow(console, 5)
                print("Microsoft Edge app window could not be opened. Opening the local app in your browser instead: " + url)
                webbrowser.open(url, new=1)
                server_thread.join()
        else:
            print("Microsoft Edge was not found. Opening the local app in your browser: " + url)
            webbrowser.open(url, new=1)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if server_thread and server_thread.is_alive():
            server.shutdown()
        with KEYS_LOCK:
            API_KEYS.clear()
            BILLING_KEYS.clear()
            SEARCH_KEYS.clear()
        server.server_close()


if __name__ == "__main__":
    main()
