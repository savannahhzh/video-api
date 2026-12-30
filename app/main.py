# 负责将各个业务模块组合起来。

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.database import initialize_database

from app.routers.projects import router as projects_router
from app.routers.videos import router as videos_router
from app.exceptions import AppError



@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Video Manager API",
    description="视频项目管理接口",
    lifespan=lifespan,
)



# 再注册全局异常处理器
@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,      # 保留 detail 兼容 FastAPI 习惯
            "code": exc.code,           # 额外给前端提供稳定错误码（类似前端 axios 拦截器判 code）
        }
    )


# 它的作用是将我们定义好的子路由注册到FastAPI主应用。
app.include_router(projects_router)
app.include_router(videos_router)

@app.get("/health")
def health():
    return {"status": "ok"}