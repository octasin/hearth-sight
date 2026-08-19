"""API 认证依赖——防御纵深，叠加于 127.0.0.1 回环绑定之上。

本地回环请求（127.0.0.1 / ::1）直接放行——编辑器页面从 localhost 发起，
无需手动注入 API Key。外部请求需携带 ``X-API-Key`` 请求头。

密钥自动生成并持久化到 ``config/api_key``。首次启动时打印到 stdout，
后续启动从文件读取。
"""

import secrets
from pathlib import Path

from fastapi import Header, HTTPException, Request
from src.infra.paths import paths

_KEY_PATH: Path = paths.root() / "config" / "api_key"


def _load_or_create_key() -> str:
    """读取或创建 API key 文件，返回密钥字符串。"""
    if _KEY_PATH.exists():
        return _KEY_PATH.read_text(encoding="utf-8").strip()
    key = secrets.token_urlsafe(32)
    _KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    _KEY_PATH.write_text(key, encoding="utf-8")
    print(f"[auth] 已生成 API key → {_KEY_PATH}")
    return key


def require_auth(
    request: Request,
    x_api_key: str | None = Header(None, alias="X-API-Key"),
):
    """FastAPI 依赖：本地回环放行，外部请求校验 X-API-Key。"""
    # 本地回环请求直接放行——编辑器页面不需要手动注入 key
    if request.client is not None and request.client.host in ("127.0.0.1", "::1"):
        return
    # 外部请求必须提供有效 key
    expected = _load_or_create_key()
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")
