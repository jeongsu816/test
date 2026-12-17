# 기능 · 코드 · 테스트 매핑

- 기능 ID(`F-…`) · 그 기능을 만드는 코드(`파일:함수`) · 그 기능을 지키는 테스트 ID(`T-…`)와 테스트 함수 이름을 한 줄로 잇는다. ID 규칙은 `CLAUDE.md` 「ID 규칙」을 따른다.
- 「공용」 행 = 모든 화면이 실행하는 코드다. 이 파일이 바뀌면 영향 범위가 전체이므로 테스트를 전부 돌린다. 「공용」 행은 ID 검사가 건너뛴다.
- 테스트 칸 형식: `T-… → 테스트 함수 이름`. 여럿이면 `<br>`로 나눈다.
- 선별 실행: `manage.py test <라벨>` 또는 `manage.py test <앱> -k <이름 일부>`(예: `-k test_r4`). 마지막에는 늘 `check.py all`.
- 검증 기준 번호 칸은 `문제 N · 번호` 꼴이다(`catalog/tests/ids.py`가 문제 번호를 읽는다).
- 문제 1 테스트는 baseline-1 뒤라 주석에 ID가 없다. ID 검사는 문제 1 행의 주석 대조만 면제한다.
- 이 표는 수정이 생길 때마다 메인 대화가 고쳐 적는다(두 담당은 직접 쓰지 않는다).

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_inactive_products_hidden<br>T-CATALOG-001-FUNC-002 → test_r1_inactive_hidden_in_category_filter | 문제 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name<br>T-CATALOG-002-FUNC-002 → test_r2_display_order_beats_category_name | 문제 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_shown_in_full<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_collapsed<br>T-CATALOG-003-FUNC-003 → test_r3_five_ingredients_rule_example | 문제 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_sum_of_open_stores_only<br>T-CATALOG-004-FUNC-002 → test_r4_closed_store_only_is_soldout<br>T-CATALOG-004-FUNC-003 → test_r4_open_zero_plus_closed_is_soldout<br>T-CATALOG-004-FUNC-004 → test_r4_one_left_is_not_soldout<br>T-CATALOG-004-FUNC-005 → test_r4_no_stock_rows_is_soldout | 문제 1 · R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_average_without_hidden_rounds_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_no_reviews<br>T-CATALOG-005-FUNC-003 → test_r5_only_hidden_reviews<br>T-CATALOG-005-FUNC-004 → test_r5_single_review<br>T-CATALOG-005-FUNC-005 → test_r5_each_product_has_its_own_rating | 문제 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/urls.py` · `catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 문제 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_on_next_request<br>T-CATALOG-007-FUNC-003 → test_r7_new_product_and_status_change_show_on_next_request | 문제 1 · R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/shop_views.py:product_detail` · `catalog/models.py:Product.rating_summary` · `templates/catalog/product_detail.html` | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_matches_list | 문제 1 · R8 |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-009-REG-001 → test_g1_query_count_independent_of_product_count | 문제 1 · G1 |
| 공용 | 모든 화면이 실행하는 코드 | `templates/base.html` · `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` · `catalog/context_processors.py:member` · `bakery/settings.py` · `bakery/urls.py` · `bakery/diagnostics.py`(미들웨어) | 전부 | — |
