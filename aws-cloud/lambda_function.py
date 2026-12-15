from __future__ import annotations

import base64
import gzip
import hashlib
import hmac
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import boto3
import imagegen
import websearch
from boto3.dynamodb.conditions import Key


TABLE_NAME = os.environ["TABLE_NAME"]
SYNC_SECRET = os.environ["SYNC_SECRET"]
_SYNC_SECRETS = [secret.strip() for secret in SYNC_SECRET.split(",") if secret.strip()]
MAX_REQUEST_BYTES = 5_400_000
MAX_RESPONSE_BYTES = 5_500_000
MAX_CONVERSATIONS = 500
MAX_ITEM_BYTES = 350_000
PROVIDERS = {
    "openrouter": {"models": "https://openrouter.ai/api/v1/models", "chat": "https://openrouter.ai/api/v1/chat/completions"},
    "openai": {"models": "https://api.openai.com/v1/models", "chat": "https://api.openai.com/v1/chat/completions"},
    "anthropic": {"models": "https://api.anthropic.com/v1/models", "chat": "https://api.anthropic.com/v1/messages"},
    "google": {"models": "https://generativelanguage.googleapis.com/v1beta/models", "chat": "https://generativelanguage.googleapis.com/v1beta/models/"},
    "meta": {"models": "https://api.meta.ai/v1/models", "chat": "https://api.meta.ai/v1/chat/completions"},
}
BILLING_PROVIDERS = ("openrouter", "openai", "anthropic")
table = boto3.resource("dynamodb").Table(TABLE_NAME)


