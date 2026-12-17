# 문제 1 원인 분석 — 상품 목록이 상품 수에 비례해 느려진다

코드는 고치지 않았다. 읽은 순서: 요청 주소 → 뷰 → 템플릿 → 모델.

## 1. 왜 느린가 (N+1)

### 따라간 길

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — 상품만 가져온다. `select_related` · `prefetch_related` 없음 |
| 뷰 | `catalog/views.py:33` | `?category=`가 있으면 `get_object_or_404(Category, ...)` 1번 |
| 뷰 | `catalog/views.py:37` | `category_nav()` 1번(종류별 개수를 `annotate`로 한 번에 셈) |
| 템플릿 | `templates/catalog/product_list.html:5` | `products|length`가 상품 쿼리를 실행하고 결과를 캐시한다 → 아래 `for`는 같은 결과를 재사용(추가 쿼리 없음) |
| 템플릿 | `product_list.html:17~28` | 상품 한 줄마다 아래 다섯 곳에서 DB를 다시 친다 |
| 모델 | `catalog/models.py:52~68` | 속성 세 개가 호출될 때마다 새 쿼리를 보낸다 |

### 상품 한 줄이 쓰는 쿼리

| 템플릿 | 코드 | 쿼리 |
|---|---|---|
| `product_list.html:20` | `product.category.name` — 상품을 가져올 때 종류를 같이 가져오지 않았다 | 1 |
| `product_list.html:23` | `product.ingredient_names` → `models.py:54` `self.ingredients.order_by("name")` | 1 |
| `product_list.html:24` | `product.stock_total` → `models.py:62` `self.stocks.filter(store__is_open=True).aggregate(...)` | 1 |
| `product_list.html:27` (조건식) | `product.rating_summary == '리뷰 없음'` → `models.py:68` `self.reviews.filter(...).aggregate(...)` | 1 |
| `product_list.html:27` (출력) | `product.rating_summary` — 같은 속성을 한 번 더 부른다. 속성이라 캐시가 없다 | 1 |
| | 합계 | **5** |

### 코드로 계산한 쿼리 수 vs 잰 숫자

고정 쿼리: 전체 = 상품 1 + 종류 nav 1 = 2. 종류 선택 = 거기에 종류 조회 1 = 3. (세션은 `settings.py:31` signed cookie라 DB 쿼리 없음)

| 화면 | 코드로 계산 | 잰 값 (`harness/results/1/measure-repro.json`) | 맞나 |
|---|---|---|---|
| 케이크 (20개) | 20×5 + 3 = 103 | 103 | 맞음 |
| 식빵·하드빵 (120개) | 120×5 + 3 = 603 | 603 | 맞음 |
| 전체 (600개) | 600×5 + 2 = 3,002 | 3,002 | 맞음 |

세 값이 정확히 일치하므로 원인으로 본다. 쿼리 수 = 상품 수 × 5 + 고정 2~3. 시간(31 → 176 → 875ms)도 쿼리 수와 같은 비율로 는다.

## 2. 어떻게 고칠까 — 두 방법

둘 다 상품 수와 무관하게 쿼리를 상수(5~6개)로 만든다. 제약 1(한 화면에 모두) · 제약 2(결과를 저장해 두지 않음)를 지킨다: 요청마다 DB에서 다시 읽는다(R7).

| | 방법 A: 뷰에서 계산해 붙인다 | 방법 B: 뷰에서 미리 가져오고, 모델 속성은 가져온 것을 쓰게 한다 |
|---|---|---|
| 내용 | `views.py`가 `annotate`(재고 합 · 별점 합 · 리뷰 수는 서브쿼리)와 재료 `Prefetch`를 붙이고, 템플릿이 그 값을 읽는다 | `views.py`가 `select_related("category")` + `prefetch_related("ingredients", "stocks__store", "reviews")`. `models.py`의 세 속성이 `.all()`로 읽고 파이썬에서 거르고 센다 |
| 바꾸는 파일 | `catalog/views.py` · `templates/catalog/product_list.html` · (별점 형식 R5를 맞추려면 템플릿 필터나 모델 보조 함수까지) 3개 안팎 | `catalog/views.py` · `catalog/models.py` **2개** |
| 화면 값 | R5 반올림(ROUND_HALF_UP)과 「외 N개」 · 「품절」 · 「리뷰 없음」을 템플릿 쪽에 다시 구현해야 해서 같은 규칙이 모델과 뷰에 두 벌이 된다. 한 곳이 어긋나면 목록과 상세의 별점이 달라질 수 있다 | 형식을 만드는 코드가 모델 속성 한 곳에 그대로 있다. 계산 식은 같고 데이터 출처만 DB 재조회 → 미리 가져온 목록으로 바뀐다 |
| 위험 | 서브쿼리 annotate가 복잡하다(여러 관계를 한 번에 join하면 합이 부풀려진다) | 속성이 `.all()`을 쓰므로 `prefetch` 없이 부르면(상품 상세) 예전처럼 쿼리 1번씩 → 값은 같다. 재료 가나다순은 DB `order_by("name")` 대신 파이썬 정렬이 되어, 정렬 기준이 같은지 테스트로 지켜야 한다 |

