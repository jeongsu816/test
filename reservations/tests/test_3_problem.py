"""문제 3 픽업 예약 — 재현 테스트(알려진 버그: 고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값(월요일 예약 완료 등)을 베끼지 않는다.
지금 시각은 2026-12-01(화) 14:00 서울로 고정한다. 날짜: 12-05(토) 12-06(일) 12-07(월) 12-08(화).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

SLUG = "walnut-campagne"
DONE = re.compile(r"^예약 완료: 확인 번호 P\d{5}$")


class ClosedWeekdayTests(TestCase):
    def setUp(self):
        self.enterContext(frozen_now("2026-12-01 14:00"))
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.other = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        closed = "선택한 날({}요일)은 {} 휴무일입니다."
        # (매장, 날짜, 정답) — 본점은 월요일 휴무, 강남점은 일요일 휴무
        rows = [
            ("본점", "2026-12-07", closed.format("월", "본점")),  # 월요일: 거절
            ("본점", "2026-12-06", True),  # 일요일: 받는다
            ("본점", "2026-12-08", True),  # 화요일: 받는다
            ("강남점", "2026-12-06", closed.format("일", "강남점")),  # 일요일: 거절
            ("강남점", "2026-12-05", True),  # 토요일: 받는다
        ]
        for store_name, date, expected in rows:
            with self.subTest(store=store_name, date=date):
                # Given: 휴무 요일이 설정된 매장
                store = self.store if store_name == "본점" else self.other
                before = saved_counts()["reservations"]
                # When: 그 날짜 11:00에 2개를 예약한다
                result = reserve(self.client, store, SLUG, 2, date, "11:00")
                added = saved_counts()["reservations"] - before
                # Then: 휴무 요일은 휴무 안내로 거절하고 저장 0건, 아닌 요일은 예약 완료
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"{store_name} {date} → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"{store_name} {date} → 예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"{store_name} {date} → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"{store_name} {date} → 거절인데 예약 {added}건이 저장됐다")


class DailyTotalTests(TestCase):
    def setUp(self):
        self.enterContext(frozen_now("2026-12-01 14:00"))
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        # (날짜, 12:00에 예약할 수량, 정답) — 11:00에 10개가 이미 있다, 한도 12개
        rows = [
            ("2026-12-02", 3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."),  # 10 + 3 = 13: 거절
            ("2026-12-03", 2, True),  # 10 + 2 = 12: 한도를 딱 채운다
        ]
        for date, qty, expected in rows:
            with self.subTest(date=date, quantity=qty):
                # Given: 그날 11:00에 10개가 이미 예약돼 있다
                self.assertTrue(reserve(self.client, self.store, SLUG, 10, date, "11:00")["ok"], "준비 예약(10개)이 받아지지 않았다")
                before = saved_counts()["reservations"]
                # When: 같은 날 12:00에 qty개를 예약한다
                result = reserve(self.client, self.store, SLUG, qty, date, "12:00")
                added = saved_counts()["reservations"] - before
                # Then: 합계가 한도를 넘으면 남은 수량 안내로 거절하고 저장 0건, 딱 채우면 예약 완료
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"11:00 10개 + 12:00 {qty}개 → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"11:00 10개 + 12:00 {qty}개 → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"거절인데 예약 {added}건이 저장됐다")


class ClosedWeekdayPriorityTests(TestCase):
    def setUp(self):
        self.enterContext(frozen_now("2026-12-01 14:00"))
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=1)

    # 기능: 휴무 요일은 영업시간 · 한도보다 앞서 안내하고, 수량 · 날짜 범위보다는 뒤에 안내한다 (C3) · F-PICKUP-011 · T-PICKUP-011-REG-001
    def test_c3_closed_weekday_priority_among_rules(self):
        closed = "선택한 날(월요일)은 본점 휴무일입니다."
        # (날짜, 시각, 수량, 정답, 설명) — 본점 월요일 휴무, 하루 한도 1개
        rows = [
            ("2026-12-07", "19:45", 2, closed, "휴무 + 영업시간 밖 → 휴무"),
            ("2026-12-07", "11:00", 2, closed, "휴무 + 한도 초과(2 > 1) → 휴무"),
            ("2026-12-07", "11:00", 11, "한 번에 1~10개까지 예약할 수 있습니다.", "수량 + 휴무 → 수량"),
            ("2026-12-14", "11:00", 2, "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.", "날짜 범위 + 휴무 → 날짜 범위"),
        ]
        for date, time, qty, expected, label in rows:
            with self.subTest(case=label):
                # Given: 월요일이 휴무인 본점, 하루 한도 1개
                before = saved_counts()["reservations"]
                # When: 규칙을 둘 이상 어기는 예약을 요청한다
                result = reserve(self.client, self.store, SLUG, qty, date, time)
                added = saved_counts()["reservations"] - before
                # Then: 우선순위가 가장 높은 안내 하나만 보이고 저장 0건
                self.assertEqual(result["message"], expected, f"{label} → 「{result['message']}」(「{expected}」여야 한다)")
                self.assertEqual(added, 0, f"{label} → 거절인데 예약 {added}건이 저장됐다")