class OrbitError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _json_default(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    raise TypeError


def _response(status: int, value, content_type="application/json; charset=utf-8", cache="no-store"):
    if isinstance(value, bytes):
        body = value
    elif content_type.startswith("application/json") or content_type.startswith("application/manifest"):
        body = json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=_json_default).encode("utf-8")
    else:
        body = value.encode("utf-8") if isinstance(value, str) else value
    headers = {
        "content-type": content_type,
        "cache-control": cache,
        "strict-transport-security": "max-age=31536000; includeSubDomains",
        "x-content-type-options": "nosniff",
        "referrer-policy": "no-referrer",
        "x-frame-options": "DENY",
        "cross-origin-opener-policy": "same-origin",
        "cross-origin-resource-policy": "same-origin",
        "permissions-policy": "camera=(self), microphone=(self), geolocation=(), payment=(), usb=()",
        "content-security-policy": "default-src 'self'; connect-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' data: https://fonts.gstatic.com; script-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    }
    if isinstance(body, bytes) and content_type.startswith(("image/", "font/")):
        return {"statusCode": status, "headers": headers, "body": base64.b64encode(body).decode("ascii"), "isBase64Encoded": True}
    return {"statusCode": status, "headers": headers, "body": body.decode("utf-8") if isinstance(body, bytes) else body, "isBase64Encoded": False}


def _read_body(event):
    raw = event.get("body") or ""
    try:
        data = base64.b64decode(raw) if event.get("isBase64Encoded") else raw.encode("utf-8")
    except Exception:
        raise OrbitError("요청 형식이 올바르지 않습니다.") from None
    if len(data) > MAX_REQUEST_BYTES:
        raise OrbitError("요청이 너무 큽니다. 오래된 대화를 내보내고 정리해 주세요.", 413)
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise OrbitError("요청 형식이 올바르지 않습니다.") from None
    if not isinstance(value, dict):
        raise OrbitError("요청 형식이 올바르지 않습니다.")
    return value


_AUTH_FAILURES: dict[str, list[float]] = {}
_AUTH_LOCK = threading.Lock()


def _owner_id(headers, source_ip: str = ""):
    ip_key = str(source_ip or "unknown")[:64]
    now = time.monotonic()
    with _AUTH_LOCK:
        if len(_AUTH_FAILURES) > 512:
            for k in list(_AUTH_FAILURES.keys()):
                recent = [s for s in _AUTH_FAILURES[k] if now - s < 60.0]
                if recent:
                    _AUTH_FAILURES[k] = recent
                else:
                    _AUTH_FAILURES.pop(k, None)
        bucket = [stamp for stamp in _AUTH_FAILURES.get(ip_key, []) if now - stamp < 60.0]
        if bucket:
            _AUTH_FAILURES[ip_key] = bucket
        else:
            _AUTH_FAILURES.pop(ip_key, None)
        if len(bucket) >= 15:
            raise OrbitError("연결 암호 입력 시도가 너무 많습니다. 잠시 후 다시 시도해 주세요.", 429)
    authorization = headers.get("authorization", "")
    supplied = authorization[7:].strip() if authorization.lower().startswith("bearer ") else ""
    supplied_digest = hashlib.sha256(supplied.encode("utf-8")).digest() if supplied else b""
    matched = ""
    for secret in _SYNC_SECRETS:
        expected_digest = hashlib.sha256(secret.encode("utf-8")).digest()
        if supplied and hmac.compare_digest(supplied_digest, expected_digest):
            matched = secret
            break
    if not matched:
        with _AUTH_LOCK:
            bucket = [stamp for stamp in _AUTH_FAILURES.get(ip_key, []) if now - stamp < 60.0]
            bucket.append(now)
            _AUTH_FAILURES[ip_key] = bucket
            fail_count = len(bucket)
        time.sleep(min(0.8, 0.15 * fail_count))
        raise OrbitError("클라우드 연결 암호가 올바르지 않습니다. 설정에서 다시 연결해 주세요.", 401)
    with _AUTH_LOCK:
        _AUTH_FAILURES.pop(ip_key, None)
    return hashlib.sha256(matched.encode("utf-8")).hexdigest()


def _query_all(owner: str, prefix: str):
    items, start = [], None
    while True:
        args = {"KeyConditionExpression": Key("PK").eq(owner) & Key("SK").begins_with(prefix), "ConsistentRead": True}
        if start:
            args["ExclusiveStartKey"] = start
        result = table.query(**args)
        items.extend(result.get("Items", []))
        start = result.get("LastEvaluatedKey")
        if not start:
            return items


def _settings_get(owner: str):
    result = table.get_item(Key={"PK": owner, "SK": "SETTINGS"}, ConsistentRead=True)
    item = result.get("Item", {})
    settings = item.get("settings", {})
    if not isinstance(settings, dict):
        settings = {}
    return {"settings": settings, "updated_at": item.get("updated_at", "")}


def _sync_state_get(owner: str):
    result = table.get_item(Key={"PK": owner, "SK": "SYNC_STATE"}, ConsistentRead=True)
    item = result.get("Item", {})
    revision = item.get("revision", 0)
    if not isinstance(revision, (int, Decimal)) or isinstance(revision, bool):
        revision = 0
    return {"revision": int(revision), "updated_at": item.get("updated_at", "")}


def _sync_state_touch(owner: str):
    now = datetime.now(timezone.utc).isoformat()
    result = table.update_item(
        Key={"PK": owner, "SK": "SYNC_STATE"},
        UpdateExpression="SET updated_at = :now ADD revision :one",
        ExpressionAttributeValues={":now": now, ":one": 1},
        ReturnValues="ALL_NEW",
    )
    item = result.get("Attributes", {})
    revision = item.get("revision", 0)
    if not isinstance(revision, (int, Decimal)) or isinstance(revision, bool):
        revision = 0
    return {"revision": int(revision), "updated_at": item.get("updated_at", now)}


def _settings_clean(value):
    if not isinstance(value, dict):
        raise OrbitError("설정 형식이 올바르지 않습니다.")
    allowed = {}
    for key in ("provider", "compare_provider"):
        if value.get(key) in PROVIDERS:
            allowed[key] = value[key]
    for key in ("reasoning_effort", "compare_reasoning_effort"):
        if value.get(key) in ("auto", "low", "medium", "high", "xhigh", "max"):
            allowed[key] = value[key]
    for key in ("model", "compare_model"):
        item = value.get(key)
        if isinstance(item, str) and len(item) <= 300:
            allowed[key] = item
    if value.get("theme") in ("dark", "light"):
        allowed["theme"] = value["theme"]
    if value.get("background") in ("space", "nebula", "snow", "aurora", "arctic", "rain", "minimal"):
        allowed["background"] = value["background"]
    if value.get("sound_preset") in ("off", "soft", "chime", "cockpit", "marimba", "pulse", "winter", "retro"):
        allowed["sound_preset"] = value["sound_preset"]
    if value.get("language") in ("ko", "en", "ja"):
        allowed["language"] = value["language"]
    if isinstance(value.get("enter_to_send"), bool):
        allowed["enter_to_send"] = value["enter_to_send"]
    # API-key persistence is device-local and is deliberately never synchronized.
    return allowed


def _time_value(value):
    if not isinstance(value, str) or not value:
        return 0.0
    try:
        text = value[:-1] + "+00:00" if value.endswith("Z") else value
        return datetime.fromisoformat(text).timestamp()
    except (ValueError, OverflowError):
        return 0.0


def _conversation_clean(value):
    if not isinstance(value, list) or len(value) > MAX_CONVERSATIONS:
        raise OrbitError("대화는 최대 500개까지 동기화할 수 있습니다.")
    clean = []
    for conv in value:
        if not isinstance(conv, dict):
            raise OrbitError("대화 기록 형식이 올바르지 않습니다.")
        cid, title = conv.get("id"), conv.get("title", "")
        if not isinstance(cid, str) or not cid or len(cid) > 80 or not isinstance(title, str) or len(title) > 160:
            raise OrbitError("대화 ID 또는 제목을 확인해 주세요.")
        messages, entries = conv.get("messages", []), conv.get("entries", [])
        if not isinstance(messages, list) or len(messages) > 1000 or not isinstance(entries, list) or len(entries) > 1000:
            raise OrbitError("대화 기록이 너무 깁니다.")
        safe_messages = []
        for message in messages:
            if not isinstance(message, dict) or message.get("role") not in ("user", "assistant") or not isinstance(message.get("content"), str) or len(message["content"]) > 200_000:
                raise OrbitError("대화 메시지를 확인해 주세요.")
            safe_messages.append({"role": message["role"], "content": message["content"]})
        safe_entries = []
        for entry in entries:
            if not isinstance(entry, dict) or entry.get("role") not in ("user", "assistant") or not isinstance(entry.get("text"), str) or len(entry["text"]) > 200_000:
                raise OrbitError("화면 기록 메시지를 확인해 주세요.")
            safe = {"role": entry["role"], "text": entry["text"]}
            for name in ("displayName", "avatarLabel"):
                if isinstance(entry.get(name), str):
                    safe[name] = entry[name][:300]
            usage = entry.get("usage")
            if isinstance(usage, dict):
                safe["usage"] = {name: number for name, number in usage.items() if name in ("input", "output", "total", "cost") and isinstance(number, (int, float)) and not isinstance(number, bool)}
            action = entry.get("action")
            if isinstance(action, dict):
                config = action.get("primaryConfig")
                length = action.get("historyLength")
                if isinstance(config, dict) and config.get("provider") in PROVIDERS and isinstance(config.get("model"), str) and isinstance(length, int) and 0 <= length <= len(safe_messages):
                    clean_config = {"provider": config["provider"], "model": config["model"][:300]}
                    if config.get("reasoning_effort") in ("low", "medium", "high", "xhigh", "max"):
                        clean_config["reasoning_effort"] = config["reasoning_effort"]
                    safe["action"] = {"primaryConfig": clean_config, "historyLength": length, "reviewed": bool(action.get("reviewed"))}
            sources = entry.get("sources")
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
                    safe['sources'] = safe_sources
            images = entry.get('images')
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
                    safe['images'] = safe_images
            gen_images = entry.get("generatedImages")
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
                    safe["generatedImages"] = safe_gen
            safe_entries.append(safe)
        config = conv.get("config", {})
        if not isinstance(config, dict):
            raise OrbitError("대화 기록 형식이 올바르지 않습니다.")
        safe_config = {}
        for name in ("provider", "compare_provider"):
            if config.get(name) in PROVIDERS:
                safe_config[name] = config[name]
        for name in ("model", "compare_model"):
            if isinstance(config.get(name), str):
                safe_config[name] = config[name][:300]
        for name in ("reasoning_effort", "compare_reasoning_effort"):
            if config.get(name) in ("auto", "low", "medium", "high", "xhigh", "max"):
                safe_config[name] = config[name]
        obj = {"id": cid, "title": title, "createdAt": str(conv.get("createdAt", ""))[:40], "updatedAt": str(conv.get("updatedAt", conv.get("createdAt", "")))[:40], "config": safe_config, "messages": safe_messages, "entries": safe_entries}
        clean.append(obj)
    return clean


def _decode_conversation(item):
    try:
        raw = gzip.decompress(base64.b64decode(item["data"]))
        return json.loads(raw.decode("utf-8"))
    except Exception:
        raise OrbitError("클라우드 대화 데이터를 읽지 못했습니다.", 500) from None


def _conversations_get(owner: str):
    rows = _query_all(owner, "C#")
    convs = [_decode_conversation(item) for item in rows]
    convs.sort(key=lambda item: _time_value(item.get("updatedAt")), reverse=True)
    tombstone_rows = _query_all(owner, "D#")
    deleted = {item["SK"][2:]: item.get("deleted_at", "") for item in tombstone_rows if isinstance(item.get("SK"), str) and item["SK"].startswith("D#")}
    result = {"conversations": convs, "deleted": deleted}
    if len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > MAX_RESPONSE_BYTES:
        raise OrbitError("대화 데이터가 한 번에 내려받기에는 너무 큽니다. 오래된 대화를 내보낸 뒤 정리해 주세요.", 413)
    return result


def _conversations_save(owner: str, body):
    incoming = _conversation_clean(body.get("conversations"))
    known = body.get("known_ids", [])
    if not isinstance(known, list) or len(known) > MAX_CONVERSATIONS or any(not isinstance(x, str) or len(x) > 80 for x in known):
        raise OrbitError("동기화 기준 목록을 확인해 주세요.")
    known_ids = set(known)
    incoming_ids = {c["id"] for c in incoming}
    existing_rows = _query_all(owner, "C#")
    tombstone_rows = _query_all(owner, "D#")
    existing = {item["SK"][2:]: item for item in existing_rows}
    tombstones = {item["SK"][2:]: item.get("deleted_at", "") for item in tombstone_rows}
    now = datetime.now(timezone.utc).isoformat()
    now_ts = time.time()
    prepared_puts = []
    for conv in incoming:
        cid = conv["id"]
        updated = str(conv.get("updatedAt") or conv.get("createdAt") or now)
        deleted_at = tombstones.get(cid, "")
        if deleted_at and _time_value(updated) <= _time_value(deleted_at):
            continue
        old = existing.get(cid)
        if old and _time_value(str(old.get("updated_at", ""))) >= _time_value(updated):
            continue
        raw = json.dumps(conv, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        compressed = gzip.compress(raw, compresslevel=6, mtime=0)
        encoded = base64.b64encode(compressed).decode("ascii")
        if len(encoded.encode("ascii")) > MAX_ITEM_BYTES:
            raise OrbitError("‘" + conv["title"][:60] + "’ 대화 한 개가 너무 커서 클라우드에 저장할 수 없습니다. 내보낸 뒤 기록을 줄여 주세요.", 413)
        prepared_puts.append((cid, updated, encoded, bool(deleted_at)))

    changed = False
    with table.batch_writer(overwrite_by_pkeys=["PK", "SK"]) as batch:
        for cid in known_ids - incoming_ids:
            if cid in existing or cid not in tombstones:
                batch.delete_item(Key={"PK": owner, "SK": "C#" + cid})
                batch.put_item(Item={"PK": owner, "SK": "D#" + cid, "deleted_at": now})
                changed = True
        for cid, updated, encoded, had_tombstone in prepared_puts:
            batch.put_item(Item={"PK": owner, "SK": "C#" + cid, "updated_at": updated, "data": encoded})
            if had_tombstone:
                batch.delete_item(Key={"PK": owner, "SK": "D#" + cid})
            changed = True
        if len(tombstones) > MAX_CONVERSATIONS:
            cutoff = now_ts - 90 * 86400
            for cid, deleted_at in tombstones.items():
                if cid not in incoming_ids and _time_value(deleted_at) and _time_value(deleted_at) < cutoff:
                    batch.delete_item(Key={"PK": owner, "SK": "D#" + cid})
    sync_state = _sync_state_touch(owner) if changed else _sync_state_get(owner)
    return {"ok": True, "saved": len(incoming), "synced_at": now, "sync_revision": sync_state["revision"]}


def _headers(provider: str, key: str):
    result = {"Accept": "application/json", "User-Agent": "OrbitAIStudio/1.0"}
    if provider in ("openrouter", "openai", "meta"):
        result["Authorization"] = "Bearer " + key
    elif provider == "anthropic":
        result.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    return result


_SECRET_LEAK_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,}|tvly-[A-Za-z0-9_-]{12,}|BSA[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,}|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{16,})"
)


