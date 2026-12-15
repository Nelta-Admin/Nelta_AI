from __future__ import annotations

import base64
import ipaddress
import json
import secrets
import socket
import urllib.error
import urllib.parse
import urllib.request

MAX_PROMPT_CHARS = 1500
MAX_IMAGE_BYTES = 4_500_000
VALID_ENGINES = ("auto", "google", "openrouter", "openai", "free")
VALID_ASPECTS = ("1:1", "16:9", "9:16", "4:3")
VALID_STYLES = ("none", "photo", "illustration", "cinematic", "minimal")

ASPECT_DIMENSIONS = {
    "1:1": (1024, 1024, "1024x1024", "1024x1024"),
    "16:9": (1280, 720, "1536x1024", "1792x1024"),
    "9:16": (720, 1280, "1024x1536", "1024x1792"),
    "4:3": (1152, 864, "1536x1024", "1024x1024"),
}

STYLE_SUFFIXES = {
    "none": "",
    "photo": "photorealistic photography, natural lighting, sharp focus, ultra-detailed lens texture",
    "illustration": "clean modern digital illustration, rich colors, expressive composition, crisp linework",
    "cinematic": "cinematic still frame, dramatic lighting, atmospheric depth, filmic color grading",
    "minimal": "minimalist flat vector design, clean geometry, balanced negative space, crisp edges",
}

GOOGLE_IMAGE_MODELS = (
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-image-preview",
    "gemini-2.0-flash-preview-image-generation",
)

OPENROUTER_IMAGE_MODELS = (
    "google/gemini-2.5-flash-image",
    "black-forest-labs/flux.2-klein-4b",
)

POLLINATIONS_HOSTS = ("image.pollinations.ai", "gen.pollinations.ai")
USER_AGENT = "Nelta-ImageGen/1.0"


class ImageGenError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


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


def _assert_public_https(raw_url: str, *, allow_hosts: tuple[str, ...] | None = None) -> str:
    if not isinstance(raw_url, str) or not raw_url or len(raw_url) > 4000:
        raise ImageGenError("허용되지 않는 이미지 URL입니다.", 400)
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw_url):
        raise ImageGenError("이미지 URL 형식이 올바르지 않습니다.", 400)
    parsed = urllib.parse.urlsplit(raw_url)
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    try:
        port = parsed.port
    except ValueError:
        raise ImageGenError("이미지 URL 포트가 올바르지 않습니다.", 400) from None
    if parsed.scheme != "https" or not host or parsed.username or parsed.password or port not in (None, 443):
        raise ImageGenError("안전한 HTTPS 이미지 주소만 허용됩니다.", 400)
    if allow_hosts is not None and host not in allow_hosts:
        raise ImageGenError("허용되지 않은 이미지 호스트입니다.", 400)
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        raise ImageGenError("이미지 서버 주소를 확인하지 못했습니다.", 502) from None
    if not infos or not all(_is_public_ip(info[4][0]) for info in infos):
        raise ImageGenError("안전하지 않은 네트워크 대상은 차단됩니다.", 400)
    return raw_url


def _detect_image_mime(raw: bytes) -> str:
    if len(raw) < 12:
        return ""
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    return ""


def _redact(text: str, secret: str = "") -> str:
    cleaned = str(text or "")
    if secret and len(secret) >= 6:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    return cleaned.strip()[:280]


def _http_json_post(url: str, headers: dict[str, str], payload: dict, *, timeout: int = 75, secret: str = "") -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT, **headers},
        method="POST",
    )
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(MAX_IMAGE_BYTES * 2)
    except urllib.error.HTTPError as exc:
        err_text = ""
        try:
            err_body = exc.read(16384).decode("utf-8", errors="replace")
            parsed = json.loads(err_body)
            if isinstance(parsed, dict):
                err_obj = parsed.get("error")
                if isinstance(err_obj, dict):
                    err_text = str(err_obj.get("message") or err_obj.get("status") or "")
                elif isinstance(err_obj, str):
                    err_text = err_obj
                elif isinstance(parsed.get("message"), str):
                    err_text = parsed["message"]
        except Exception:
            pass
        detail = _redact(err_text or f"HTTP {exc.code}", secret)
        raise ImageGenError(f"이미지 API 오류({exc.code}): {detail}", 502) from None
    except urllib.error.URLError as exc:
        raise ImageGenError(f"이미지 서버에 연결하지 못했습니다: {_redact(str(exc.reason), secret)}", 502) from None
    except TimeoutError:
        raise ImageGenError("이미지 생성 시간이 초과되었습니다. 잠시 후 다시 시도해 주세요.", 504) from None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ImageGenError("이미지 서버 응답을 해석하지 못했습니다.", 502) from None
    if not isinstance(data, dict):
        raise ImageGenError("이미지 서버 응답 형식이 올바르지 않습니다.", 502)
    return data


