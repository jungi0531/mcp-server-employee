# tools/api.py
# World Bank API를 사용하여 고용 관련 데이터를 조회하는 도구
# worldbank GDP 서버의 패턴을 따라 httpx로 실제 API 호출을 수행합니다

import httpx
from typing import Dict, Any
from server import mcp

# World Bank Employment Indicators
# SL.AGR.EMPL.ZS - Employment in agriculture (% of total employment)
# SL.IND.EMPL.ZS - Employment in industry (% of total employment)
# SL.SRV.EMPL.ZS - Employment in services (% of total employment)


async def fetch_worldbank_indicator(country: str, year: int, indicator: str) -> Dict[str, Any]:
    """
    World Bank API에서 특정 지표 데이터를 가져오는 헬퍼 함수

    Args:
        country: ISO 2- or 3-letter code (e.g., 'US', 'KR')
        year: Four-digit year (>=1960)
        indicator: World Bank indicator code

    Returns:
        API 응답 데이터 또는 에러
    """
    code = country.strip().upper()
    url = (
        f"https://api.worldbank.org/v2/country/{code}"
        f"/indicator/{indicator}?date={year}:{year}&format=json"
    )

    async with httpx.AsyncClient(headers={"User-Agent": "mcp-employment-server/1.0"}) as client:
        resp = await client.get(url, timeout=20.0)

    if resp.status_code != 200:
        return {"error": f"World Bank request failed: HTTP {resp.status_code}", "api": url}

    data = resp.json()
    records = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list) else []
    entry = records[0] if records else None

    return {
        "entry": entry,
        "url": url,
        "country_code": code,
        "year": year,
        "indicator": indicator
    }


@mcp.tool()
async def get_employment_by_sector(country: str, year: int) -> Dict[str, Any]:
    """
    특정 국가와 연도의 섹터별 고용 데이터를 조회합니다.
    Services, Agriculture, Industry 세 섹터의 고용 비율(%)을 반환합니다.

    Args:
        country: ISO 2- or 3-letter code (e.g., 'US', 'KR', 'IN')
        year: Four-digit year (>=1960)

    Returns:
        섹터별 고용 비율 정보. 데이터가 없으면 메시지 반환.
    """
    # 입력값 검증 (worldbank GDP 패턴)
    if not (2 <= len(country.strip()) <= 3):
        return {"error": "country must be ISO-2 or ISO-3 code (e.g., 'US', 'KR')."}
    if not (1960 <= int(year) <= 2100):
        return {"error": "year must be between 1960 and 2100."}

    # 세 가지 섹터의 데이터를 병렬로 가져오기
    indicators = {
        "agriculture": "SL.AGR.EMPL.ZS",
        "industry": "SL.IND.EMPL.ZS",
        "services": "SL.SRV.EMPL.ZS"
    }

    results = {}
    errors = []

    # 각 섹터별로 데이터 조회
    for sector, indicator_code in indicators.items():
        result = await fetch_worldbank_indicator(country, year, indicator_code)

        if "error" in result:
            errors.append(f"{sector}: {result['error']}")
            continue

        entry = result.get("entry")
        if entry and entry.get("value") is not None:
            results[sector] = {
                "percentage": entry.get("value"),
                "indicator": indicator_code,
                "country": (entry.get("country") or {}).get("value", country.upper()),
            }
        else:
            results[sector] = {
                "percentage": None,
                "message": f"No data available for {sector}",
                "indicator": indicator_code
            }

    # 에러가 있으면 반환
    if errors and not results:
        return {
            "error": "Failed to fetch employment data",
            "details": errors,
            "country": country.upper(),
            "year": year
        }

    # 성공 응답 구성
    country_name = None
    if results:
        for sector_data in results.values():
            if "country" in sector_data:
                country_name = sector_data["country"]
                break

    return {
        "country": country_name or country.upper(),
        "countryCode": country.upper(),
        "year": int(year),
        "employment": {
            "agriculture": {
                "percentage": results.get("agriculture", {}).get("percentage"),
                "description": "Employment in agriculture (% of total employment)",
                "indicator": "SL.AGR.EMPL.ZS"
            },
            "industry": {
                "percentage": results.get("industry", {}).get("percentage"),
                "description": "Employment in industry (% of total employment)",
                "indicator": "SL.IND.EMPL.ZS"
            },
            "services": {
                "percentage": results.get("services", {}).get("percentage"),
                "description": "Employment in services (% of total employment)",
                "indicator": "SL.SRV.EMPL.ZS"
            }
        },
        "source": "World Bank Open Data",
        "note": "Percentages may not sum to 100% due to rounding or data collection methods"
    }