def _redact_error_secrets(message: str, key: str = "") -> str:
    text = str(message or "")
    if key:
        text = text.replace(key, "[키 숨김]")
    return _SECRET_LEAK_RE.sub("[키 숨김]", text)[:1200]


def _provider_request(url: str, provider: str, key: str, payload=None, timeout=120, extra_headers=None):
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
            value = json.loads(exc.read(256 * 1024).decode("utf-8", errors="replace"))
            error = value.get("error", {})
            message = error.get("message", "") if isinstance(error, dict) else str(error)
        except Exception:
            message = ""
        message = str(message or "제공사에서 요청을 거부했습니다. API 키, 모델 이름, 사용량 한도를 확인해 주세요.")
        raise OrbitError(_redact_error_secrets(message, key), 400) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise OrbitError("제공사에 연결하지 못했습니다. 네트워크 연결을 확인해 주세요.", 502) from None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise OrbitError("제공사 응답을 읽지 못했습니다.", 502) from None


def _provider_key(headers):
    key = headers.get("x-orbit-provider-key", "").strip()
    if not key or len(key) > 4096 or any(ord(c) < 32 for c in key):
        raise OrbitError("먼저 이 기기에서 제공사의 API 키를 등록해 주세요.")
    return key


_SERVER_KEY_ENVS = {
    "google": "ORBIT_GOOGLE_KEY",
    "openrouter": "ORBIT_OPENROUTER_KEY",
    "openai": "ORBIT_OPENAI_KEY",
    "anthropic": "ORBIT_ANTHROPIC_KEY",
    "tavily": "ORBIT_TAVILY_KEY",
    "brave": "ORBIT_BRAVE_KEY",
    "naver_id": "ORBIT_NAVER_ID_KEY",
    "naver_secret": "ORBIT_NAVER_SECRET_KEY",
}


