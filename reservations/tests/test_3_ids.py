"""기능 · 테스트 ID 검사 — 매핑(notes/FEATURE_MAP.md)과 reservations 테스트 주석이 어긋나면 실패한다."""

from django.test import SimpleTestCase

from catalog.tests import ids


class FeatureMapIdTests(SimpleTestCase):
    def assert_clean(self, errors):
        self.assertFalse(errors, "ID가 어긋났다:\n" + "\n".join(errors))

    def test_map_format_and_duplicates(self):
        rows = ids.read_map()
        comments = ids.read_comments("catalog") + ids.read_comments("reservations")
        self.assert_clean(ids.check_format(rows) + ids.check_comment_format(comments) + ids.check_duplicates(rows, comments))

    def test_problem_3_rows_match_reservations_tests(self):
        self.assert_clean(ids.run_checks(problems=(3,), app="reservations"))
