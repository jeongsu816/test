"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
데이터는 notes/keep-3.md 「정답 데이터셋」(입력 → 정답)대로 만든다. 지금 시각은 2026-12-01(화) 14:00 서울로 고정한다.
테스트 이름의 첫 토막(ok · rp2 …)은 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
날짜: 12-01(화) 12-02(수) 12-03(목) 12-04(금) 12-05(토) 12-06(일) 12-07(월) 12-08(화) 12-09(수) 12-14(월).
월요일 · 일요일 픽업은 이번에 고칠 휴무 요일 판단(재현 테스트 C1 · C3)이 걸려 있어 여기서 쓰지 않는다.
형식은 CLAUDE.md 「테스트 표준」을 따른다(도우미 없이 본문에 Given / When / Then을 나눈다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

SLUG = "walnut-campagne"
DONE = re.compile(r"^예약 완료: 확인 번호 P\d{5}$")
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


class PickupTestCase(TestCase):
    def setUp(self):
        self.enterContext(frozen_now("2026-12-01 14:00"))
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug=SLUG)


class AcceptTests(PickupTestCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accept_saves_reservation_and_notification(self):
        for date, time, qty in [("2026-12-02", "11:00", 2)]:
            with self.subTest(date=date, time=time, qty=qty):
                # Given: 영업 중인 본점, 판매 중인 호두 깜빠뉴, 예약이 하나도 없다
                # When: 수요일 11:00에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, qty, date, time)
                # Then: 「예약 완료」 · 예약 1건 · 알림 1건
                self.assertRegex(result["message"], DONE, f"수요일 11:00 2개 → 「{result['message']}」(예약 완료여야 한다)")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "예약 1건과 알림 1건이 저장돼야 한다")


class HoursTests(PickupTestCase):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours(self):
        for time, expected in [("19:30", True), ("19:31", MSG_HOURS), ("08:00", True), ("07:59", MSG_HOURS)]:
            with self.subTest(time=time):
                # Given: 영업시간 08:00~20:00인 본점, 수요일 2개
                before = saved_counts()["reservations"]
                # When: 그 시각에 예약한다
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", time)
                added = saved_counts()["reservations"] - before
                # Then: 19:30 · 08:00은 받고, 19:31 · 07:59는 안내로 거절한다
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"수요일 {time} → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"수요일 {time} → 예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"수요일 {time} → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"수요일 {time} → 거절인데 예약 {added}건이 저장됐다")


class LeadTimeTests(PickupTestCase):
    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_ahead(self):
        for time, expected in [("16:00", True), ("15:59", MSG_LEAD)]:
            with self.subTest(time=time):
                # Given: 지금은 12-01(화) 14:00
                before = saved_counts()["reservations"]
                # When: 오늘 그 시각에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", time)
                added = saved_counts()["reservations"] - before
                # Then: 16:00(정확히 2시간 뒤)은 받고 15:59는 안내로 거절한다
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"지금 14:00일 때 {time} → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"지금 14:00일 때 {time} → 예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"지금 14:00일 때 {time} → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"지금 14:00일 때 {time} → 거절인데 예약 {added}건이 저장됐다")


class DateRangeTests(PickupTestCase):
    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_within_seven_days(self):
        for date, expected in [("2026-12-08", True), ("2026-12-09", MSG_DAYS), ("2026-11-30", MSG_DAYS)]:
            with self.subTest(date=date):
                # Given: 지금은 12-01(화) 14:00
                before = saved_counts()["reservations"]
                # When: 그 날짜 11:00에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, 2, date, "11:00")
                added = saved_counts()["reservations"] - before
                # Then: 12-08(7일째)은 받고, 12-09(8일째) · 어제(11-30)는 안내로 거절한다
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"{date} 11:00 → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"{date} 11:00 → 예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"{date} 11:00 → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"{date} 11:00 → 거절인데 예약 {added}건이 저장됐다")


class QuantityTests(PickupTestCase):
    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        for qty, expected in [(1, True), (10, True), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=qty):
                # Given: 수요일 11:00, 한도 20개(기본)
                before = saved_counts()["reservations"]
                # When: 그 수량을 예약한다
                result = reserve(self.client, self.store, SLUG, qty, "2026-12-02", "11:00")
                added = saved_counts()["reservations"] - before
                # Then: 1 · 10개는 받고, 0 · 11개는 안내로 거절한다
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"{qty}개 → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"{qty}개 → 예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"{qty}개 → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"{qty}개 → 거절인데 예약 {added}건이 저장됐다")


