from sports_data import NAVER, load, naver_rows, required_text, today
from team_utils import translate_team_name


def fetch_kfootball_team_stats():
    year = today().year

    def rankings():
        teams = naver_rows(f"{NAVER}/statistics/categories/kleague/seasons/{year}/teams", "seasonTeamStats")
        return "\n".join(
            f"{translate_team_name(required_text(team['teamName']))} "
            f"(승점: {team['points']}, {team['wins']}승, {team['draws']}무, {team['losses']}패)"
            for team in teams
        ) or f"{year}년 K리그 순위 데이터가 아직 없습니다."

    return load("kleague rank", year, (("Naver", rankings),), stale_seconds=172800)