@mcp.tool()
async def get_agriculture_employment(country: str, year: int) -> Dict[str, Any]:
    """
    특정 국가와 연도의 농업 섹터 고용 비율을 조회합니다.

    Args:
        country: ISO 2- or 3-letter code (e.g., 'US', 'KR', 'IN')
        year: Four-digit year (>=1960)

    Returns:
        농업 섹터 고용 비율 (% of total employment)
    """
    # 입력값 검증
    if not (2 <= len(country.strip()) <= 3):
        return {"error": "country must be ISO-2 or ISO-3 code."}
    if not (1960 <= int(year) <= 2100):
        return {"error": "year must be between 1960 and 2100."}

    result = await fetch_worldbank_indicator(country, year, "SL.AGR.EMPL.ZS")

    if "error" in result:
        return result

    entry = result.get("entry")
    if not entry or entry.get("value") is None:
        return {
            "message": f"No agriculture employment data for {country.upper()} in {year}.",
            "countryCode": country.upper(),
            "year": year,
            "indicator": "SL.AGR.EMPL.ZS",
            "api": result.get("url")
        }

    return {
        "country": (entry.get("country") or {}).get("value", country.upper()),
        "countryCode": country.upper(),
        "year": int(year),
        "sector": "Agriculture",
        "employmentPercentage": entry.get("value"),
        "indicator": "SL.AGR.EMPL.ZS",
        "description": "Employment in agriculture (% of total employment)",
        "source": "World Bank Open Data",
        "api": result.get("url")
    }


@mcp.tool()
async def get_industry_employment(country: str, year: int) -> Dict[str, Any]:
    """
    특정 국가와 연도의 산업 섹터 고용 비율을 조회합니다.

    Args:
        country: ISO 2- or 3-letter code (e.g., 'US', 'KR', 'IN')
        year: Four-digit year (>=1960)

    Returns:
        산업 섹터 고용 비율 (% of total employment)
    """
    # 입력값 검증
    if not (2 <= len(country.strip()) <= 3):
        return {"error": "country must be ISO-2 or ISO-3 code."}
    if not (1960 <= int(year) <= 2100):
        return {"error": "year must be between 1960 and 2100."}

    result = await fetch_worldbank_indicator(country, year, "SL.IND.EMPL.ZS")

    if "error" in result:
        return result

    entry = result.get("entry")
    if not entry or entry.get("value") is None:
        return {
            "message": f"No industry employment data for {country.upper()} in {year}.",
            "countryCode": country.upper(),
            "year": year,
            "indicator": "SL.IND.EMPL.ZS",
            "api": result.get("url")
        }

    return {
        "country": (entry.get("country") or {}).get("value", country.upper()),
        "countryCode": country.upper(),
        "year": int(year),
        "sector": "Industry",
        "employmentPercentage": entry.get("value"),
        "indicator": "SL.IND.EMPL.ZS",
        "description": "Employment in industry (% of total employment)",
        "source": "World Bank Open Data",
        "api": result.get("url")
    }


@mcp.tool()
async def get_services_employment(country: str, year: int) -> Dict[str, Any]:
    """
    특정 국가와 연도의 서비스 섹터 고용 비율을 조회합니다.

    Args:
        country: ISO 2- or 3-letter code (e.g., 'US', 'KR', 'IN')
        year: Four-digit year (>=1960)

    Returns:
        서비스 섹터 고용 비율 (% of total employment)
    """
    # 입력값 검증
    if not (2 <= len(country.strip()) <= 3):
        return {"error": "country must be ISO-2 or ISO-3 code."}
    if not (1960 <= int(year) <= 2100):
        return {"error": "year must be between 1960 and 2100."}

    result = await fetch_worldbank_indicator(country, year, "SL.SRV.EMPL.ZS")

    if "error" in result:
        return result

    entry = result.get("entry")
    if not entry or entry.get("value") is None:
        return {
            "message": f"No services employment data for {country.upper()} in {year}.",
            "countryCode": country.upper(),
            "year": year,
            "indicator": "SL.SRV.EMPL.ZS",
            "api": result.get("url")
        }

    return {
        "country": (entry.get("country") or {}).get("value", country.upper()),
        "countryCode": country.upper(),
        "year": int(year),
        "sector": "Services",
        "employmentPercentage": entry.get("value"),
        "indicator": "SL.SRV.EMPL.ZS",
        "description": "Employment in services (% of total employment)",
        "source": "World Bank Open Data",
        "api": result.get("url")
    }
