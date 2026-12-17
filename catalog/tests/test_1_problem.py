"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

목록을 한 번 열 때의 쿼리 수가 상품 수와 무관해야 한다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.models import Store
from catalog.tests.factories import make_products

MAX_QUERIES = 8


class QueryCountTests(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200, "/products/ 화면이 열리지 않는다")
        return len(captured.captured_queries), response.content.count(b"data-product=")

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        made = make_products(5)
        few_queries, few_rows = self.count_queries()
        make_products(20, category=made[0].category, stores=list(Store.objects.order_by("id")))
        many_queries, many_rows = self.count_queries()
        self.assertEqual((few_rows, many_rows), (5, 25), f"화면에 보이는 상품이 {few_rows}개 · {many_rows}개다(5개 · 25개여야 한다)")
        growth = many_queries - few_queries
        self.assertEqual(
            growth, 0,
            f"상품 5개 → 쿼리 {few_queries}개, 상품 25개 → 쿼리 {many_queries}개({growth}개 증가)",
        )
        self.assertLessEqual(
            many_queries, MAX_QUERIES,
            f"상품 25개 → 쿼리 {many_queries}개(최대 {MAX_QUERIES}개여야 한다)",
        )