def _daily_chat_limit():
    raw = os.environ.get("ORBIT_DAILY_CHAT_LIMIT", "200").strip()
    try:
        value = int(raw) if raw else 200
    except ValueError:
        value = 200
    return max(0, value)


def _get_server_api_key(provider):
    if not SYNC_SECRET or not isinstance(provider, str):
        return ""
    env_name = _SERVER_KEY_ENVS.get(provider)
    if not env_name:
        return ""
    return os.environ.get(env_name, "").strip()


def _list_server_configured_providers():
    llm = [name for name in ("google", "openrouter", "openai", "anthropic") if _get_server_api_key(name)]
    search = []
    if _get_server_api_key("tavily"):
        search.append("tavily")
    if _get_server_api_key("brave"):
        search.append("brave")
    if _get_server_api_key("naver_id") and _get_server_api_key("naver_secret"):
        search.append("naver")
    return {"llm": llm, "search": search}


def _consume_daily_server_chat(owner):
    limit = _daily_chat_limit()
    if limit <= 0:
        raise OrbitError("오늘의 가족 통합 키 사용 한도에 도달했습니다.", 429)
    day = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    key = {"PK": owner, "SK": "U#serverchat#" + day}
    result = table.update_item(
        Key=key,
        UpdateExpression="ADD #count :one",
        ExpressionAttributeNames={"#count": "count"},
        ExpressionAttributeValues={":one": 1},
        ReturnValues="ALL_NEW",
    )
    item = result.get("Attributes", {}) if isinstance(result, dict) else {}
    try:
        count = int(item.get("count", 0))
    except (TypeError, ValueError):
        count = 0
    if count > limit:
        try:
            table.update_item(Key=key, UpdateExpression="ADD #count :minus", ExpressionAttributeNames={"#count": "count"}, ExpressionAttributeValues={":minus": -1})
        except Exception:
            pass
        raise OrbitError("오늘의 가족 통합 키 사용 한도에 도달했습니다.", 429)
    return count


def _models(provider, key):
    url = PROVIDERS[provider]["models"]
    if provider == "google":
        url += "?" + urllib.parse.urlencode({"key": key, "pageSize": "1000"})
    response = _provider_request(url, provider, key, timeout=45)
    result = []
    if provider == "google":
        for item in response.get("models", []):
            if "generateContent" in item.get("supportedGenerationMethods", []):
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
                    i = float(pricing.get("prompt", pricing.get("input", "0"))) * 1_000_000
                    o = float(pricing.get("completion", pricing.get("output", "0"))) * 1_000_000
                    label += " · 입력 $" + format(i, ".3g") + "/M, 출력 $" + format(o, ".3g") + "/M"
                except (TypeError, ValueError):
                    pass
            result.append({"id": model_id, "label": label})
    result.sort(key=lambda item: item["id"].lower())
    return result[:3000]


_ALLOWED_IMAGE_MIMES = ("image/jpeg", "image/png", "image/webp")
_BASE64_RE = re.compile(r"^[A-Za-z0-9+/=\r\n]+$")


def _validate_safe_messages(messages):
    if not isinstance(messages, list) or not messages or len(messages) > 100:
        raise OrbitError("대화 내용을 확인해 주세요.")
    safe = []
    for item in messages:
        if not isinstance(item, dict) or item.get("role") not in ("user", "assistant") or not isinstance(item.get("content"), str) or len(item["content"]) > 200_000:
            raise OrbitError("대화 내용을 확인해 주세요.")
        entry = {"role": item["role"], "content": item["content"]}
        raw_imgs = item.get("images")
        if isinstance(raw_imgs, list) and raw_imgs and item["role"] == "user":
            clean_imgs = []
            for img in raw_imgs[:3]:
                if not isinstance(img, dict):
                    continue
                mime = str(img.get("mime") or "").strip().lower()
                b64 = str(img.get("data") or "").strip()
                if mime not in _ALLOWED_IMAGE_MIMES or not b64 or len(b64) > 1_600_000 or not _BASE64_RE.fullmatch(b64):
                    raise OrbitError("첨부 이미지 형식 또는 크기를 확인해 주세요.")
                clean_imgs.append({"mime": mime, "data": b64})
            if clean_imgs:
                entry["images"] = clean_imgs
        safe.append(entry)
    return safe


def _format_cloud_messages(provider, messages):
    if provider in ("openrouter", "openai", "meta"):
        out = []
        for item in messages:
            imgs = item.get("images") or []
            if imgs and item["role"] == "user":
                parts = [{"type": "text", "text": item["content"] or " "}]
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
                parts = [{"type": "image", "source": {"type": "base64", "media_type": img["mime"], "data": img["data"]}} for img in imgs]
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


