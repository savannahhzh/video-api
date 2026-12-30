class AppError(Exception):
    """业务异常基类。"""

    def __init__(self, message: str, status_code: int = 400, code: str = "BAD_REQUEST"):
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(message=message, status_code=404, code="NOT_FOUND")


class ConflictError(AppError):
    def __init__(self, message: str = "资源冲突"):
        super().__init__(message=message, status_code=409, code="CONFLICT")


class BadRequestError(AppError):
    def __init__(self, message: str = "请求不符合业务规则"):
        super().__init__(message=message, status_code=400, code="BAD_REQUEST")