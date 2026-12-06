import unittest
from datetime import date
from unittest.mock import AsyncMock, Mock, patch

import requests

import baseball_score
import football_score
import sports_data
import telegram_bot
import volleyball_score


DAY = date(2025, 7, 19)
GAME = {
    "homeTeamName": "서울", "awayTeamName": "울산",
    "homeTeamScore": 0, "awayTeamScore": 2, "statusInfo": "종료",
    "categoryName": "K리그1",
}


class ScoreSourcesTest(unittest.TestCase):
    def setUp(self):
        sports_data._cache.clear()

    @patch("sports_data.fetch")
    def test_schedule_preserves_zero_and_uses_date(self, fetch):
        fetch.return_value.json.return_value = {"code": 200, "result": {"games": [GAME]}}
        self.assertIn("0 : 2 울산", sports_data.naver_games(DAY, category="kleague"))
        self.assertEqual(fetch.call_args.kwargs["fromDate"], "2025-07-19")

    @patch("sports_data.fetch")
    def test_empty_schedule_is_distinct_from_error(self, fetch):
        fetch.return_value.json.side_effect = [
            {"code": 200, "result": {"games": []}}, {"code": 400},
        ]
        self.assertEqual(sports_data.naver_games(DAY, category="kbo"), sports_data.NO_GAMES)
        with self.assertRaises(ValueError):
            sports_data.naver_games(DAY, category="kbo")

    @patch("football_score.today", return_value=DAY)
    @patch("football_score.fetch")
    @patch("sports_data.fetch", side_effect=requests.Timeout)
    def test_football_uses_existing_scoreboard_when_schedule_times_out(self, _, legacy, __):
        legacy.return_value.json.return_value = {"scoreboardList": [dict(GAME, gameStatus="종료")]}
        self.assertIn("0 : 2 울산", football_score.get_football())

    @patch("baseball_score.today", return_value=DAY)
    @patch("baseball_score.fetch")
    @patch("sports_data.fetch")
    def test_baseball_uses_json_when_official_markup_changes(self, naver, kbo, _):
        kbo.return_value.content = b"<html>changed</html>"
        naver.return_value.json.return_value = {"code": 200, "result": {"games": [GAME]}}
        self.assertIn("0 : 2", baseball_score.get_baseball())

    @patch("baseball_score.fetch")
    def test_kbo_no_game_marker_requires_matching_date(self, fetch):
        fetch.return_value.content = b"""
            <div id="cphContents_cphContents_cphContents_udpRecord">
                <span class="date-txt">2025.07.19</span>
                <div id="cphContents_cphContents_cphContents_pNoGmae"></div>
            </div>"""
        self.assertEqual(baseball_score.kbo_scoreboard(DAY), sports_data.NO_GAMES)
        with self.assertRaises(ValueError):
            baseball_score.kbo_scoreboard(date(2025, 7, 20))

    @patch("volleyball_score.today", return_value=DAY)
    @patch.dict("os.environ", {"VOLLEYBALL_FEED_URL": "https://scores.example/games"})
    @patch("sports_data.fetch")
    def test_independent_volleyball_feed(self, fetch, _):
        fetch.return_value.json.return_value = {"code": 200, "result": {"games": [GAME]}}
        self.assertIn("0 : 2", volleyball_score.get_volleyball())
        fetch.assert_called_once_with("https://scores.example/games", date="2025-07-19")

    @patch("sports_data.time.monotonic", side_effect=[0, 60, 60])
    def test_stale_results_are_labelled_and_never_reused_for_another_day(self, _):
        cached = (("primary", Mock(return_value="last score")),)
        failing = (("primary", Mock(side_effect=ValueError)),)
        self.assertEqual(sports_data.load("scores", DAY, cached), "last score")
        self.assertIn("마지막 확인", sports_data.load("scores", DAY, failing))
        self.assertEqual(sports_data.load("scores", date(2025, 7, 20), failing), sports_data.UNAVAILABLE)


class TelegramTest(unittest.IsolatedAsyncioTestCase):
    async def test_all_replies_even_when_a_sport_is_unavailable(self):
        message = AsyncMock()
        with patch("baseball_score.get_baseball", return_value="야구 점수"), \
             patch("football_score.get_football", return_value=sports_data.UNAVAILABLE), \
             patch("volleyball_score.get_volleyball", return_value="배구 점수"):
            await telegram_bot.all_score(Mock(effective_message=message), None)
        replies = [call.args[0] for call in message.reply_text.await_args_list]
        self.assertEqual(replies, ["야구\n야구 점수", "축구\n" + sports_data.UNAVAILABLE, "배구\n배구 점수"])
