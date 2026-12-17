# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

- 자료: `docs/request-3.md` · `docs/rules-3.md` · `notes/problems.md` 「요청 3」 · `harness/CONTRACT-3.md` 「문제 기록」
- 코드를 읽어 따라간 결과다. 고쳐서 돌려 보지는 않았다(추측은 따로 표시).

## 결론

서로 다른 두 원인이 `reservations/views.py`의 `reservation_new` 한 함수 안에 있다. (1) 휴무 요일 비교가 서로 다른 요일 번호 체계를 견준다. (2) 하루 합계를 같은 날이 아니라 같은 시각으로 모은다. 한쪽을 고쳐도 다른 쪽은 남는다.

## 1. 요청 주소 → 화면

| 단계 | 파일:줄 | 하는 일 |
|---|---|---|
| 주소 | `bakery/urls.py:5` → `reservations/urls.py:8` | `/reservations/new/` → `views.reservation_new` |
| 입력 해석 | `reservations/views.py:30-39` | 매장 · 상품 · 수량 · 날짜 · 시각 |
| 시각 만들기 | `views.py:42` | `pickup_at = make_aware(combine(날짜, 시각))` |
| 규칙 판단 | `views.py:47-70` | if/elif 사슬: RP5 → RP4 → **RP1(51줄)** → RP2 → RP3 → **RP6(63-70줄)** |
| 거절 | `views.py:72-75` | 안내 하나만 보여 주고 저장하지 않는다 |
| 저장 · 알림 | `views.py:78-84` | 예약 1건 + 알림 1건 |
| 화면 | `templates/reservations/new.html:5` | `error`를 그대로 보여 준다 |
| 예약 현황 표 | `reservations/status.py:15-40` → `_status.html:29-37` | 표시용. 판단은 여기서 하지 않는다 |
| 설정 데이터 | `reservations/models.py:14` · `reservations/seeding.py:12-21` | 휴무 요일 0=월 … 6=일. 본점=0(월), 강남점=6(일). 본점 호두 깜빠뉴 한도 12 |

## 2. 원인 두 개

**① 휴무 요일 번호 체계 불일치** — `views.py:51` `int(pickup_date.strftime("%w")) == setting.closed_weekday`. `%w`는 일=0 · 월=1 … 토=6, `closed_weekday`는 월=0 … 일=6이다. 맞는 값은 `pickup_date.weekday()`다.

**② 하루 합계를 같은 시각으로 모음** — `views.py:65-68` `Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`. `pickup_at`에 시각이 들어 있어 같은 날 다른 시각의 예약이 합계에 안 잡힌다. RP6은 시각이 달라도 같은 날이면 더하라고 한다.

## 3. 세 결과의 재현 경로

| 결과 | 입력 | 코드 경로 | 결과 |
|---|---|---|---|
| 월요일 예약이 받아진다 | 12-07(월) 11:00, 2개, 본점 | 51줄 `%w`="1" → 1 == 0 거짓 → 휴무 가지 건너뜀. 54-59줄 영업시간 통과, 60줄 2시간 뒤 통과, 63-70줄 같은 시각 0건이라 통과 | 78줄에서 저장, 「예약 완료」 |
| 일요일이 「월요일 휴무」로 거절된다 | 12-06(일) 11:00, 2개, 본점 | 51줄 `%w`="0" → 0 == 0 참. 52줄 `WEEKDAYS[0]`=「월」 | 「선택한 날(월요일)은 본점 휴무일입니다.」 72-75줄 거절 |
| 한도 12개인데 20개까지 받아진다 | 12-02(수) 11:00에 10개, 12:00에 10개, 본점 · 호두 깜빠뉴 | 첫 예약은 66줄 조회가 11:00, 0건이라 0+10 ≤ 12로 받음. 둘째는 12:00으로 조회해 11:00의 10개가 안 잡혀 already=0, 0+10 ≤ 12로 받음 | 합계 20개 |

재현 표 확인: 11:00에 10개가 있을 때 12:00에 3개는 already=0이라 받는다(규칙은 거절). 12:00에 2개는 받는다(규칙도 받음). 다른 날 10개가 있어도 이 날 10개는 받는다(규칙도 받음).

## 4. 한 원인인가, 두 원인인가: 서로 다른 원인

| 비교 | 휴무 요일 증상 | 한도 증상 |
|---|---|---|
| 줄 | `views.py:51` | `views.py:65-68` |
| 잘못된 것 | 요일 번호 체계 | 합계 조회 조건 |
| 사슬 안 위치 | RP1 `elif` 조건 | RP6 `else` 가지 안의 조회 |
| 한쪽만 고치면 | 한도 증상 그대로(11:00+12:00이 20개) | 휴무 증상 그대로 |

두 줄은 데이터를 주고받지 않는다. 같은 함수 · 같은 if/elif 사슬 안이라 같은 파일에서 고칠 수 있을 뿐, 근본 원인이 하나라서가 아니다. 부수 발견(추측, 실행 안 함): 강남점(일요일=6 휴무)은 `%w`로는 토요일이 거절되고 일요일이 받아진다. 같은 원인 ①이고 `weekday()`로 고치면 함께 맞는다.

## 5. 고칠 방법 두 가지

| 기준 | 방법 A: `views.py`의 두 줄만 고침 | 방법 B: 판단을 모델 메서드 등 새 함수로 빼고 `views.py`가 호출 |
|---|---|---|
| 내용 | 51줄 → `pickup_date.weekday()`, 65-68줄 → 서울 시각 기준 같은 날 조건 | 휴무 · 한도 판단을 `PickupSetting` 등으로 이동 |
| 제약 사항(안내 문구 · 우선순위 · 숫자 · 저장 · 알림) | 유지(if/elif 순서와 문구를 안 건드림) | 사슬을 재구성하다 순서가 바뀔 위험 |
| 바꿀 파일 | 1개 (`reservations/views.py`) | 2개 이상 |
| 위험 | 날짜 조건을 서울 기준으로 맞춰야 한다. 저장은 UTC라 UTC 날짜로 비교하면 서울 08:00 예약이 전날로 잡힌다(`status.py` 독스트링에 같은 주의). 추측이며 수정 단계에서 확인 | 요청 범위를 넘는 구조 변경 |

**추천: 방법 A.** 고치지 않는 쪽: 설정 데이터(`seeding.py`는 규칙과 이미 같고 수정 금지), `status.py`(이미 맞게 계산).

## 6. 범위와 영향

- 수정 파일: `reservations/views.py`
- 건드리지 않을 파일: `reservations/models.py` · `reservations/status.py` · `reservations/seeding.py` · `reservations/urls.py` · `templates/reservations/` · `bakery/settings.py` · `catalog/` 전부 · `harness/` · `docs/` · 테스트
- 함께 영향받는 화면: 없다. `reservation_new` 사용처는 `reservations/urls.py:8` 하나다. 「예약 현황」 표는 코드가 그대로이지만 쌓이는 예약이 달라진다.
- 같은 사슬 안의 RP2 · RP3 · 안내 우선순위(PRIO)와 저장 · 알림(OK)은 회귀로 지킨다.
- **지킬 기능 체크리스트에 없는 기능**: 「예약 현황」 표의 예약 합계 · 한도 초과 표시(`reservations/status.py:daily_status`, `_status.html`). `keep-3.md`와 CONTRACT-3 「지킬 기능」에 없다. 테스트로 지킬지 사람이 정한다.
