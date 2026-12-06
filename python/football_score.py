from sports_data import fetch, game_lines, naver_games, score_sources, today


def legacy_scoreboard(day):
    rows = fetch("https://sports.news.naver.com/kfootball/schedule/scoreboard",
                 year=day.year, month=day.strftime("%m"), category="kleague",
                 date=day.strftime("%Y%m%d")).json()["scoreboardList"]
    if not isinstance(rows, list):
        raise ValueError("scoreboardList is not an array")
    return game_lines(rows, "gameStatus")


def get_football():
    day = today()
    return score_sources("football", day, ("Naver schedule", lambda: naver_games(day, category="kleague")),
                         ("Naver scoreboard", lambda: legacy_scoreboard(day)))
