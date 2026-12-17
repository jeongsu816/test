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
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | 문제 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-002-FUNC-001 → test_p2_gold_price_drops_under_ten_won | 문제 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-003-FUNC-001 → test_p3_line_amount_and_total | 문제 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`(공용) · `catalog/templatetags/member.py:discount_rate` | T-PRICING-004-FUNC-001 → test_p4_banner_matches_applied_rate | 문제 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | 문제 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py` · `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `templates/partials/header_extra.html` · `bakery/settings.py`(공용) | T-PRICING-006-REG-001 → test_g1_five_screens_follow_the_setting | 문제 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` | T-PRICING-007-REG-001 → test_g2_one_setting_read_and_no_hardcoding | 문제 2 · G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` | T-PICKUP-001-FUNC-001 → test_ok_accept_saves_reservation_and_notification | 문제 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours | 문제 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_two_hours_ahead | 문제 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_within_seven_days | 문제 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 문제 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_capacity | 문제 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | 문제 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_days_accepted | 문제 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day | 문제 3 · C2 |
| F-PRICING-008 | 주문하면 장바구니가 비워지고 주문 줄이 저장된다 | `catalog/shop_views.py:order_create` | T-PRICING-008-FUNC-001 → test_o1_order_clears_cart_and_saves_lines | 문제 2 · O1 |
| F-PICKUP-010 | 예약 현황 표는 그날 예약 합계와 하루 한도를 보여 주고, 합계가 한도를 넘으면 「한도 초과」로 표시한다 | `reservations/status.py:daily_status` · `templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → test_st_status_table_total_and_over | 문제 3 · ST |
| F-PICKUP-011 | 휴무 요일은 영업시간 · 한도보다 앞서 안내하고, 수량 · 날짜 범위보다는 뒤에 안내한다 | `reservations/views.py:reservation_new` | T-PICKUP-011-REG-001 → test_c3_closed_weekday_priority_among_rules | 문제 3 · C3 |
| 공용 | 모든 화면이 실행하는 코드 | `templates/base.html` · `templates/partials/header_extra.html` · `templates/partials/nav_extra.html` · `catalog/context_processors.py:member` · `bakery/settings.py` · `bakery/urls.py` · `bakery/diagnostics.py`(미들웨어) | 전부 | — |
