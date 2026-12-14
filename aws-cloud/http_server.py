from __future__ import annotations

import base64
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import lambda_function


def _extract_source_ip(handler: BaseHTTPRequestHandler, headers: dict[str, str]) -> str:
    xff = str(headers.get("x-forwarded-for") or "").strip()
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first[:64]
    addr = getattr(handler, "client_address", None)
    if isinstance(addr, (tuple, list)) and addr and addr[0]:
        return str(addr[0])[:64]
    return "unknown"


def _event(handler: BaseHTTPRequestHandler, allow_body: bool = True) -> dict:
    try:
        parsed = urlsplit(handler.path)
    except ValueError:
        raise lambda_function.OrbitError("요청 경로가 올바르지 않습니다.", 400) from None
    raw = b""
    te_values = [v.strip().lower() for v in (handler.headers.get_all("Transfer-Encoding") or []) if v.strip()]
    if te_values:
        if any("chunked" in v for v in te_values):
            raise lambda_function.OrbitError("Content-Length 헤더가 필요합니다.", 411)
        raise lambda_function.OrbitError("지원하지 않는 Transfer-Encoding입니다.", 400)
    cl_values = [v.strip() for v in (handler.headers.get_all("Content-Length") or []) if v.strip()]
    if len(cl_values) > 1:
        raise lambda_function.OrbitError("요청 형식이 올바르지 않습니다.", 400)
    if cl_values:
        if not cl_values[0].isascii() or not cl_values[0].isdigit():
            raise lambda_function.OrbitError("요청 형식이 올바르지 않습니다.", 400)
        length = int(cl_values[0])
    else:
        length = 0
    if length and not allow_body:
        raise lambda_function.OrbitError("이 요청에는 본문을 포함할 수 없습니다.", 400)
    if length > lambda_function.MAX_REQUEST_BYTES:
        raise lambda_function.OrbitError("요청이 너무 큽니다. 오래된 대화를 내보내고 정리해 주세요.", 413)
    if length:
        conn = getattr(handler, "connection", None)
        prev_timeout = None
        timeout_set = False
        try:
            if conn is not None:
                prev_timeout = conn.gettimeout()
                conn.settimeout(30.0)
                timeout_set = True
            raw = handler.rfile.read(length)
        except TimeoutError:
            raise lambda_function.OrbitError("요청 본문 수신 시간이 초과되었습니다.", 408) from None
        except OSError:
            raise lambda_function.OrbitError("요청 본문을 읽지 못했습니다.", 400) from None
        finally:
            if timeout_set:
                try:
                    conn.settimeout(prev_timeout)
                except OSError:
                    pass
        if len(raw) != length:
            raise lambda_function.OrbitError("요청 본문이 불완전합니다.", 400)
    query = {key: values[-1] for key, values in parse_qs(parsed.query, keep_blank_values=True).items() if values}
    hdrs = {key.lower(): value for key, value in handler.headers.items()}
    return {
        "rawPath": parsed.path or "/",
        "queryStringParameters": query,
        "headers": hdrs,
        "body": base64.b64encode(raw).decode("ascii") if raw else "",
        "isBase64Encoded": bool(raw),
        "requestContext": {"http": {"method": handler.command.upper(), "sourceIp": _extract_source_ip(handler, hdrs)}},
    }


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Nelta"
    sys_version = ""

    def log_message(self, _format: str, *args: object) -> None:
        return

    def _security_headers(self, cache_control: str = "no-store") -> None:
        self.send_header("Cache-Control", cache_control)
        self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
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

    def _write_json(
        self,
        status: int,
        value: dict,
        close: bool = False,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            if extra_headers:
                for key, val in extra_headers.items():
                    self.send_header(key, val)
            if close:
                self.send_header("Connection", "close")
                self.close_connection = True
            self._security_headers()
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self.close_connection = True

    def _write_chunk(self, raw: bytes) -> None:
        if not raw:
            return
        self.wfile.write((format(len(raw), "x") + "\r\n").encode("ascii"))
        self.wfile.write(raw + b"\r\n")
        self.wfile.flush()

    def _write_stream_event(self, value: dict) -> None:
        line = "data: " + json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n\n"
        self._write_chunk(line.encode("utf-8"))

    def _stream_chat(self, event: dict, owner: str | None = None) -> None:
        headers = event["headers"]
        try:
            if owner is None:
                source_ip = str(event.get("requestContext", {}).get("http", {}).get("sourceIp") or _extract_source_ip(self, headers))
                owner = lambda_function._owner_id(headers, source_ip)
            body = lambda_function._read_body(event)
            if not isinstance(body, dict):
                raise lambda_function.OrbitError("요청 형식이 올바르지 않습니다.", 400)
            provider = body.get("provider")
            if provider not in lambda_function.PROVIDERS:
                raise lambda_function.OrbitError("제공사와 모델 ID를 확인해 주세요.")
            if headers.get("x-orbit-provider-key"):
                api_key = lambda_function._provider_key(headers)
                used_server_key = False
            else:
                api_key = lambda_function._get_server_api_key(provider)
                used_server_key = bool(api_key)
                if not api_key:
                    api_key = lambda_function._provider_key(headers)
            if used_server_key:
                lambda_function._consume_daily_server_chat(owner)
            events = lambda_function._chat_stream_events(
                provider,
                api_key,
                body,
                owner,
            )
        except lambda_function.OrbitError as exc:
            self._write_json(exc.status, {"error": str(exc)})
            return
        except Exception:
            self._write_json(500, {"error": "요청을 처리하지 못했습니다."}, close=True)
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
            self._write_stream_event({"type": "status", "text": "모델에 연결했어요. 답변을 작성하고 있습니다."})
            writing_to_client = False
            for item in events:
                writing_to_client = True
                self._write_stream_event(item)
                writing_to_client = False
        except OSError:
            if writing_to_client:
                disconnected = True
                self.close_connection = True
            else:
                try:
                    self._write_stream_event({"type": "error", "error": "답변 스트림이 중단됐습니다. 다시 시도해 주세요."})
                except OSError:
                    disconnected = True
                    self.close_connection = True
        except lambda_function.OrbitError as exc:
            try:
                self._write_stream_event({"type": "error", "error": str(exc)})
            except OSError:
                disconnected = True
                self.close_connection = True
        except Exception:
            try:
                self._write_stream_event({"type": "error", "error": "답변 스트림이 중단됐습니다. 다시 시도해 주세요."})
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

    def _dispatch(self) -> None:
        try:
            path = urlsplit(self.path).path or "/"
        except ValueError:
            self._write_json(400, {"error": "요청 경로가 올바르지 않습니다."}, close=True)
            return
        method = self.command.upper()
        if method == "OPTIONS":
            try:
                self.send_response(204)
                self.send_header("Connection", "close")
                self._security_headers()
                self.end_headers()
            except OSError:
                pass
            self.close_connection = True
            return
        is_api_path = path.startswith("/api/")
        if not is_api_path and method != "GET":
            self._write_json(
                405,
                {"error": "허용되지 않은 요청 방식입니다."},
                close=True,
                extra_headers={"Allow": "GET, OPTIONS"},
            )
            return
        owner = None
        if is_api_path:
            headers = {key.lower(): value for key, value in self.headers.items()}
            try:
                owner = lambda_function._owner_id(headers, _extract_source_ip(self, headers))
            except lambda_function.OrbitError as exc:
                self._write_json(exc.status, {"error": str(exc)}, close=True)
                return
            except Exception:
                self._write_json(500, {"error": "요청을 처리하지 못했습니다."}, close=True)
                return
        allow_body = is_api_path and method in ("POST", "PUT", "PATCH")
        try:
            event = _event(self, allow_body=allow_body)
        except lambda_function.OrbitError as exc:
            self._write_json(exc.status, {"error": str(exc)}, close=True)
            return
        except Exception:
            self._write_json(500, {"error": "요청을 처리하지 못했습니다."}, close=True)
            return
        if (
            event["requestContext"]["http"]["method"] == "POST"
            and event["rawPath"] == "/api/chat"
            and "text/event-stream" in self.headers.get("Accept", "")
        ):
            self._stream_chat(event, owner=owner)
            return

        try:
            response = lambda_function.lambda_handler(event, None)
            if not isinstance(response, dict):
                raise TypeError("response must be a dict")
            status_code = int(response.get("statusCode", 200))
            if not 100 <= status_code <= 599:
                raise ValueError("invalid statusCode")
            response_headers = response.get("headers") or {}
            if not isinstance(response_headers, dict):
                raise TypeError("response headers must be a dict")
            for key, value in response_headers.items():
                if (
                    not isinstance(key, str)
                    or not key
                    or ":" in key
                    or any(ord(ch) <= 32 or ord(ch) == 127 for ch in key)
                    or "\r" in str(value)
                    or "\n" in str(value)
                ):
                    raise ValueError("invalid response header")
            body = response.get("body", "")
            if response.get("isBase64Encoded"):
                try:
                    body = base64.b64decode(body)
                except Exception:
                    body = b""
            elif isinstance(body, str):
                body = body.encode("utf-8")
            elif not isinstance(body, bytes):
                body = b""
        except lambda_function.OrbitError as exc:
            self._write_json(exc.status, {"error": str(exc)}, close=True)
            return
        except Exception:
            self._write_json(500, {"error": "요청을 처리하지 못했습니다."}, close=True)
            return
        no_body = status_code in (204, 304) or (100 <= status_code < 200)
        try:
            self.send_response(status_code)
            for key, value in response_headers.items():
                if key.lower() not in ("content-length", "transfer-encoding", "connection"):
                    self.send_header(key, str(value))
            if not no_body:
                self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body and not no_body:
                self.wfile.write(body)
        except OSError:
            self.close_connection = True

    do_GET = _dispatch
    do_POST = _dispatch
    do_PUT = _dispatch
    do_DELETE = _dispatch
    do_OPTIONS = _dispatch


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    server.serve_forever()
