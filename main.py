    # main.py
# MCP 서버의 진입점(entry point)
# 서버 인스턴스를 가져와서 도구들을 임포트하고 서버를 실행합니다

from server import mcp

# 도구들을 임포트하면 @mcp.tool() 데코레이터가 자동으로 도구를 등록합니다
import tools.api

# 서버 실행
if __name__ == "__main__":
    # stdio 모드로 MCP 서버 실행 (표준 입출력 사용)
    mcp.run()
