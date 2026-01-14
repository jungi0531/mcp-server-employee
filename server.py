# server.py
# MCP 서버의 핵심 인스턴스를 생성하는 파일
# 모든 도구(tools)들이 이 인스턴스에 등록됩니다

from mcp.server.fastmcp import FastMCP

# FastMCP 인스턴스 생성
# 이름은 MCP 클라이언트에서 서버를 식별하는데 사용됩니다
mcp = FastMCP("server-employee")
