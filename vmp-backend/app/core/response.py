"""统一响应工具函数

提供标准化的 API 响应格式：
    {
        "success": true,
        "code": "OK",
        "message": "success",
        "data": <payload>
    }
"""
from typing import Any, Optional

from fastapi.responses import JSONResponse


def success_response(
    data: Any = None,
    message: str = "success",
    code: str = "OK",
    status_code: int = 200,
) -> dict:
    """
    返回标准成功响应字典。

    大多数路由直接 return success_response(data) 即可，FastAPI
    会自动将 dict 序列化为 JSON。

    Args:
        data: 业务数据，可以是任意可序列化对象。
        message: 人类可读的响应信息。
        code: 业务状态码字符串（成功时统一为 "OK"）。
        status_code: HTTP 状态码（默认 200，通常不需要修改）。

    Returns:
        标准格式字典。
    """
    return {
        "success": True,
        "code": code,
        "message": message,
        "data": data,
    }


def error_response(
    message: str,
    code: str = "ERROR",
    data: Any = None,
    status_code: int = 400,
) -> JSONResponse:
    """
    返回标准错误响应（JSONResponse 对象，携带 HTTP 状态码）。

    通常业务错误由 BizError 异常处理器统一处理；
    此函数用于需要手动构造错误响应的少数场景。

    Args:
        message: 错误描述。
        code: 错误业务码。
        data: 附带数据（通常为 None）。
        status_code: HTTP 状态码。

    Returns:
        JSONResponse 对象。
    """
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "code": code,
            "message": message,
            "data": data,
        },
    )
