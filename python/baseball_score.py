from bs4 import BeautifulSoup

from sports_data import NO_GAMES, fetch, naver_games, required_text, score_sources, today
from team_utils import translate_team_name


def kbo_scoreboard(day):
    response = fetch("https://www.koreabaseball.com/Schedule/ScoreBoard.aspx")
    soup = BeautifulSoup(response.content, "html.parser")
    board = soup.select_one("#cphContents_cphContents_cphContents_udpRecord")
    if board is None:
        raise ValueError("KBO scoreboard container is missing")
    board_date = board.select_one(".date-txt")
    if board_date is None or board_date.get_text(strip=True).split("(")[0] != day.strftime("%Y.%m.%d"):
        raise ValueError("KBO scoreboard date does not match")
    left = board.select("p.leftTeam")
    right = board.select("p.rightTeam")
    flags = board.select("strong.flag")
    if not len(left) == len(right) == len(flags):
        raise ValueError("incomplete KBO scoreboard")
    if not flags and board.select_one("[id$=_pNoGmae]"):
        return NO_GAMES
    if not flags:
        raise ValueError("KBO scoreboard has no verifiable games")

    def team(side):
        return translate_team_name(required_text(side.select_one("strong.teamT").get_text()))

    def score(side):
        return side.select_one("em.score").get_text(strip=True) or "-"

    return "\n".join(f"{flag.get_text(strip=True)}    {team(a)} {score(a)} : {score(b)} {team(b)}"
                     for flag, a, b in zip(flags, left, right))


def get_baseball():
    day = today()
    return score_sources("baseball", day, ("KBO", lambda: kbo_scoreboard(day)),
                         ("Naver", lambda: naver_games(day, category="kbo")))
