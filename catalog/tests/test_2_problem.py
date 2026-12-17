"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 정답으로 옮겨 적지 않는다.
테스트 이름의 첫 토막(c1 · g1 · g2)은 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다. 형식은 CLAUDE.md 「테스트 표준」을 따른다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class CartPriceTests(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # Given: 정가 4,350원 호두 깜빠뉴
        product = make_product("호두 깜빠뉴", make_category("빵"), price=4350, slug="walnut-campagne")
        # When: 골드 회원이 2개를 담아 상세 → 장바구니 → 주문을 본다
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} ≠ 상세 회원가 {seen['detail']}")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} ≠ 주문 금액 {seen['order_total']}")


class FollowSettingTests(TestCase):
    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_five_screens_follow_the_setting(self):
        # Given: 정가 4,350원 상품, 테스트 안에서만 골드 할인율을 15%로 덮어쓴다
        product = make_product("호두 깜빠뉴", make_category("빵"), price=4350, slug="walnut-campagne")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 회원이 2개를 담아 다섯 곳(목록 · 상세 · 장바구니 · 주문 · 헤더 배너)을 본다
            report = follow_report(screen_prices(self.client, product.slug, quantity=2, tier="gold"))
        # Then: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원 · 「골드 회원 15% 할인」을 다섯 곳 모두 따른다(5/5)
        for screen, (follows, shown) in report.items():
            with self.subTest(screen=screen):
                self.assertTrue(follows, f"{screen}이 15%를 따르지 않는다(보인 값 {shown}) — {describe_follow(report)}")


class SourceTests(TestCase):
    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_one_setting_read_and_no_hardcoding(self):
        # Given: 앱 코드(catalog/의 .py · templates/의 .html)
        # When: 설정 참조와 할인 숫자 · 문구를 적은 곳을 찾는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조가 {len(found['setting_reads'])}곳이다(1곳이어야 한다): {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"할인 숫자 · 문구를 직접 적은 곳이 {len(found['literals'])}곳이다(0곳이어야 한다): {found['literals']}")