def _http_fetch_image(url: str, *, allow_hosts: tuple[str, ...] | None = None, timeout: int = 55) -> tuple[bytes, str]:
    safe_url = _assert_public_https(url, allow_hosts=allow_hosts)
    req = urllib.request.Request(
        safe_url,
        headers={"Accept": "image/png,image/jpeg,image/webp,image/*;q=0.8", "User-Agent": USER_AGENT},
        method="GET",
    )
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(MAX_IMAGE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ImageGenError(f"이미지 다운로드 실패(HTTP {exc.code})", 502) from None
    except urllib.error.URLError:
        raise ImageGenError("이미지 서버에 연결하지 못했습니다.", 502) from None
    except TimeoutError:
        raise ImageGenError("이미지 생성 응답이 시간 초과되었습니다.", 504) from None
    if len(raw) > MAX_IMAGE_BYTES:
        raise ImageGenError("생성된 이미지 크기가 허용 한도를 초과했습니다.", 502)
    mime = _detect_image_mime(raw)
    if not mime:
        raise ImageGenError("이미지 서버가 유효한 이미지 데이터를 반환하지 않았습니다.", 502)
    return raw, mime


def _decode_data_url_or_b64(raw_val: str, fallback_mime: str = "image/png") -> tuple[str, str]:
    text = str(raw_val or "").strip()
    if text.startswith("data:image/"):
        header, sep, b64_part = text.partition(",")
        if not sep or ";base64" not in header.lower():
            raise ImageGenError("이미지 데이터 형식이 올바르지 않습니다.", 502)
        b64_clean = b64_part.strip()
    else:
        b64_clean = text
    if not b64_clean or len(b64_clean) > int(MAX_IMAGE_BYTES * 1.45):
        raise ImageGenError("생성된 이미지가 비어 있거나 너무 큽니다.", 502)
    try:
        raw_bytes = base64.b64decode(b64_clean, validate=True)
    except Exception:
        raise ImageGenError("이미지 Base64 데이터를 복원하지 못했습니다.", 502) from None
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise ImageGenError("생성된 이미지가 허용 크기를 초과했습니다.", 502)
    mime = _detect_image_mime(raw_bytes) or fallback_mime
    if not _detect_image_mime(raw_bytes):
        raise ImageGenError("반환된 데이터가 유효한 이미지 파일이 아닙니다.", 502)
    encoded = base64.b64encode(raw_bytes).decode("ascii")
    return f"data:{mime};base64,{encoded}", mime


def _compose_prompt(prompt: str, style: str, aspect: str) -> str:
    clean = " ".join(str(prompt or "").split()).strip()
    suffix = STYLE_SUFFIXES.get(style, "")
    if suffix:
        return f"{clean}. Style: {suffix}."
    return clean


def _generate_google(prompt: str, aspect: str, key: str) -> dict:
    last_error = "Google Gemini 이미지 생성에 실패했습니다."
    for model in GOOGLE_IMAGE_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{urllib.parse.quote(model, safe='')}:generateContent"
        configs = [
            {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": aspect}},
            {"responseModalities": ["TEXT", "IMAGE"]},
        ]
        for gen_cfg in configs:
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": gen_cfg,
            }
            try:
                data = _http_json_post(url, {"x-goog-api-key": key}, payload, timeout=75, secret=key)
            except ImageGenError as exc:
                last_error = str(exc)
                if "imageConfig" in str(exc) or "aspectRatio" in str(exc):
                    continue
                break
            if data.get("promptFeedback", {}).get("blockReason"):
                raise ImageGenError("Google 안전 정책에 따라 이 프롬프트로 이미지를 생성할 수 없습니다.", 400)
            caption_parts: list[str] = []
            for cand in data.get("candidates", []) or []:
                content = cand.get("content") or {}
                for part in content.get("parts", []) or []:
                    if isinstance(part.get("text"), str) and part["text"].strip():
                        caption_parts.append(part["text"].strip())
                    inline = part.get("inlineData") or part.get("inline_data")
                    if isinstance(inline, dict) and inline.get("data"):
                        data_url, mime = _decode_data_url_or_b64(str(inline["data"]), str(inline.get("mimeType") or "image/png"))
                        return {
                            "data_url": data_url,
                            "mime": mime,
                            "engine": "Google Gemini",
                            "engine_id": "google",
                            "model": model,
                            "caption": "\n".join(caption_parts)[:400],
                            "revised_prompt": "",
                        }
            last_error = "Google 모델이 이미지 대신 텍스트만 반환했습니다."
            break
    raise ImageGenError(last_error, 502)


def _generate_openrouter(prompt: str, aspect: str, key: str) -> dict:
    last_error = "OpenRouter 이미지 생성에 실패했습니다."
    headers = {
        "Authorization": f"Bearer {key}",
        "HTTP-Referer": "https://nelta.local",
        "X-Title": "Nelta",
    }
    for model in OPENROUTER_IMAGE_MODELS:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "modalities": ["image", "text"],
            "image_config": {"aspect_ratio": aspect},
        }
        try:
            data = _http_json_post("https://openrouter.ai/api/v1/chat/completions", headers, payload, timeout=75, secret=key)
        except ImageGenError as exc:
            last_error = str(exc)
            continue
        choices = data.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            last_error = "OpenRouter에서 이미지 응답을 받지 못했습니다."
            continue
        msg = choices[0].get("message") or {}
        caption = msg.get("content") if isinstance(msg.get("content"), str) else ""
        images = msg.get("images") or []
        if isinstance(images, list):
            for item in images:
                if not isinstance(item, dict):
                    continue
                img_url = ""
                if isinstance(item.get("image_url"), dict):
                    img_url = str(item["image_url"].get("url") or "").strip()
                elif isinstance(item.get("url"), str):
                    img_url = item["url"].strip()
                if not img_url:
                    continue
                if img_url.startswith("data:image/"):
                    data_url, mime = _decode_data_url_or_b64(img_url)
                elif img_url.startswith("https://"):
                    raw_bytes, mime = _http_fetch_image(img_url, timeout=45)
                    data_url = f"data:{mime};base64,{base64.b64encode(raw_bytes).decode('ascii')}"
                else:
                    continue
                return {
                    "data_url": data_url,
                    "mime": mime,
                    "engine": "OpenRouter",
                    "engine_id": "openrouter",
                    "model": model,
                    "caption": caption.strip()[:400],
                    "revised_prompt": "",
                }
        last_error = f"OpenRouter 모델({model})이 이미지를 반환하지 않았습니다."
    raise ImageGenError(last_error, 502)


