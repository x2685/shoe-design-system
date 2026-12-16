"""轻量 JSON HTTP 客户端（标准库实现，避免为两个接口引入额外依赖）。"""
import json
import time
import urllib.error
import urllib.request
from typing import Dict, Optional


class HttpClientError(RuntimeError):
    """HTTP 请求失败，保留状态码与响应体，便于上层给出可读提示。"""

    def __init__(self, message: str, status: Optional[int] = None, body: str = ""):
        super().__init__(message)
        self.status = status
        self.body = body


def post_json(
    url: str,
    payload: Dict,
    *,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 60,
) -> Dict:
    """发送 JSON POST 请求并解析 JSON 响应。"""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "shoe-design/0.5",
    }
    request_headers.update(headers or {})

    request = urllib.request.Request(
        url, data=data, headers=request_headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "ignore")[:1000]
        except OSError:
            pass
        raise HttpClientError(
            f"HTTP {exc.code}：{body or exc.reason}", exc.code, body
        ) from exc
    except urllib.error.URLError as exc:
        raise HttpClientError(f"网络请求失败：{exc.reason}") from exc
    except TimeoutError as exc:
        raise HttpClientError("网络请求超时") from exc

    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HttpClientError(f"响应不是合法 JSON：{raw[:200]}") from exc


def download_bytes(url: str, *, timeout: int = 60, retries: int = 2) -> bytes:
    """下载二进制内容；临时图片 URL 可能短暂失败，做少量重试。"""
    last_error: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "shoe-design/0.5"}
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
    raise HttpClientError(f"图片下载失败：{last_error}")