def _chat(provider, key, body, owner):
    model = body.get("model")
    messages = body.get("messages")
    effort = body.get("reasoning_effort") if provider in ("openrouter", "openai", "meta") else None
    if not isinstance(model, str) or not model or len(model) > 300 or any(ord(c) < 32 for c in model):
        raise OrbitError("모델 ID를 확인해 주세요.")
    if effort is not None and effort not in ("low", "medium", "high", "xhigh", "max"):
        raise OrbitError("추론 강도 설정을 확인해 주세요.")
    safe = _validate_safe_messages(messages)
    if provider in ("openrouter", "openai", "meta"):
        payload = {"model": model, "messages": _format_cloud_messages(provider, safe)}
        if effort:
            payload["reasoning_effort"] = effort
        response = _provider_request(PROVIDERS[provider]["chat"], provider, key, payload)
        try:
            answer = response["choices"][0]["message"]["content"]
            if isinstance(answer, list):
                answer = "".join(str(p.get("text", "")) for p in answer if isinstance(p, dict))
            usage = response.get("usage", {})
            result_usage = {k: v for k, v in {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens"), "total": usage.get("total_tokens"), "cost": usage.get("cost")}.items() if v is not None}
        except (KeyError, IndexError, TypeError):
            raise OrbitError("모델 응답에 답변이 없었습니다.", 502) from None
    elif provider == "anthropic":
        response = _provider_request(PROVIDERS[provider]["chat"], provider, key, {"model": model, "max_tokens": 4096, "messages": _format_cloud_messages(provider, safe)})
        answer = "".join(str(b.get("text", "")) for b in response.get("content", []) if b.get("type") == "text")
        usage = response.get("usage", {})
        result_usage = {k: v for k, v in {"input": usage.get("input_tokens"), "output": usage.get("output_tokens")}.items() if v is not None}
    else:
        contents = _format_cloud_messages("google", safe)
        url = PROVIDERS[provider]["chat"] + urllib.parse.quote(model, safe="/") + ":generateContent?" + urllib.parse.urlencode({"key": key})
        response = _provider_request(url, provider, key, {"contents": contents})
        try:
            answer = "".join(str(p.get("text", "")) for p in response["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError, TypeError):
            if response.get("promptFeedback", {}).get("blockReason"):
                raise OrbitError("Google이 안전성 기준에 따라 이 요청을 차단했습니다.") from None
            raise OrbitError("모델 응답에 답변이 없었습니다.", 502) from None
        usage = response.get("usageMetadata", {})
        result_usage = {k: v for k, v in {"input": usage.get("promptTokenCount"), "output": usage.get("candidatesTokenCount"), "total": usage.get("totalTokenCount")}.items() if v is not None}
    _record_usage(owner, provider, result_usage)
    return {"text": str(answer or ""), "usage": result_usage}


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


def _provider_stream(url, provider, key, payload, extra_headers=None):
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
            value = json.loads(exc.read(256 * 1024).decode("utf-8", errors="replace"))
            error = value.get("error", {})
            message = error.get("message", "") if isinstance(error, dict) else str(error)
        except Exception:
            message = ""
        message = str(message or "제공사에서 요청을 거부했습니다. API 키, 모델 이름, 사용량 한도를 확인해 주세요.")
        raise OrbitError(_redact_error_secrets(message, key), 400) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise OrbitError("제공사에 연결하지 못했습니다. 네트워크 연결을 확인해 주세요.", 502) from None


def _stream_error_message(value, key):
    message = str(value or "제공사에서 스트리밍을 중단했습니다.").replace(key, "[키 숨김]")
    return re.sub(r"sk-[A-Za-z0-9_-]{12,}", "[키 숨김]", message)[:1200]


def _chat_stream_events(provider, key, body, owner):
    model = body.get("model")
    messages = body.get("messages")
    effort = body.get("reasoning_effort") if provider in ("openrouter", "openai", "meta") else None
    if not isinstance(model, str) or not model or len(model) > 300 or any(ord(c) < 32 for c in model):
        raise OrbitError("모델 ID를 확인해 주세요.")
    if effort is not None and effort not in ("low", "medium", "high", "xhigh", "max"):
        raise OrbitError("추론 강도 설정을 확인해 주세요.")
    safe = _validate_safe_messages(messages)
    return _iter_chat_stream(provider, key, model, safe, effort, owner)


def _iter_chat_stream(provider, key, model, messages, effort, owner):
    usage = {}
    answer_parts = []
    extra_headers = None
    if provider in ("openrouter", "openai", "meta"):
        payload = {"model": model, "messages": _format_cloud_messages(provider, messages), "stream": True}
        if effort:
            payload["reasoning_effort"] = effort
        if provider in ("openrouter", "openai"):
            payload["stream_options"] = {"include_usage": True}
        url = PROVIDERS[provider]["chat"]
    elif provider == "anthropic":
        payload = {"model": model, "max_tokens": 4096, "messages": _format_cloud_messages(provider, messages), "stream": True}
        extra_headers = {"anthropic-version": "2023-06-01"}
        url = PROVIDERS[provider]["chat"]
    else:
        contents = _format_cloud_messages("google", messages)
        payload = {"contents": contents}
        url = PROVIDERS[provider]["chat"] + urllib.parse.quote(model, safe="/") + ":streamGenerateContent?" + urllib.parse.urlencode({"key": key, "alt": "sse"})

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
                    raise OrbitError(_stream_error_message(data["error"].get("message"), key), 502)
                choices = data.get("choices") or []
                if choices:
                    delta = choices[0].get("delta", {}).get("content")
                    if isinstance(delta, list):
                        delta = "".join(str(part.get("text", "")) for part in delta if isinstance(part, dict))
                    if isinstance(delta, str) and delta:
                        answer_parts.append(delta)
                        yield {"type": "delta", "text": delta}
                raw_usage = data.get("usage")
                if isinstance(raw_usage, dict):
                    values = {"input": raw_usage.get("prompt_tokens"), "output": raw_usage.get("completion_tokens"), "total": raw_usage.get("total_tokens"), "cost": raw_usage.get("cost")}
                    usage.update({name: value for name, value in values.items() if value is not None})
            elif provider == "anthropic":
                kind = data.get("type") or event_name
                if kind == "error":
                    error = data.get("error") or {}
                    raise OrbitError(_stream_error_message(error.get("message") or "Anthropic 스트리밍 요청이 중단됐습니다.", key), 502)
                if kind == "message_start":
                    raw_usage = data.get("message", {}).get("usage", {})
                    if raw_usage.get("input_tokens") is not None:
                        usage["input"] = raw_usage["input_tokens"]
                elif kind == "content_block_delta":
                    delta = data.get("delta", {})
                    text = delta.get("text") if delta.get("type") == "text_delta" else None
                    if isinstance(text, str) and text:
                        answer_parts.append(text)
                        yield {"type": "delta", "text": text}
                elif kind == "message_delta":
                    raw_usage = data.get("usage", {})
                    if raw_usage.get("output_tokens") is not None:
                        usage["output"] = raw_usage["output_tokens"]
            else:
                if isinstance(data.get("error"), dict):
                    raise OrbitError(_stream_error_message(data["error"].get("message") or "Google 스트리밍 요청이 중단됐습니다.", key), 502)
                if data.get("promptFeedback", {}).get("blockReason"):
                    raise OrbitError("Google이 안전성 기준에 따라 이 요청을 차단했습니다.")
                for candidate in data.get("candidates", []):
                    for part in candidate.get("content", {}).get("parts", []):
                        text = part.get("text")
                        if isinstance(text, str) and text:
                            answer_parts.append(text)
                            yield {"type": "delta", "text": text}
                raw_usage = data.get("usageMetadata", {})
                values = {"input": raw_usage.get("promptTokenCount"), "output": raw_usage.get("candidatesTokenCount"), "total": raw_usage.get("totalTokenCount")}
                usage.update({name: value for name, value in values.items() if value is not None})

    try:
        _record_usage(owner, provider, usage)
    except Exception:
        pass
    yield {"type": "done", "usage": usage, "text": "".join(answer_parts)}


def _record_usage(owner, provider, usage):
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    values = {"requests": 1}
    for name in ("input", "output", "total"):
        value = usage.get(name)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            values[name] = value
    cost = usage.get("cost")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool) and cost >= 0:
        values["cost_usd"] = Decimal(str(round(float(cost), 8)))
    names = {"#" + key: key for key in values}
    adds = {":" + key: value for key, value in values.items()}
    table.update_item(Key={"PK": owner, "SK": "U#" + provider + "#" + month}, UpdateExpression="ADD " + ", ".join("#" + k + " :" + k for k in values), ExpressionAttributeNames=names, ExpressionAttributeValues=adds)


def _record_search_usage(owner, engine_id):
    eng = engine_id if engine_id in ("tavily", "brave", "free") else "free"
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    try:
        res = table.update_item(
            Key={"PK": owner, "SK": "U#search#" + month},
            UpdateExpression="ADD #eng :one, #tot :one",
            ExpressionAttributeNames={"#eng": eng, "#tot": "total"},
            ExpressionAttributeValues={":one": 1},
            ReturnValues="ALL_NEW",
        )
        item = res.get("Attributes", {})
    except Exception:
        item = {}
    return {
        "month": month,
        "tavily": int(item.get("tavily", 0)),
        "tavily_limit": websearch.TAVILY_MONTHLY_LIMIT,
        "brave": int(item.get("brave", 0)),
        "brave_limit": websearch.BRAVE_MONTHLY_LIMIT,
        "brave_safe_cap": websearch.BRAVE_DEFAULT_SAFE_CAP,
        "brave_max_cap": websearch.BRAVE_MAX_SAFE_CAP,
        "free": int(item.get("free", 0)),
        "total": int(item.get("total", 0)),
    }


def _search_usage(owner):
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    try:
        item = table.get_item(Key={"PK": owner, "SK": "U#search#" + month}).get("Item", {})
    except Exception:
        item = {}
    return {
        "month": month,
        "tavily": int(item.get("tavily", 0)),
        "tavily_limit": websearch.TAVILY_MONTHLY_LIMIT,
        "brave": int(item.get("brave", 0)),
        "brave_limit": websearch.BRAVE_MONTHLY_LIMIT,
        "brave_safe_cap": websearch.BRAVE_DEFAULT_SAFE_CAP,
        "brave_max_cap": websearch.BRAVE_MAX_SAFE_CAP,
        "free": int(item.get("free", 0)),
        "total": int(item.get("total", 0)),
    }


def _local_usage(owner, provider):
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    item = table.get_item(Key={"PK": owner, "SK": "U#" + provider + "#" + month}).get("Item", {})
    return {"requests": int(item.get("requests", 0)), "input_tokens": int(item.get("input", 0)), "output_tokens": int(item.get("output", 0)), "total_tokens": int(item.get("total", 0)), "reported_cost_usd": round(float(item.get("cost_usd", 0)), 6)}


def _billing_report(provider, key, owner):
    local = _local_usage(owner, provider)
    if provider not in BILLING_PROVIDERS:
        return {"provider": provider, "kind": "local", "local_usage": local}
    if not key:
        raise OrbitError("먼저 이 기기의 조회용 관리 키를 등록해 주세요.")
    if provider == "openrouter":
        response = _provider_request("https://openrouter.ai/api/v1/credits", provider, key, timeout=30)
        data = response.get("data", {})
        try:
            total = float(data["total_credits"])
            used = float(data["total_usage"])
        except (KeyError, TypeError, ValueError):
            raise OrbitError("OpenRouter 크레딧 응답을 읽을 수 없습니다.") from None
        return {"provider": provider, "kind": "balance", "currency": "USD", "total_credits": total, "total_usage": used, "remaining": max(0, total-used), "local_usage": local, "updated_at": datetime.now(timezone.utc).isoformat()}
    end = int(time.time())
    start = end - 30 * 86400
    amount, page, response = 0.0, None, {}
    if provider == "openai":
        for _ in range(10):
            query = {"start_time": start, "end_time": end, "bucket_width": "1d", "limit": 31}
            if page:
                query["page"] = page
            response = _provider_request("https://api.openai.com/v1/organization/costs?" + urllib.parse.urlencode(query), provider, key, timeout=30)
            for bucket in response.get("data", []):
                for row in bucket.get("results", []):
                    val = row.get("amount", {}).get("value")
                    if isinstance(val, (int, float)) and not isinstance(val, bool):
                        amount += float(val)
            page = response.get("next_page") if response.get("has_more") else None
            if not page:
                break
    else:
        now = datetime.now(timezone.utc)
        query_base = {"starting_at": (now-timedelta(days=30)).replace(microsecond=0).isoformat().replace("+00:00", "Z"), "ending_at": now.replace(microsecond=0).isoformat().replace("+00:00", "Z"), "limit": 1000}
        for _ in range(10):
            query = dict(query_base)
            if page:
                query["page"] = page
            response = _provider_request("https://api.anthropic.com/v1/organizations/analytics/cost?" + urllib.parse.urlencode(query), provider, key, timeout=30, extra_headers={"anthropic-beta": "analytics-usage-cost-2026-08-24"})
            for row in response.get("data", []):
                try:
                    amount += float(row.get("cost", {}).get("amount", "0")) / 100
                except (TypeError, ValueError):
                    pass
            page = response.get("next_page") if response.get("has_more") else None
            if not page:
                break
    return {"provider": provider, "kind": "spend", "period_days": 30, "currency": "USD", "amount": round(amount, 6), "local_usage": local, "updated_at": datetime.now(timezone.utc).isoformat(), "data_refreshed_at": response.get("data_refreshed_at")}


def _assets(path):
    root = os.path.dirname(__file__)
    allowed = {"/": ("index.html", "text/html; charset=utf-8"), "/index.html": ("index.html", "text/html; charset=utf-8"), "/styles.css": ("styles.css", "text/css; charset=utf-8"), "/i18n.js": ("i18n.js", "application/javascript; charset=utf-8"), "/app-chat.js": ("app-chat.js", "application/javascript; charset=utf-8"), "/app-dev.js": ("app-dev.js", "application/javascript; charset=utf-8"), "/orbit.ico": ("orbit.ico", "image/x-icon"), "/orbit-256.png": ("orbit-256.png", "image/png"), "/orbit-512.png": ("orbit-512.png", "image/png"), "/orbit-splash-512.png": ("orbit-splash-512.png", "image/png"), "/orbit.svg": ("orbit.svg", "image/svg+xml"), "/NeltaSans-Regular.woff2": ("NeltaSans-Regular.woff2", "font/woff2"), "/NeltaSans-Bold.woff2": ("NeltaSans-Bold.woff2", "font/woff2"), "/service-worker.js": ("service-worker.js", "application/javascript; charset=utf-8")}
    if path == "/version.json":
        try:
            with open(os.path.join(root, "version.json"), "rb") as handle:
                return _response(200, handle.read(), "application/json; charset=utf-8", "no-store")
        except OSError:
            return _response(200, {"version": "v29", "deployed_at": ""}, "application/json; charset=utf-8", "no-store")
    if path == "/manifest.webmanifest":
        manifest = {"id": "/", "name": "Nelta", "short_name": "Nelta", "description": "Multi-AI workspace synced across devices", "start_url": "/", "scope": "/", "display": "standalone", "orientation": "portrait", "background_color": "#090b10", "theme_color": "#090b10", "icons": [{"src": "/orbit-splash-512.png?v=nelta8", "sizes": "512x512", "type": "image/png", "purpose": "any"}, {"src": "/orbit-512.png?v=nelta8", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}], "share_target": {"action": "/", "method": "GET", "params": {"title": "share_title", "text": "share_text", "url": "share_url"}}}
        return _response(200, manifest, "application/manifest+json; charset=utf-8", "public, max-age=0, must-revalidate")
    asset = allowed.get(path)
    if not asset:
        return None
    filename, mime = asset
    try:
        with open(os.path.join(root, filename), "rb") as handle:
            data = handle.read()
    except OSError:
        return _response(404, {"error": "파일을 찾을 수 없습니다."})
    cache = "no-cache" if filename in ("index.html", "styles.css", "i18n.js", "app-chat.js", "app-dev.js", "service-worker.js") else "public, max-age=86400"
    return _response(200, data, mime, cache)


def lambda_handler(event, context):
    method = (event.get("requestContext", {}).get("http", {}).get("method") or "GET").upper()
    path = event.get("rawPath", "/")
    headers = {str(k).lower(): str(v) for k, v in (event.get("headers") or {}).items()}
    if method == "OPTIONS":
        return _response(204, "", "text/plain; charset=utf-8")
    if method == "GET" and not path.startswith("/api/"):
        return _assets(path) or _response(404, {"error": "페이지를 찾을 수 없습니다."})
    try:
        source_ip = str(event.get("requestContext", {}).get("http", {}).get("sourceIp") or headers.get("x-forwarded-for", "").split(",")[0].strip() or "unknown")
        owner = _owner_id(headers, source_ip)
        query = event.get("queryStringParameters") or {}
        if method == "GET" and path == "/api/status":
            info = _list_server_configured_providers()
            return _response(200, {"configured": [], "remember_api_keys": False, "server_providers": info["llm"], "server_search_providers": info["search"], "daily_chat_limit": _daily_chat_limit()})
        if method == "GET" and path == "/api/settings":
            return _response(200, _settings_get(owner))
        if method == "POST" and path == "/api/settings":
            body = _read_body(event)
            settings = _settings_clean(body.get("settings"))
            existing = _settings_get(owner)
            if existing.get("settings") == settings and existing.get("updated_at"):
                sync_state = _sync_state_get(owner)
                return _response(200, {"ok": True, "settings": settings, "updated_at": existing["updated_at"], "sync_revision": sync_state["revision"]})
            updated = datetime.now(timezone.utc).isoformat()
            table.put_item(Item={"PK": owner, "SK": "SETTINGS", "settings": settings, "updated_at": updated})
            sync_state = _sync_state_touch(owner)
            return _response(200, {"ok": True, "settings": settings, "updated_at": updated, "sync_revision": sync_state["revision"]})
        if method == "GET" and path == "/api/sync-state":
            return _response(200, _sync_state_get(owner))
        if method == "GET" and path == "/api/conversations":
            return _response(200, _conversations_get(owner))
        if method == "POST" and path == "/api/conversations":
            return _response(200, _conversations_save(owner, _read_body(event)))
        if method == "GET" and path == "/api/models":
            provider = query.get("provider", "")
            if provider not in PROVIDERS:
                raise OrbitError("제공사를 확인해 주세요.")
            if headers.get("x-orbit-provider-key", "").strip():
                key = _provider_key(headers)
            else:
                key = _get_server_api_key(provider) or _provider_key(headers)
            return _response(200, {"models": _models(provider, key)})
        if method == "POST" and path == "/api/image/generate":
            body = _read_body(event)
            prompt_text = body.get("prompt")
            engine = body.get("engine", "auto")
            aspect = body.get("aspect", "1:1")
            style = body.get("style", "none")
            img_keys = {}
            used_server_keys = set()
            for p_name, hdr_name in (
                ("google", "x-orbit-google-key"),
                ("openrouter", "x-orbit-openrouter-key"),
                ("openai", "x-orbit-openai-key"),
            ):
                dev_key = headers.get(hdr_name, "").strip()
                if dev_key and len(dev_key) <= 4096 and not any(ord(c) < 32 or ord(c) == 127 for c in dev_key):
                    img_keys[p_name] = dev_key
                else:
                    srv_key = _get_server_api_key(p_name)
                    if srv_key:
                        img_keys[p_name] = srv_key
                        used_server_keys.add(p_name)
            try:
                result = imagegen.generate_image(
                    prompt_text,
                    engine=engine,
                    aspect=aspect,
                    style=style,
                    keys=img_keys,
                )
                if result.get("engine_id") in used_server_keys:
                    _consume_daily_server_chat(owner)
                return _response(200, result)
            except imagegen.ImageGenError as exc:
                raise OrbitError(str(exc), exc.status) from None
            except OrbitError:
                raise
            except Exception:
                raise OrbitError("이미지 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.", 502) from None
        if method == "POST" and path == "/api/chat":
            body = _read_body(event)
            provider = body.get("provider")
            if provider not in PROVIDERS:
                raise OrbitError("제공사와 모델 ID를 확인해 주세요.")
            if headers.get("x-orbit-provider-key", "").strip():
                key = _provider_key(headers)
                used_server_key = False
            else:
                key = _get_server_api_key(provider)
                used_server_key = bool(key)
                if not key:
                    key = _provider_key(headers)
            if used_server_key:
                _consume_daily_server_chat(owner)
            return _response(200, _chat(provider, key, body, owner))
        if method == "GET" and path == "/api/search/status":
            return _response(200, {"configured": [], "free_enabled": True, "remember_api_keys": False, "usage": _search_usage(owner)})
        if method == "POST" and path == "/api/search":
            body = _read_body(event)
            q = body.get("query")
            if not isinstance(q, str) or not q.strip():
                raise OrbitError("검색할 질문을 입력해 주세요.")
            tavily_key = headers.get("x-orbit-tavily-key", "").strip()
            if not tavily_key:
                tavily_key = _get_server_api_key("tavily")
            brave_key = headers.get("x-orbit-brave-key", "").strip()
            if not brave_key:
                brave_key = _get_server_api_key("brave")
            naver_client_id = headers.get("x-orbit-naver-id-key", "").strip()
            if len(naver_client_id) > 256 or any(ord(c) < 32 or ord(c) == 127 for c in naver_client_id):
                naver_client_id = ""
            naver_client_secret = headers.get("x-orbit-naver-secret-key", "").strip()
            if len(naver_client_secret) > 256 or any(ord(c) < 32 or ord(c) == 127 for c in naver_client_secret):
                naver_client_secret = ""
            if not naver_client_id and not naver_client_secret:
                naver_client_id = _get_server_api_key("naver_id")
                naver_client_secret = _get_server_api_key("naver_secret")
            brave_cap = websearch.normalize_brave_cap(body.get("brave_cap"))
            current_usage = _search_usage(owner)
            try:
                result = websearch.search_web(
                    q,
                    tavily_key=tavily_key,
                    brave_key=brave_key,
                    brave_used=int(current_usage.get("brave", 0)),
                    brave_cap=brave_cap,
                    naver_client_id=naver_client_id,
                    naver_client_secret=naver_client_secret,
                )
                result["usage"] = _record_search_usage(owner, str(result.get("engine_id") or "free"))
                return _response(200, result)
            except ValueError as exc:
                raise OrbitError(str(exc), 400) from None
            except Exception:
                raise OrbitError("웹 검색 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.", 502) from None
        if method == "GET" and path == "/api/billing/status":
            usage = {name: _local_usage(owner, name) for name in PROVIDERS}
            return _response(200, {"configured": [], "usage": usage, "remember_api_keys": False})
        if method == "GET" and path == "/api/billing":
            provider = query.get("provider", "")
            if provider not in PROVIDERS:
                raise OrbitError("제공사를 확인해 주세요.")
            return _response(200, _billing_report(provider, headers.get("x-orbit-billing-key", ""), owner))
        if method == "POST" and path in ("/api/keys", "/api/billing/keys", "/api/search/keys"):
            return _response(200, {"ok": True})
        if method == "DELETE" and (path.startswith("/api/keys/") or path.startswith("/api/billing/keys/") or path.startswith("/api/search/keys/")):
            return _response(200, {"ok": True})
        return _response(404, {"error": "요청을 찾을 수 없습니다."})
    except OrbitError as exc:
        return _response(exc.status, {"error": str(exc)})
    except Exception:
        return _response(500, {"error": "요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요."})