def _generate_openai(prompt: str, aspect: str, key: str) -> dict:
    _, _, gpt_size, dalle_size = ASPECT_DIMENSIONS.get(aspect, ASPECT_DIMENSIONS["1:1"])
    headers = {"Authorization": f"Bearer {key}"}
    attempts = [
        ("gpt-image-1", {"model": "gpt-image-1", "prompt": prompt, "size": gpt_size, "n": 1}),
        ("dall-e-3", {"model": "dall-e-3", "prompt": prompt, "size": dalle_size, "n": 1, "response_format": "b64_json"}),
    ]
    last_error = "OpenAI 이미지 생성에 실패했습니다."
    for model_name, payload in attempts:
        try:
            data = _http_json_post("https://api.openai.com/v1/images/generations", headers, payload, timeout=75, secret=key)
        except ImageGenError as exc:
            last_error = str(exc)
            continue
        items = data.get("data") or []
        if not items or not isinstance(items[0], dict):
            last_error = "OpenAI 이미지 응답이 비어 있습니다."
            continue
        first = items[0]
        revised = str(first.get("revised_prompt") or "").strip()[:500]
        if first.get("b64_json"):
            data_url, mime = _decode_data_url_or_b64(str(first["b64_json"]), "image/png")
            return {
                "data_url": data_url,
                "mime": mime,
                "engine": "OpenAI",
                "engine_id": "openai",
                "model": model_name,
                "caption": "",
                "revised_prompt": revised,
            }
        if isinstance(first.get("url"), str) and first["url"].startswith("https://"):
            raw_bytes, mime = _http_fetch_image(first["url"], timeout=45)
            data_url = f"data:{mime};base64,{base64.b64encode(raw_bytes).decode('ascii')}"
            return {
                "data_url": data_url,
                "mime": mime,
                "engine": "OpenAI",
                "engine_id": "openai",
                "model": model_name,
                "caption": "",
                "revised_prompt": revised,
            }
    raise ImageGenError(last_error, 502)


