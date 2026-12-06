import re

from app.models import Survey, SurveyStatus, SurveyType
from app.utils.time import is_expired

RAW_HEADERS = {
    "Content-Security-Policy": (
        "sandbox allow-scripts allow-forms allow-popups "
        "allow-modals allow-downloads allow-popups-to-escape-sandbox"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Cache-Control": "no-cache",
}


def prepare_public_html(html: str) -> str:
    """让网页里的链接/表单默认在新标签页打开。

    外部站点（例如百度）通常会设置 X-Frame-Options / frame-ancestors
    拒绝被 iframe 嵌入。给用户 HTML 注入 <base target="_blank"> 后，
    链接会在新的顶层标签页打开，而不是把 iframe 导航过去。
    不修改 URL 解析规则；相对链接仍然需要用户改写成完整 URL。
    """
    if not html:
        return html
    if re.search(r"<base\b[^>]*\btarget\s*=", html, flags=re.IGNORECASE):
        return html

    base_tag = '<base target="_blank">'
    head_match = re.search(r"<head\b[^>]*>", html, flags=re.IGNORECASE)
    if head_match:
        index = head_match.end()
        return html[:index] + base_tag + html[index:]

    html_match = re.search(r"<html\b[^>]*>", html, flags=re.IGNORECASE)
    if html_match:
        index = html_match.end()
        return html[:index] + base_tag + html[index:]

    return base_tag + html


def is_publicly_available(survey: Survey) -> bool:
    return survey.status == SurveyStatus.published and not is_expired(survey.closes_at)


def is_webpage(survey: Survey) -> bool:
    return survey.type == SurveyType.webpage
