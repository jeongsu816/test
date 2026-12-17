"""문제 2 회원가 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
데이터는 notes/keep-2.md 「정답 데이터셋」(입력 → 정답)대로 작게 만든다.
테스트 이름의 첫 토막(p2 …)은 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다. 형식은 CLAUDE.md 「테스트 표준」을 따른다.

장바구니 단가는 4,350원 골드에서 지금 틀리게 나온다(알려진 버그 → 재현 테스트 C1). 그래서 4,350원의
장바구니 단가는 여기서 확인하지 않고, 지금 맞게 나오는 값(5,000원 · 일반 등급)으로 장바구니 화면을 지킨다.
"""

from django.test import TestCase

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices, set_tier


class BasicTierTests(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # (등급, 정가, 수량, 확인할 화면 → 정답)
        rows = [
            ("basic", 4350, 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원", "banner": ""}),
            ("gold", 4350, 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", 2995, 3, {"cart_unit": "2,995원", "cart_line": "8,985원", "cart_total": "8,985원", "order_total": "8,985원", "banner": ""}),
        ]
        for tier, price, quantity, expected in rows:
            with self.subTest(tier=tier, price=price, quantity=quantity):
                # Given: 정가 price인 상품
                product = make_product("호두 깜빠뉴", make_category("빵"), price=price)
                # When: tier 등급으로 목록 · 상세 · 장바구니 · 주문을 차례로 본다
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
                # Then: 화면마다 규칙(P1 · P2)으로 계산한 글자가 보인다
                for screen, text in expected.items():
                    self.assertEqual(seen[screen], text, f"{tier} 등급 · 정가 {price:,}원 × {quantity}: {screen} 화면에 「{seen[screen]}」이 보인다(「{text}」이어야 한다)")


class GoldPriceTests(TestCase):
    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_drops_under_ten_won(self):
        # 정가 → 정답: 4,350 × 90 ÷ 100 = 3,915 → 3,910 / 5,000 → 4,500 / 2,990 × 90 ÷ 100 = 2,691 → 2,690
        for price, expected in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:
            with self.subTest(price=price):
                # Given: 정가 price인 상품
                product = make_product("호두 깜빠뉴", make_category("빵"), price=price)
                # When: 골드 회원으로 목록 · 상세 · 주문을 본다
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")
                # Then: 목록 · 상세의 회원가와 주문 단가가 규칙으로 계산한 값이다
                for screen in ("list", "detail", "order_unit"):
                    self.assertEqual(seen[screen], expected, f"정가 {price:,}원: {screen} 화면에 「{seen[screen]}」이 보인다(「{expected}」이어야 한다)")


class LineAndTotalTests(TestCase):
    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        # (담는 상품 [(정가, 수량)], 장바구니 합계 또는 None, 주문 금액)
        # 4,350원 골드 장바구니는 알려진 버그(C1)라 확인하지 않는다(None).
        rows = [
            ([(4350, 2)], None, "7,820원"),  # 3,910 × 2
            ([(4350, 2), (5000, 1)], None, "12,320원"),  # 3,910 × 2 + 4,500 × 1
            ([(5000, 3)], "13,500원", "13,500원"),  # 4,500 × 3
        ]
        for lines, cart_total, order_total in rows:
            with self.subTest(lines=lines):
                # Given: 골드 회원이 상품을 장바구니에 담는다
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for price, quantity in lines:
                    product = make_product("호두 깜빠뉴", make_category("빵"), price=price)
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                # When: 장바구니를 보고 주문한다
                cart = self.client.get("/cart/")
                order = self.client.post("/order/", follow=True)
                # Then: 장바구니 합계(확인할 때만)와 주문 금액이 규칙으로 계산한 값이다
                if cart_total is not None:
                    self.assertContains(cart, cart_total, msg_prefix=f"장바구니 {lines}: 합계 「{cart_total}」이 보이지 않는다")
                    self.assertContains(cart, "4,500원", msg_prefix="장바구니 단가 4,500원이 보이지 않는다")
                self.assertContains(order, order_total, msg_prefix=f"주문 완료 {lines}: 주문 금액 「{order_total}」이 보이지 않는다")


class BannerTests(TestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_matches_applied_rate(self):
        # 설정 그대로(골드 10%) → 「골드 회원 10% 할인」이 헤더가 있는 모든 화면에 보인다
        product = make_product("호두 깜빠뉴", make_category("빵"), price=4350)
        for url in ("/", "/products/", f"/products/{product.slug}/", "/cart/"):
            with self.subTest(url=url):
                # Given: 골드 등급 회원
                set_tier(self.client, "gold")
                # When: 화면을 연다
                response = self.client.get(url)
                # Then: 헤더 배너에 할인율 10%가 적혀 있다
                self.assertContains(response, "골드 회원 10% 할인", msg_prefix=f"{url}: 배너 문구가 없거나 할인율이 다르다")


class OrderFlowTests(TestCase):
    # 기능: 주문하면 장바구니가 비워지고 주문 줄이 저장된다 (O1) · F-PRICING-008 · T-PRICING-008-FUNC-001
    def test_o1_order_clears_cart_and_saves_lines(self):
        # 골드, 4,350원 2개 → 주문 1건 · 주문 줄 1개(단가 3,910원 · 줄 금액 7,820원) · 장바구니 비어 있음
        # Given: 골드 회원이 4,350원 상품 2개를 담았다
        product = make_product("호두 깜빠뉴", make_category("빵"), price=4350)
        set_tier(self.client, "gold")
        self.client.post(f"/cart/add/{product.slug}/", {"quantity": 2})
        # When: 주문한다
        self.client.post("/order/", follow=True)
        cart = self.client.get("/cart/")
        # Then: 주문과 주문 줄이 하나씩 저장되고 장바구니는 비어 있다
        self.assertEqual(Order.objects.count(), 1, "주문이 1건 저장되어야 한다")
        lines = list(OrderLine.objects.values_list("unit_price", "line_total", "quantity"))
        self.assertEqual(lines, [(3910, 7820, 2)], f"주문 줄(단가 · 줄 금액 · 수량)이 {lines}로 저장됐다")
        self.assertContains(cart, "장바구니가 비어 있습니다.", msg_prefix="주문 뒤에도 장바구니에 상품이 남아 있다")
