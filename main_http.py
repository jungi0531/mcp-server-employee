# main_http.py
# 원격 접속을 위한 HTTP/SSE 서버
# worldbank GDP 서버의 main_http.py 패턴을 따릅니다

from server import mcp
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
import uvicorn

# 도구 임포트 (main.py와 동일)
import tools.api

# 헬스체크 엔드포인트
async def ping(request):
    return JSONResponse({"ok": True, "status": "running"})

# Starlette 앱 생성
app = Starlette(routes=[
    Route("/ping", ping),  # 서버 상태 확인용
])

# MCP 서버를 /mcp 경로에 마운트
# 최종 URL: http://127.0.0.1:8000/mcp
app.mount("/mcp", mcp.streamable_http_app())

if __name__ == "__main__":
    # 0.0.0.0으로 바인딩하면 외부에서도 접속 가능
    # 127.0.0.1은 로컬에서만 접속 가능
    uvicorn.run(
        app,
        host="0.0.0.0",  # 모든 네트워크 인터페이스에서 접속 허용
        port=8000,
        log_level="info"
    )
