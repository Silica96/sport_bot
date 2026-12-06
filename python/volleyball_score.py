from sports_data import fetch, game_lines, naver_games, score_sources, today


def kovo_games(day):
    body = fetch("https://user-api.kovo.co.kr/mains/games/schedules").json()
    if body["result"]["status"] != 200 or not isinstance(body["payload"], list):
        raise ValueError("invalid KOVO schedule")
    games = []
    for row in body["payload"]:
        if row["gameDate"] != day.isoformat():
            continue
        active_set = row["currentSet"]
        finished = bool(row["endTime"])
        status = "종료" if finished else (f"{active_set}세트" if active_set else row["startTime"])
        games.append({
            "homeTeamName": row["homeTeam"]["name"], "awayTeamName": row["awayTeam"]["name"],
            "homeTeamScore": row["homeTeam"]["score"] if finished or active_set else None,
            "awayTeamScore": row["awayTeam"]["score"] if finished or active_set else None,
            "statusInfo": status,
        })
    if not games:
        # KOVO's homepage is a rolling window, not a complete daily schedule.
        raise ValueError("no KOVO games for requested date")
    return game_lines(games, "statusInfo")


def get_volleyball():
    day = today()
    return score_sources("volleyball", day, ("KOVO", lambda: kovo_games(day)),
                         ("Naver", lambda: naver_games(day, super_category="volleyball")))
