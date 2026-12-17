"""문제 1 상품 목록 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
데이터는 notes/keep-1.md 「정답 데이터셋」(입력 → 정답)대로 작게 만든다.
테스트 이름의 첫 토막(r4 …)은 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ProductListTestCase(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 화면이 열리지 않는다")
        return read_rows(response.content)

    def cell(self, product_name, column, url="/products/"):
        rows = by_name(self.rows(url))
        self.assertIn(product_name, rows, f"목록에 「{product_name}」 상품이 없다(보이는 상품 {len(rows)}개)")
        return rows[product_name][column]


class ActiveOnlyTests(ProductListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_products_hidden(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 상품 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        shown = names(self.rows())
        self.assertEqual(len(shown), 5, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(shown)}줄(5줄이어야 한다)")
        self.assertNotIn("중지 상품", shown, "판매 중지 상품이 목록에 보인다")

    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_hidden_in_category_filter(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("케이크 판매", cake)
        make_product("케이크 중지", cake, is_active=False)
        make_product("식빵 판매", bread)
        self.assertEqual(names(self.rows("/products/?category=cake")), ["케이크 판매"], "종류 선택 화면에서 판매 중지 상품이 보이거나 상품이 빠졌다")
        self.assertEqual(names(self.rows("/products/?category=bread")), ["식빵 판매"], "다른 종류 상품이 섞였거나 상품이 빠졌다")


class OrderingTests(ProductListTestCase):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        # 일부러 순서를 어긋나게 등록한다: 종류(식빵 2 먼저, 케이크 1 나중), 상품(호두 롤 먼저, 녹차 롤 나중)
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"], "종류 순서 → 상품명 가나다순이 아니다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_display_order_beats_category_name(self):
        # 종류 이름 가나다순(가 → 나)과 표시 순서(나 먼저)가 반대인 종류 둘
        first = make_category("나 종류", "second-by-name", 1)
        second = make_category("가 종류", "first-by-name", 2)
        make_product("가 상품", second)
        make_product("나 상품", first)
        self.assertEqual(names(self.rows()), ["나 상품", "가 상품"], "종류 이름순이 아니라 표시 순서(display_order)대로여야 한다")


class IngredientsTests(ProductListTestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_shown_in_full(self):
        make_product("재료 셋", self.cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.cell("재료 셋", "ingredients"), "밀가루, 버터, 호두", "재료 3개는 모두 가나다순으로 보이고 「외 …」가 붙지 않아야 한다")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_collapsed(self):
        # 넣은 순서(호두 먼저)와 가나다순이 다르고, 잘려 나가는 재료(호두)가 가나다순 맨 끝이다
        make_product("재료 넷", self.cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        self.assertEqual(self.cell("재료 넷", "ingredients"), "달걀, 밀가루, 버터 외 1개", "재료 4개는 가나다순 3개 + 「외 1개」여야 한다")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_rule_example(self):
        make_product("재료 다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(self.cell("재료 다섯", "ingredients"), "달걀, 밀가루, 버터 외 2개", "재료 5개는 가나다순 3개 + 「외 2개」여야 한다")


class StockTests(ProductListTestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)
        self.main = make_store("본점")
        self.gangnam = make_store("강남점")
        self.suwon = make_store("수원점", is_open=False)

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sum_of_open_stores_only(self):
        # 리뷰도 여러 개 달아, 재고와 리뷰를 함께 읽다가 합이 부풀려지는 실수를 잡는다
        make_product("재고 합", self.cake, stocks=[(self.main, 3), (self.gangnam, 4), (self.suwon, 10)], reviews=[5, 4, 3, (1, True)])
        self.assertEqual(self.cell("재고 합", "stock"), "7개", "영업 매장 3개 + 4개 + 휴업 매장 10개 → 7개(휴업 매장 재고는 뺀다)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_only_is_soldout(self):
        make_product("휴업만", self.cake, stocks=[(self.suwon, 5)])
        self.assertEqual(self.cell("휴업만", "stock"), "품절", "휴업 매장에만 재고 5개 → 품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_zero_plus_closed_is_soldout(self):
        make_product("영업 0", self.cake, stocks=[(self.main, 0), (self.suwon, 5)])
        self.assertEqual(self.cell("영업 0", "stock"), "품절", "영업 매장 재고 0개 + 휴업 매장 5개 → 품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_one_left_is_not_soldout(self):
        make_product("딱 하나", self.cake, stocks=[(self.main, 1), (self.suwon, 5)])
        self.assertEqual(self.cell("딱 하나", "stock"), "1개", "영업 매장 재고 1개 → 1개(품절이 아니다)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_no_stock_rows_is_soldout(self):
        make_product("재고 기록 없음", self.cake)
        self.assertEqual(self.cell("재고 기록 없음", "stock"), "품절", "재고 기록이 없는 상품 → 품절")


class RatingTests(ProductListTestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_without_hidden_rounds_half_up(self):
        make_product("별점 평균", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.cell("별점 평균", "rating"), "4.3 (4)", "보이는 리뷰 4·4·5·4 + 숨김 1점 → 평균 4.25 → 4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_reviews(self):
        make_product("리뷰 0", self.cake)
        self.assertEqual(self.cell("리뷰 0", "rating"), "리뷰 없음", "리뷰 0개 → 리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_only_hidden_reviews(self):
        make_product("숨김만", self.cake, reviews=[(1, True), (2, True)])
        self.assertEqual(self.cell("숨김만", "rating"), "리뷰 없음", "보이는 리뷰가 없고 숨김 리뷰 2개뿐 → 리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        make_product("리뷰 1", self.cake, reviews=[5])
        self.assertEqual(self.cell("리뷰 1", "rating"), "5.0 (1)", "리뷰 1개(5점) → 5.0 (1)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_each_product_has_its_own_rating(self):
        # 상품마다 자기 리뷰만 센다(여러 상품이 섞이지 않는다)
        make_product("별점 A", self.cake, reviews=[5, 5])
        make_product("별점 B", self.cake, reviews=[2])
        make_product("별점 C", self.cake)
        rows = by_name(self.rows())
        got = {name: rows[name]["rating"] for name in ("별점 A", "별점 B", "별점 C")}
        self.assertEqual(got, {"별점 A": "5.0 (2)", "별점 B": "2.0 (1)", "별점 C": "리뷰 없음"}, "상품마다 자기 리뷰의 평균과 개수가 보여야 한다")


class LinkTests(ProductListTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("링크 상품", cake, slug="cake-001")
        make_product("다른 상품", cake, slug="cake-002")
        rows = by_name(self.rows())
        self.assertEqual(rows["링크 상품"]["href"], "/products/cake-001/", "상품명 링크가 /products/<slug>/ 가 아니다")
        self.assertEqual(rows["다른 상품"]["href"], "/products/cake-002/", "다른 상품의 링크가 자기 slug를 가리키지 않는다")
        detail = self.client.get(rows["링크 상품"]["href"])
        self.assertEqual(detail.status_code, 200, "링크를 따라간 상세 화면이 열리지 않는다")
        self.assertContains(detail, "링크 상품", msg_prefix="상세 화면에 그 상품의 이름이 없다")


class FreshnessTests(ProductListTestCase):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        from catalog.models import Stock

        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(self.cell("재고 변경", "stock"), "7개", "바꾸기 전 재고(3 + 4)가 7개로 보여야 한다")
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.assertEqual(self.cell("재고 변경", "stock"), "12개", "본점 재고 3 → 8로 바꾼 뒤 새로 고침 → 12개(8 + 4)여야 한다(예전 값을 보여 준다)")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_on_next_request(self):
        from catalog.models import Review

        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰 변경", cake, reviews=[4, 4])
        self.assertEqual(self.cell("리뷰 변경", "rating"), "4.0 (2)", "바꾸기 전 별점이 4.0 (2)여야 한다")
        Review.objects.create(product=product, rating=1)
        self.assertEqual(self.cell("리뷰 변경", "rating"), "3.0 (3)", "리뷰(1점)를 더한 뒤 새로 고침 → 3.0 (3)이어야 한다(예전 값을 보여 준다)")
        Review.objects.filter(product=product, rating=1).update(is_hidden=True)
        self.assertEqual(self.cell("리뷰 변경", "rating"), "4.0 (2)", "리뷰를 숨긴 뒤 새로 고침 → 4.0 (2)여야 한다(예전 값을 보여 준다)")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_new_product_and_status_change_show_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("처음 상품", cake)
        self.assertEqual(names(self.rows()), ["처음 상품"], "처음에는 상품 1개가 보여야 한다")
        make_product("나중 상품", cake)
        product.is_active = False
        product.save()
        self.assertEqual(names(self.rows()), ["나중 상품"], "상품을 더하고 판매를 중지한 뒤 새로 고침하면 바뀐 목록이 보여야 한다")


class DetailRatingTests(ProductListTestCase):
    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = DETAIL_RATING.search(html)
        self.assertIsNotNone(found, "상세 화면에서 리뷰 제목 옆 별점을 찾지 못했다")
        return " ".join(found.group(1).split())

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake", 1)
        with_reviews = make_product("상세 별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        without = make_product("상세 리뷰 없음", cake)
        self.assertEqual(self.detail_rating(with_reviews), "4.3 (4)", "상세 별점: 4·4·5·4 + 숨김 1점 → 4.3 (4)")
        self.assertEqual(self.detail_rating(without), "리뷰 없음", "상세 별점: 리뷰 0개 → 리뷰 없음")
        rows = by_name(self.rows())
        self.assertEqual(rows["상세 별점"]["rating"], self.detail_rating(with_reviews), "목록과 상세의 별점이 다르다")
        self.assertEqual(rows["상세 리뷰 없음"]["rating"], self.detail_rating(without), "목록과 상세의 별점이 다르다")