class CapacityTests(PickupTestCase):
    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_capacity(self):
        # (먼저 있던 예약의 날짜, 이번 예약의 날짜, 이번 수량, 정답) — 먼저 있던 예약은 11:00에 10개, 한도 12개
        rows = [
            ("2026-12-02", "2026-12-02", 2, True),  # 10 + 2 = 12, 한도를 딱 채운다
            ("2026-12-03", "2026-12-03", 3, "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."),  # 10 + 3 = 13, 한 칸 넘는다
            ("2026-12-05", "2026-12-04", 10, True),  # 다른 날의 예약은 세지 않는다
        ]
        for earlier_date, date, qty, expected in rows:
            label = f"먼저 {earlier_date} 10개, 이번 {date} 11:00 {qty}개"
            with self.subTest(earlier=earlier_date, date=date, quantity=qty):
                # Given: 본점 호두 깜빠뉴 하루 한도 12개, 먼저 11:00에 10개가 예약돼 있다
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                first = reserve(self.client, self.store, SLUG, 10, earlier_date, "11:00")
                self.assertTrue(first["ok"], f"준비 예약(10개)이 받아지지 않았다: {first['message']}")
                before = saved_counts()["reservations"]
                # When: 11:00에 qty개를 더 예약한다
                result = reserve(self.client, self.store, SLUG, qty, date, "11:00")
                added = saved_counts()["reservations"] - before
                # Then: 한도를 딱 채우면 받고, 넘으면 남은 수량을 안내하고 거절한다
                if expected is True:
                    self.assertRegex(result["message"], DONE, f"{label} → 「{result['message']}」(예약 완료여야 한다)")
                    self.assertEqual(added, 1, f"{label} → 예약 {added}건 저장(1건이어야 한다)")
                else:
                    self.assertEqual(result["message"], expected, f"{label} → 「{result['message']}」(「{expected}」여야 한다)")
                    self.assertEqual(added, 0, f"{label} → 거절인데 예약 {added}건이 저장됐다")


class PriorityTests(PickupTestCase):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # (날짜, 시각, 수량, 정답) — 수량(RP5) → 날짜 범위(RP4) → 휴무(RP1) → 영업시간(RP2) → 2시간(RP3) → 한도(RP6)
        # 휴무(RP1)가 앞서는 쌍(휴무 > 영업시간 · 한도)은 지금 코드의 요일 번호 오류에 걸려 재현 테스트(C3)에서 다룬다.
        rows = [
            ("2026-12-09", "11:00", 11, MSG_QUANTITY),  # 수량 · 날짜 범위 → 수량
            ("2026-12-14", "11:00", 2, MSG_DAYS),  # 날짜 범위(8일 뒤) · 월요일 휴무 → 날짜 범위
            ("2026-12-09", "07:00", 2, MSG_DAYS),  # 날짜 범위 · 영업시간 → 날짜 범위
            ("2026-12-01", "07:00", 2, MSG_HOURS),  # 영업시간 · 2시간 → 영업시간
            ("2026-12-01", "15:30", 10, MSG_LEAD),  # 2시간 · 한도(16:00의 10개 + 10 > 12) → 2시간
        ]
        for date, time, qty, expected in rows:
            label = f"{date} {time} {qty}개"
            with self.subTest(date=date, time=time, quantity=qty):
                # Given: 본점 호두 깜빠뉴 한도 12개, 오늘 16:00에 10개가 이미 있다
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                if not Reservation.objects.exists():
                    self.assertTrue(reserve(self.client, self.store, SLUG, 10, "2026-12-01", "16:00")["ok"], "준비 예약이 받아지지 않았다")
                before = saved_counts()["reservations"]
                # When: 규칙을 둘 이상 어기는 값으로 예약한다
                result = reserve(self.client, self.store, SLUG, qty, date, time)
                added = saved_counts()["reservations"] - before
                # Then: 우선순위가 가장 높은 안내 하나만 보이고 아무것도 저장하지 않는다
                self.assertEqual(result["message"], expected, f"{label} → 「{result['message']}」(「{expected}」여야 한다)")
                self.assertEqual(added, 0, f"{label} → 거절인데 예약 {added}건이 저장됐다")


class StatusTableTests(PickupTestCase):
    # 기능: 예약 현황 표는 그날 예약 합계와 하루 한도를 보여 주고, 합계가 한도를 넘으면 「한도 초과」로 표시한다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_status_table_total_and_over(self):
        # (날짜, 저장할 예약 [(시각, 수량)], 화면 날짜 칸, 합계 칸, 상태 칸) — 한도 12개. 시각이 달라도 같은 날이면 더한다
        rows = [
            ("2026-12-02", [("11:00", 2), ("12:00", 3)], "12-02(수)", "5개", "정상"),
            ("2026-12-03", [("11:00", 12)], "12-03(목)", "12개", "정상"),
            ("2026-12-04", [("11:00", 10), ("12:00", 3)], "12-04(금)", "13개", "한도 초과"),
        ]
        for date, saved, date_label, total, state in rows:
            with self.subTest(date=date):
                # Given: 본점 호두 깜빠뉴 하루 한도 12개, 그날 예약이 저장돼 있다
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                for time, qty in saved:
                    Reservation.objects.create(
                        store=self.store, product=self.product, quantity=qty, pickup_at=at(f"{date} {time}"), created_at=at("2026-12-01 14:00")
                    )
                # When: 예약 화면을 연다
                html = self.client.get("/reservations/new/").content.decode("utf-8")
                shown = re.findall(
                    r'data-col="date">(.*?)</td>.*?data-col="total">(.*?)</td>\s*<td[^>]*data-col="limit">(.*?)</td>\s*<td[^>]*data-col="state">(.*?)</td>',
                    html,
                    flags=re.S,
                )
                row = next((r for r in shown if r[0].strip() == date_label), None)
                # Then: 예약 현황 표에 그 날짜의 합계 · 한도 12개 · 상태가 보인다
                self.assertIsNotNone(row, f"예약 현황 표에 {date_label} 줄이 없다(보이는 줄 {[r[0].strip() for r in shown]})")
                seen = (row[1].strip(), row[2].strip(), re.sub(r"<[^>]+>", "", row[3]).strip())
                self.assertEqual(seen, (total, "12개", state), f"{date_label} → 합계·한도·상태 {seen}(규칙: {(total, '12개', state)})")