### 추천: 방법 B

- 파일 2개로 끝나고 템플릿은 그대로라서 「화면에 보이는 값은 그대로」를 지키기 쉽다.
- 규칙(R3 · R4 · R5)을 만드는 코드가 `models.py` 한 곳에 남는다.
- 예상 쿼리: 전체 = 상품 1 + 재료 1 + 재고(+매장 join) 1 + 리뷰 1 + 종류 nav 1 = 5, 종류 선택 = 6. G1의 통과 조건(8개 이하, 상품 5개 → 25개 증가 0)을 만족한다.
- 속성 안에서 재고를 `filter(store__is_open=True)`로 다시 걸면 prefetch가 깨지므로, 파이썬에서 `stock.store.is_open`으로 거른다.

## 3. 어디까지 영향이 가나

### 바꿀 코드를 쓰는 곳 (검색 결과)

| 바꿀 코드 | 쓰는 곳 |
|---|---|
| `Product.ingredient_names` (`models.py:52`) | `product_list.html:23`만. 그 밖에 없음 |
| `Product.stock_total` (`models.py:60`) | `product_list.html:24`만. 상세는 `shop_views.py:25`에서 `stocks`를 직접 조회해 이 속성을 쓰지 않는다 |
| `Product.rating_summary` (`models.py:66`) | `product_list.html:27`(2번) · **`product_detail.html:21`**(상품 상세의 리뷰 제목 옆 평균 별점) |
| `views.product_list` (`views.py:27`) | `urls.py:9` → 목록 화면 하나. `category_nav`는 홈(`views.py:22`)도 쓰지만 이번에 바꾸지 않는다 |

### 함께 영향받는 화면과 기능

- 상품 목록 `/products/` · `?category=<slug>`: 재료(R3) · 재고(R4) · 별점(R5) 칸, 그리고 R1 · R2 · R6 · R7. 쿼리를 바꾸는 뷰이므로 목록 전체가 대상이다.
- 상품 상세 `/products/<slug>/`: `rating_summary`를 같이 쓰므로 리뷰 제목 옆의 평균 별점이 영향을 받는다(prefetch가 없어도 같은 값이 나와야 한다).
- 홈 · 장바구니 · 주문 · 픽업 예약: 바꿀 코드를 쓰지 않는다(홈의 `category_nav` · 예약 화면의 상품 조회는 그대로).

### 지킬 기능 체크리스트(`notes/keep-1.md`)와의 대조

`notes/keep-1.md`에는 지금 예시 한 줄만 있다. 이번 수정이 영향을 주는 아래 기능을 체크리스트에 더해야 한다.

- 규칙 R1~R7 일곱 개(「지킬 기능」 표 R1~R7과 같은 기능) — 특히 ★ 후보: R3 재료 · R4 재고 · R5 별점 · R7 변경 즉시 반영.
- **체크리스트에 없는 기능: 상품 상세의 평균 별점(리뷰 제목 옆).** 새 기능으로 테스트가 필요하다.
- 속성 단위의 경계: 재료 3개 vs 4개, 영업 매장 0 + 휴업 매장 5(품절), 숨김 리뷰만 있는 상품(리뷰 없음), 평균 4.25(→ 4.3).

## 건드리지 않을 것

`catalog/shop_views.py` · `catalog/context_processors.py` · `catalog/templatetags/*` · `templates/catalog/product_detail.html` · `templates/catalog/home.html` · `reservations/*` · `catalog/seeding.py` 등 seed · `bakery/diagnostics.py` · `docs/` · `harness/`의 `.py`.