def _generate_pollinations_free(prompt: str, aspect: str) -> dict:
    width, height, _, _ = ASPECT_DIMENSIONS.get(aspect, ASPECT_DIMENSIONS["1:1"])
    seed = secrets.randbelow(999_999_999) + 1
    encoded_prompt = urllib.parse.quote(prompt[:600], safe="")
    query = urllib.parse.urlencode({"width": width, "height": height, "model": "flux", "nologo": "true", "seed": seed})
    candidates = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}?{query}",
        f"https://gen.pollinations.ai/image/{encoded_prompt}?{query}",
    )
    last_error = "무료 이미지 서버가 현재 혼잡합니다. 잠시 후 다시 시도하거나 API 키를 등록해 주세요."
    for url in candidates:
        try:
            raw_bytes, mime = _http_fetch_image(url, allow_hosts=POLLINATIONS_HOSTS, timeout=55)
            data_url = f"data:{mime};base64,{base64.b64encode(raw_bytes).decode('ascii')}"
            return {
                "data_url": data_url,
                "mime": mime,
                "engine": "무료 내장 (Pollinations)",
                "engine_id": "free",
                "model": "flux",
                "caption": "",
                "revised_prompt": "",
            }
        except ImageGenError as exc:
            last_error = str(exc)
            continue
    raise ImageGenError(last_error, 502)


def generate_image(
    prompt: str,
    *,
    engine: str = "auto",
    aspect: str = "1:1",
    style: str = "none",
    keys: dict[str, str] | None = None,
) -> dict:
    if not isinstance(prompt, str):
        raise ImageGenError("생성할 이미지 설명을 입력해 주세요.", 400)
    clean_prompt = "".join(ch for ch in prompt if ord(ch) >= 32 or ch in "\n\t").strip()
    if not clean_prompt:
        raise ImageGenError("생성할 이미지 설명을 입력해 주세요.", 400)
    if len(clean_prompt) > MAX_PROMPT_CHARS:
        raise ImageGenError(f"이미지 설명은 {MAX_PROMPT_CHARS}자 이내로 입력해 주세요.", 400)

    engine_id = str(engine or "auto").strip().lower()
    if engine_id not in VALID_ENGINES:
        engine_id = "auto"
    aspect_id = str(aspect or "1:1").strip()
    if aspect_id not in VALID_ASPECTS:
        aspect_id = "1:1"
    style_id = str(style or "none").strip().lower()
    if style_id not in VALID_STYLES:
        style_id = "none"

    key_map = {k: str(v or "").strip() for k, v in (keys or {}).items()}
    final_prompt = _compose_prompt(clean_prompt, style_id, aspect_id)

    def _run_one(target: str) -> dict:
        if target == "google":
            if not key_map.get("google"):
                raise ImageGenError("Google API 키가 등록되어 있지 않습니다. 설정에서 키를 등록하거나 ‘자동/무료’ 엔진을 선택해 주세요.", 400)
            return _generate_google(final_prompt, aspect_id, key_map["google"])
        if target == "openrouter":
            if not key_map.get("openrouter"):
                raise ImageGenError("OpenRouter API 키가 등록되어 있지 않습니다. 설정에서 키를 등록하거나 ‘자동/무료’ 엔진을 선택해 주세요.", 400)
            return _generate_openrouter(final_prompt, aspect_id, key_map["openrouter"])
        if target == "openai":
            if not key_map.get("openai"):
                raise ImageGenError("OpenAI API 키가 등록되어 있지 않습니다. 설정에서 키를 등록하거나 ‘자동/무료’ 엔진을 선택해 주세요.", 400)
            return _generate_openai(final_prompt, aspect_id, key_map["openai"])
        return _generate_pollinations_free(final_prompt, aspect_id)

    if engine_id != "auto":
        res = _run_one(engine_id)
        res["aspect"] = aspect_id
        res["style"] = style_id
        res["prompt"] = clean_prompt
        res["fallback_note"] = ""
        return res

    order: list[str] = []
    for candidate in ("google", "openrouter", "openai"):
        if key_map.get(candidate):
            order.append(candidate)
    order.append("free")

    errors: list[str] = []
    for idx, target in enumerate(order):
        try:
            res = _run_one(target)
            res["aspect"] = aspect_id
            res["style"] = style_id
            res["prompt"] = clean_prompt
            res["fallback_note"] = (
                f"우선 엔진 호출에 실패해 {res['engine']} 엔진으로 자동 전환해 생성했어요."
                if idx > 0 and errors
                else ""
            )
            return res
        except ImageGenError as exc:
            errors.append(f"{target}: {exc}")
            continue

    raise ImageGenError(
        "이미지를 생성하지 못했습니다. 잠시 후 다시 시도하거나 API 키 상태를 확인해 주세요. (" + " / ".join(errors[:2]) + ")",
        502,
    )
