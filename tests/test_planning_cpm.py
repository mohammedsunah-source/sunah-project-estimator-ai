import unittest

from planning.cpm import Activity, Dependency, calculate_cpm


class CPMTests(unittest.TestCase):
    def test_simple_finish_to_start_chain(self):
        result = calculate_cpm([
            Activity("A", 3),
            Activity("B", 2, (Dependency("A"),)),
            Activity("C", 4, (Dependency("B"),)),
        ])
        self.assertEqual(result.project_duration, 9)
        self.assertEqual(result.activities["B"].early_start, 3)
        self.assertEqual(result.activities["C"].early_finish, 9)
        self.assertEqual(result.activities["A"].total_float, 0)
        self.assertEqual(result.critical_path, ("A", "B", "C"))

    def test_parallel_path_float(self):
        result = calculate_cpm([
            Activity("A", 5),
            Activity("B", 2),
            Activity("C", 3, (Dependency("A"), Dependency("B"))),
        ])
        self.assertEqual(result.project_duration, 8)
        self.assertEqual(result.activities["B"].total_float, 3)
        self.assertEqual(result.activities["A"].total_float, 0)

    def test_two_independent_critical_paths(self):
        result = calculate_cpm([
            Activity("A", 5), Activity("B", 3, (Dependency("A"),)),
            Activity("C", 5), Activity("D", 3, (Dependency("C"),)),
            Activity("E", 2),
        ])
        self.assertEqual(result.project_duration, 8)
        for activity_id in ("A", "B", "C", "D"):
            self.assertTrue(result.activities[activity_id].critical)
            self.assertEqual(result.activities[activity_id].total_float, 0)
        self.assertEqual(result.activities["E"].total_float, 6)
        self.assertIn(result.critical_path, (("A", "B"), ("C", "D")))

    def test_negative_lag_is_applied_without_negative_project_start(self):
        result = calculate_cpm([
            Activity("A", 5),
            Activity("B", 3, (Dependency("A", "FS", -2),)),
        ])
        self.assertEqual(result.activities["B"].early_start, 3)
        self.assertEqual(result.project_duration, 6)
        self.assertEqual(result.activities["A"].total_float, 0)
        self.assertEqual(result.activities["B"].total_float, 0)

    def test_all_four_relationship_types(self):
        cases = [("FS", 0, 5), ("SS", 2, 2), ("FF", 2, 4), ("SF", 4, 1)]
        for relation, lag, expected_start in cases:
            with self.subTest(relation=relation):
                result = calculate_cpm([
                    Activity("P", 5),
                    Activity("S", 3, (Dependency("P", relation, lag),)),
                ])
                self.assertEqual(result.activities["S"].early_start, expected_start)

    def test_zero_duration_milestone(self):
        result = calculate_cpm([
            Activity("A", 2),
            Activity("M", 0, (Dependency("A"),)),
        ])
        self.assertEqual(result.project_duration, 2)
        self.assertEqual(result.activities["M"].early_start, 2)
        self.assertEqual(result.activities["M"].early_finish, 2)

    def test_disconnected_activities_are_scheduled_from_project_start(self):
        result = calculate_cpm([Activity("LONG", 7), Activity("SHORT", 2)])
        self.assertEqual(result.project_duration, 7)
        self.assertEqual(result.activities["LONG"].total_float, 0)
        self.assertEqual(result.activities["SHORT"].total_float, 5)

    def test_empty_schedule(self):
        result = calculate_cpm([])
        self.assertEqual(result.project_duration, 0)
        self.assertEqual(dict(result.activities), {})

    def test_rejects_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "Duplicate activity ID"):
            calculate_cpm([Activity("A", 1), Activity("A", 2)])

    def test_rejects_unknown_predecessor(self):
        with self.assertRaisesRegex(ValueError, "Unknown predecessor"):
            calculate_cpm([Activity("A", 1, (Dependency("MISSING"),))])

    def test_rejects_dependency_cycle(self):
        with self.assertRaisesRegex(ValueError, "Dependency cycle"):
            calculate_cpm([
                Activity("A", 1, (Dependency("B"),)),
                Activity("B", 1, (Dependency("A"),)),
            ])

    def test_rejects_self_dependency(self):
        with self.assertRaisesRegex(ValueError, "depend on itself"):
            calculate_cpm([Activity("A", 1, (Dependency("A"),))])

    def test_rejects_invalid_duration_relationship_and_lag(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            calculate_cpm([Activity("A", -1)])
        with self.assertRaisesRegex(ValueError, "Unsupported relationship"):
            calculate_cpm([Activity("A", 1), Activity("B", 1, (Dependency("A", "XY"),))])
        with self.assertRaisesRegex(ValueError, "Lag must be an integer"):
            calculate_cpm([Activity("A", 1), Activity("B", 1, (Dependency("A", "FS", 1.5),))])

    def test_rejects_duplicate_dependency(self):
        dep = Dependency("A")
        with self.assertRaisesRegex(ValueError, "Duplicate dependency"):
            calculate_cpm([Activity("A", 1), Activity("B", 1, (dep, dep))])


if __name__ == "__main__":
    unittest.main()
