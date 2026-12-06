import requests

from sports_data import game_lines, naver_games, score_sources, today


def league_games(day):
    response = requests.post(
        "https://www.kleague.com/getScheduleList.do",
        json={"leagueId": "1", "year": str(day.year), "month": day.strftime("%m")},
        timeout=(3, 5),
    )
    response.raise_for_status()
    body = response.json()
    if str(body["resultCode"]) != "200" or not isinstance(body["data"]["scheduleList"], list):
        raise ValueError("invalid K League schedule")
    games = []
    for row in body["data"]["scheduleList"]:
        if row["gameDate"] != day.strftime("%Y.%m.%d"):
            continue
        status = row["gameStatus"]
        finished = row["endYn"] == "Y" or status == "FE"
        label = "종료" if finished else ("진행 중" if status else row["gameTime"])
        games.append(dict(row, statusInfo=label,
                          homeTeamScore=row["homeGoal"] if finished or status else None,
                          awayTeamScore=row["awayGoal"] if finished or status else None))
    return game_lines(games, "statusInfo")


def get_football():
    day = today()
    return score_sources("football", day, ("K League", lambda: league_games(day)),
                         ("Naver", lambda: naver_games(day, category="kleague")))
