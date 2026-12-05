import unittest

import configure

TEMPLATE_CHANGELOG = "# Changelog\n\n## [Unreleased]\n\n" + configure.UNRELEASED_TEMPLATE


class ReleaseNotes(unittest.TestCase):
    def test_template_counts_as_empty(self):
        self.assertFalse(any(configure.read_release_notes(TEMPLATE_CHANGELOG).values()))

    def test_plain_text_lines_are_kept(self):
        body = configure.UNRELEASED_TEMPLATE.replace("-   Fixes", "Fixed the CAN termination\n-   Swapped R12")
        notes = configure.parse_release_notes_body(body)
        self.assertEqual(["Fixed the CAN termination", "Swapped R12"], notes["Fixed"])
        self.assertEqual([], notes["Added"])

    def test_text_typed_next_to_placeholders(self):
        body = configure.UNRELEASED_TEMPLATE.replace("-   Additions", "-   Additions\nNew IMU footprint")
        self.assertEqual(["New IMU footprint"], configure.parse_release_notes_body(body)["Added"])

    def test_text_without_heading_goes_to_changed(self):
        notes = configure.parse_release_notes_body("Rerouted the 5V rail\n\n1. Moved J3")
        self.assertEqual(["Rerouted the 5V rail", "Moved J3"], notes["Changed"])

    def test_indented_line_continues_a_note(self):
        notes = configure.parse_release_notes_body("### Fixed\n\n-   Long note\n    second line\n")
        self.assertEqual(["Long note\n    second line"], notes["Fixed"])

    def test_write_round_trip_drops_placeholders(self):
        body = configure.UNRELEASED_TEMPLATE.replace("-   Changes", "Moved J3")
        notes = configure.parse_release_notes_body(body)
        written = configure.write_release_notes(TEMPLATE_CHANGELOG, notes)
        self.assertIn("### Changed\n\n-   Moved J3\n", written)
        self.assertNotIn("Fixes", written)
        self.assertEqual(notes, configure.read_release_notes(written))

    def test_reset_after_release_restores_template(self):
        # What keep-a-changelog-new-release leaves after renaming [Unreleased].
        released = ("# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-12-04\n\n"
                    "### Fixed\n\n-   Real fix\n\n[1.0.0]: https://example.com/1.0.0\n")
        reset = configure.reset_unreleased(released)
        self.assertEqual(configure.UNRELEASED_TEMPLATE.rstrip("\n") + "\n",
                         configure.unreleased_body(reset))
        self.assertIn("## [1.0.0] - 2026-12-04\n\n### Fixed\n\n-   Real fix\n", reset)
        self.assertTrue(reset.endswith("[1.0.0]: https://example.com/1.0.0\n"))
        self.assertEqual(reset, configure.reset_unreleased(reset))

    def test_reset_keeps_real_notes(self):
        text = "# Changelog\n\n## [Unreleased]\n\n### Added\n\n-   Something\n"
        self.assertEqual(text, configure.reset_unreleased(text))

    def test_link_footer_not_part_of_unreleased(self):
        text = TEMPLATE_CHANGELOG + "[Unreleased]: https://example.com/compare\n"
        self.assertNotIn("example.com", configure.unreleased_body(text))
        written = configure.write_release_notes(text, {"Added": ["X"]})
        self.assertTrue(written.endswith("[Unreleased]: https://example.com/compare\n"))

    def test_previous_releases_newest_first(self):
        text = (TEMPLATE_CHANGELOG + "## [1.1.0] - 2026-12-01\n\n### Added\n\n-   B\n\n"
                "## [1.0.0] - 2026-11-01\n\n### Fixed\n\n-   A\n")
        self.assertEqual([("1.1.0", "2026-12-01", "### Added\n\n-   B"),
                          ("1.0.0", "2026-11-01", "### Fixed\n\n-   A")], configure.previous_releases(text))
        self.assertEqual("No releases yet.", configure.format_previous_releases(TEMPLATE_CHANGELOG))


if __name__ == "__main__":
    unittest.main()
