from sports_data import NAVER, load, naver_rows, required_text, today
from team_utils import translate_team_name


def fetch_kbo_team_stats_single_line():
    year = today().year

    def rankings():
        teams = naver_rows(f"{NAVER}/statistics/categories/kbo/seasons/{year}/teams", "seasonTeamStats")
        return "\n".join(
            f"{translate_team_name(required_text(team['teamName']))} "
            f"({team['winGameCount']}승, {team['drawnGameCount']}무, {team['loseGameCount']}패, {team['gameBehind']})"
            for team in teams
        ) or f"{year}년 KBO 순위 데이터가 아직 없습니다."

    return load("kbo rank", year, (("Naver", rankings),), stale_seconds=172800)
