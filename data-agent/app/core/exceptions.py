"""统一异常体系与错误码（对应 TDD §12.1）。

HTTP 状态码与业务码同步返回：`code` 字段承载业务码，HTTP 状态码按类别映射
（400→400xx、401→401xx、403→403xx、404→404xx、500→500xx）。
"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorCode:
    OK = 0
    # 400xx 参数 / 业务校验
    VALIDATION_ERROR = 40000
    OLD_PASSWORD_ERROR = 40001
    USERNAME_EXISTS = 40002
    # 401xx 认证
    AUTH_ERROR = 40100
    TOKEN_EXPIRED = 40101
    INVALID_TOKEN = 40102
    # 403xx 权限
    PERMISSION_DENIED = 40300
    ACCOUNT_DISABLED = 40301
    # 404xx 资源
    NOT_FOUND = 40400
    # 500xx 服务
    SERVICE_ERROR = 50000


class AppException(Exception):
    """业务异常基类。子类通过类属性定义 code / http_status / 默认 message。"""

    code: int = ErrorCode.SERVICE_ERROR
    http_status: int = 500
    message: str = "服务内部错误"

    def __init__(self, message: str | None = None):
        if message is not None:
            self.message = message
        super().__init__(self.message)


# ---- 400xx 参数 / 业务校验 ----
class ValidationError(AppException):
    code = ErrorCode.VALIDATION_ERROR
    http_status = 400
    message = "参数校验失败"


class OldPasswordError(AppException):
    code = ErrorCode.OLD_PASSWORD_ERROR
    http_status = 400
    message = "原密码错误"


class UsernameExistsError(AppException):
    code = ErrorCode.USERNAME_EXISTS
    http_status = 400
    message = "用户名已存在"


# ---- 401xx 认证 ----
class AuthError(AppException):
    code = ErrorCode.AUTH_ERROR
    http_status = 401
    message = "用户名或密码错误"


class TokenExpiredError(AppException):
    code = ErrorCode.TOKEN_EXPIRED
    http_status = 401
    message = "令牌已过期"


class InvalidTokenError(AppException):
    code = ErrorCode.INVALID_TOKEN
    http_status = 401
    message = "令牌无效"


# ---- 403xx 权限 ----
class PermissionDeniedError(AppException):
    code = ErrorCode.PERMISSION_DENIED
    http_status = 403
    message = "权限不足"


class AccountDisabledError(AppException):
    code = ErrorCode.ACCOUNT_DISABLED
    http_status = 403
    message = "账号已被禁用"


# ---- 404xx 资源 ----
class NotFoundError(AppException):
    code = ErrorCode.NOT_FOUND
    http_status = 404
    message = "资源不存在"


# ---- 500xx 服务 ----
class ServiceError(AppException):
    code = ErrorCode.SERVICE_ERROR
    http_status = 500
    message = "服务内部错误"


def _json(code: int, message: str, http_status: int) -> JSONResponse:
    return JSONResponse(status_code=http_status, content={"code": code, "message": message, "data": None})


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def _app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        return _json(exc.code, exc.message, exc.http_status)

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        # 取第一条校验错误，去掉 loc 首段（body/query 等），拼接成可读信息
        detail = exc.errors()[0] if exc.errors() else {}
        loc = detail.get("loc", ())
        field = ".".join(str(x) for x in loc[1:])
        msg = detail.get("msg", "参数校验失败")
        message = f"{field}: {msg}" if field else msg
        return _json(ErrorCode.VALIDATION_ERROR, message, 400)

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        # 未匹配路由（404）、方法不允许（405）等，映射为统一结构（code = status * 100）
        return _json(exc.status_code * 100, str(exc.detail), exc.status_code)

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        return _json(ErrorCode.SERVICE_ERROR, "服务内部错误", 500)
