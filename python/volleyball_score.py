from sports_data import naver_games, score_sources, today


def get_volleyball():
    day = today()
    return score_sources("volleyball", day, ("Naver", lambda: naver_games(day, super_category="volleyball")))
