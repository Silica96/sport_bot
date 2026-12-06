import logging
import os
import time
from datetime import datetime, timezone
from threading import Lock
from zoneinfo import ZoneInfo

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from team_utils import translate_team_name

NAVER = "https://api-gw.sports.naver.com"
KST = ZoneInfo("Asia/Seoul")
NO_GAMES = "오늘 경기가 없습니다."
UNAVAILABLE = "스포츠 데이터를 일시적으로 조회할 수 없습니다. 잠시 후 다시 시도해 주세요."
logger = logging.getLogger(__name__)
_cache = {}
_cache_lock = Lock()


def today():
    return datetime.now(KST).date()


def fetch(url, **params):
    retry = Retry(total=1, connect=1, read=1, status=1,
                  status_forcelist=(429, 500, 502, 503, 504),
                  respect_retry_after_header=False)
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retry))
        response = session.get(url, params=params, timeout=(3, 5), headers={
            "User-Agent": "sport_bot/1.0",
            "Referer": "https://sports.naver.com/",
        })
        response.raise_for_status()
        return response


def naver_rows(url, field, **params):
    payload = fetch(url, **params).json()
    if payload.get("code") != 200:
        raise ValueError("upstream reported an error")
    rows = payload["result"][field]
    if not isinstance(rows, list):
        raise ValueError(f"{field} is not an array")
    return rows


def game_lines(rows, status_field):
    lines = []
    for row in rows:
        home = translate_team_name(required_text(row["homeTeamName"]))
        away = translate_team_name(required_text(row["awayTeamName"]))
        status = required_text(row[status_field])
        home_score = score_text(row["homeTeamScore"])
        away_score = score_text(row["awayTeamScore"])
        lines.append(f"{status}    {home} {home_score} : {away_score} {away}")
    return "\n".join(lines) or NO_GAMES


def required_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty text")
    return value.strip()


def score_text(value):
    if value is None or value in ("", "-"):
        return "-"
    if type(value) is int and value >= 0:
        return str(value)
    if isinstance(value, str) and value.isdecimal():
        return value
    raise ValueError("invalid score")


def naver_games(day, *, category=None, super_category=None):
    category_filter = {"categoryId": category} if category else {"superCategoryId": super_category}
    rows = naver_rows(
        f"{NAVER}/schedule/games", "games", fields="basic,categoryName,statusNum",
        fromDate=day.isoformat(), toDate=day.isoformat(), size=500, **category_filter,
    )
    if super_category == "volleyball":
        rows = [row for row in rows if row["categoryName"] != "배구기타"]
    return game_lines(rows, "statusInfo")


def score_sources(sport, day, *providers):
    # An independent feed can be enabled without changing or rebuilding the bot.
    feed = os.environ.get(f"{sport.upper()}_FEED_URL")
    if feed:
        providers = (("configured feed", lambda: game_lines(
            naver_rows(feed, "games", date=day.isoformat()), "statusInfo"
        )), *providers)
    return load(sport, day, providers)


def load(key, period, providers, stale_seconds=21600):
    with _cache_lock:
        entry = _cache.get(key)
    if entry and entry[0] == period and time.monotonic() - entry[1] < 30:
        return entry[3]

    for provider, get_data in providers:
        try:
            message = required_text(get_data())
        except (requests.RequestException, KeyError, IndexError, AttributeError, TypeError, ValueError) as error:
            logger.warning("%s lookup failed via %s (%s)", key, provider, type(error).__name__)
            continue
        with _cache_lock:
            _cache[key] = (period, time.monotonic(), datetime.now(timezone.utc), message)
        return message

    if entry and entry[0] == period and time.monotonic() - entry[1] <= stale_seconds:
        checked = entry[2].astimezone(KST).strftime("%m/%d %H:%M")
        return f"⚠️ 실시간 조회 지연 · 마지막 확인 {checked} KST\n{entry[3]}"
    return UNAVAILABLE
