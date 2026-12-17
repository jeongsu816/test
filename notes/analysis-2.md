# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

- 자료: `docs/request-2.md` · `docs/rules-2.md` · `notes/problems.md` 「요청 2」 · `harness/CONTRACT-2.md` 「문제 기록」
- 코드는 읽기만 했다. 금액은 코드에서 읽은 식으로 python 계산해 맞췄고, 15%로 덮어써서 화면을 돌려 보지는 않았다(추측으로 표시).

## 결론

골드 회원가를 화면마다 따로 계산한다. 장바구니(`catalog/shop_views.py:70`)만 `정가 × 0.9`를 10원 단위로 **반올림**해서 3,920원이 나오고, 상세 · 목록 · 주문은 10원 미만을 **버려서** 3,910원이 나온다. 장바구니 · 주문 · 배너는 설정 `MEMBER_DISCOUNT_RATES`(`bakery/settings.py:69`)를 읽지 않는다.

## 1. 요청 주소 → 뷰 → 템플릿 → 계산

| 화면 | 주소 → 뷰 | 템플릿 | 금액을 만드는 코드 | 설정을 읽나 |
|---|---|---|---|---|
| 목록 | `/products/` → `catalog/views.py:product_list` | `product_list.html:22` `member_price` 필터 | `catalog/templatetags/member.py:16-18` `price*(100-rate)//100`, 10원 미만 버림 | O (`member.py:16`) |
| 상세 | `/products/<slug>/` → `shop_views.py:14 product_detail` | `product_detail.html:9` | `shop_views.py:17-19` 같은 식을 뷰에 다시 씀 | O (`shop_views.py:17`) |
| 장바구니 | `/cart/` → `shop_views.py:59 cart_view` | `cart.html:13,15,20` | `shop_views.py:70` `Decimal(price*0.9).quantize(1E1, ROUND_HALF_UP)` | **X** (0.9 하드코딩) |
| 주문 | POST `/order/` → `shop_views.py:79 order_create` → `order_complete` | `order_complete.html:12,14,19` (저장된 `OrderLine.unit_price`) | `shop_views.py:92` `int(price*0.9)//10*10` | **X** |
| 헤더 배너 | 모든 화면(`base.html:57` → `header_extra.html`) | `header_extra.html:11` 「골드 회원 10% 할인」 문구 직접 입력 | 없음 | **X** |

## 2. 후보별 계산 — 호두 깜빠뉴 정가 4,350원, 골드 10%

`4350 × 0.9 = 3915.0`(float이 정확히 3915).

| 후보 | 식 | 결과 | 잰 값과 비교 |
|---|---|---|---|
| 상세 · 목록 | 4350×90//100 = 3915 → 3915 − 3915%10 | **3,910원** | 일치 |
| 주문 | int(3915.0)=3915 → 3915//10×10 | **3,910원**, 2개 7,820원 | 일치 |
| 장바구니 | 3915 → quantize(1E1, ROUND_HALF_UP): 3910과 3920의 한가운데라 올림 | **3,920원**, 2개 7,840원 | 일치 |
| 배너 | 문구 직접 입력 | 「골드 회원 10% 할인」 | 일치 |

- 버린 후보: 「장바구니가 설정을 잘못 읽는다」 — 장바구니는 설정을 읽지 않는다.
- 어긋나는 값은 끝자리가 정확히 5인 경우다(3,915). 2,990원은 2,691이라 반올림해도 2,690으로 같다.
- 주문이 장바구니 값을 쓰지 않고 따로 다시 계산하므로(`shop_views.py:87-97`) 주문과 장바구니도 어긋날 수 있다.

## 3. 할인율을 15%로 바꾸려면 고칠 곳: 4곳

| # | 위치 | 내용 | 15% 때 따라가나 |
|---|---|---|---|
| 1 | `bakery/settings.py:69` | 설정값 10 → 15 (운영팀이 바꾼다 — 제약 3) | 설정 자체 |
| 2 | `catalog/shop_views.py:70` | 장바구니 `0.9` 하드코딩 | X |
| 3 | `catalog/shop_views.py:92` | 주문 `0.9` 하드코딩 | X |
| 4 | `templates/partials/header_extra.html:11` | 배너 「10%」 문구 | X |

- 설정 1곳 + 설정을 따르지 않는 코드 3곳 = 4곳. 15%로 덮어쓰면 목록 · 상세는 따라가고 장바구니 · 주문 · 배너는 안 따라간다(코드로 읽은 결과).
- 설정을 읽는 두 곳(`shop_views.py:17-19`, `member.py:16-18`)은 10원 버림 식이 중복이다. 제약 2와 재현 G2(설정 참조 1곳)를 지키려면 이 중복도 정리해야 해서, 이를 세면 5곳이다.

## 4. 고칠 방법 두 가지

| 기준 | 방법 A: `member.py`의 한 함수로 모으기 | 방법 B: 새 `catalog/pricing.py`로 옮기기 |
|---|---|---|
| 내용 | `member_price`가 유일한 계산 위치, `discount_rate(tier)` 추가. 상세 · 장바구니 · 주문 뷰가 `member_price`를 부른다. 배너는 `{% load member %}` 뒤 `{{ member_tier\|discount_rate }}%` | `pricing.py`에 계산을 두고 뷰 · 필터 · context processor가 import |
| 제약 1~4 | 충족(설정 참조 1곳, 끝자리 규칙은 한 곳) | 충족 |
| 화면 값 | 3,910원 · 7,820원 · 「골드 회원 10% 할인」 그대로 | 같음 |
| 바꿀 파일 | **3개**: `shop_views.py` · `templatetags/member.py` · `header_extra.html` | **5개**: `pricing.py`(새) · `shop_views.py` · `member.py` · `context_processors.py` · `header_extra.html` |
| 위험 | 뷰가 templatetags를 import하는 구조가 어색함. 배너가 `{% load member %}`에 의존 | 파일이 많고 새 파일이라 `[범위]`의 「수정 파일」에 들어 있어야 함 |

**추천: 방법 A** (화면 값을 지키면서 파일이 적다). 수정 뒤 설정 참조 1곳 · 하드코딩 0곳이 될 것으로 본다(추측: 아직 고치지 않았다). `harness/problems/p2_member_price.py`의 `APP_CODE`에 `catalog/pricing.py`가 이미 적혀 있어 하네스가 방법 B 구조를 염두에 둔 듯하다(추측).

## 5. 범위와 영향

- 수정 파일: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py` · `catalog/context_processors.py` · `catalog/views.py` · `templates/catalog/*.html` · `catalog/models.py` · `reservations/` 전체 · `docs/` · `harness/` · 테스트
- 함께 영향받는 화면: 상품 목록(`member_price` 필터 공유) · 상품 상세 · 장바구니 · 주문 완료 · 모든 화면의 헤더 배너
- 주문은 `OrderLine`에 저장하므로 이미 만들어진 주문은 영향이 없다.
- **지킬 기능 체크리스트(`keep-2.md`)에 없는 기능**: 「주문하면 장바구니가 비워지고 주문 줄이 저장된다」(`shop_views.py:85-101`). `order_create`를 고칠 때 깨질 수 있으므로 테스트로 지켜야 한다.
- `keep-2.md`의 예시 줄 F-PRICING-001은 「일반 등급에는 모든 화면에서 정가가 보인다」(P1)인데, 그 아래 정답 데이터셋에 골드 3,910원 줄이 있어 P2와 겹친다. 정리는 사람이 정한다.
