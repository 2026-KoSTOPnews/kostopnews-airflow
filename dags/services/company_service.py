from typing import List

from core.database import get_db_connection
from core.keywords import COMPANY_KEYWORDS_2

# -------------------------
# DB에 저장된 기업 로드
# -------------------------
def load_companies():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, aliases
                FROM companies
            """)

            companies = {}

            for cid, name, aliases in cur.fetchall():
                companies[name] = {
                    "id": cid,
                    "aliases": aliases or [name]
                }

    return companies

# -------------------------
# 뉴스 기사 & 기업 매칭
# -------------------------
def extract_companies(articles, companies):
    if not articles:
        return []

    results = []

    for article in articles:
        text = (article["title"] + " " + article.get("content", "")).lower()

        matches = []

        for company_name, info in companies.items():
            score = calculate_company_score(
                text=text,
                aliases=info["aliases"],
                keywords=COMPANY_KEYWORDS_2.get(info["id"])
            )

            if score >= 0.65:
                matches.append({
                    "company_id": info["id"],
                    "score": score,
                })

        results.append({
            "article": {
                "title": article["title"],
                "link": article["link"],
                "content": article.get("content", ""),
                "source": article.get("source")
            },
            "matches": matches
        })

    return results

# -------------------------
# 키워드 매칭 점수 계산
# -------------------------
def calculate_company_score(text: str, aliases: List[str], keywords: dict = None) -> float:
    text = text.lower()

    # 1. 기업명 및 별칭 직접 매칭
    if any(alias.lower() in text for alias in aliases):
        return 1.0

    # 2. 간접 매칭
    score = 0.0

    if keywords:
        matched_products = {
            k for k in keywords["products"]
            if k.lower() in text
        }

        matched_business = {
            k for k in keywords["business"]
            if k.lower() in text
        }

        # 제품 키워드 매칭
        if matched_products:
            score += 0.25
            score += min(len(matched_products) - 1, 2) * 0.1

        # 사업 키워드 매칭
        if matched_business:
            score += 0.25
            score += min(len(matched_business) - 1, 2) * 0.1

        # 제품과 사업 키워드가 모두 매칭된 경우 추가 점수
        if matched_products and matched_business:
            score += 0.1

        # 제품 또는 사업 키워드가 매칭된 경우에만 추가 점수 계산
        if matched_products or matched_business:

            # 관련 활동 키워드
            context_keywords = [
                "실적", "투자", "증설", "계약",
                "공급", "수주", "출시", "생산",
                "판매", "수출"
            ]

            if any(k in text for k in context_keywords):
                score += 0.05

            # 주가 관련 키워드
            price_keywords = [
                "주가", "급등", "급락", "상승", "하락"
            ]

            if any(k in text for k in price_keywords):
                score += 0.05

    return min(score, 1.0)