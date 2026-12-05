import re
import unittest
from unittest.mock import patch

import configure


class DrawingChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = configure.read(configure.PROJECT_DIR / (configure.find_project_stem() + ".kicad_pcb"))

    def test_restore_ungrouped_template_frames(self):
        damaged = self.board
        if '(group "kibot_fancy_stackup"' not in damaged:
            self.skipTest("this board has stackup generation turned off (no kibot_fancy_stackup frame)")
        for name in ("kibot_image_png_3d_viewer_angled_top", "kibot_image_png_3d_viewer_bottom", "kibot_fancy_stackup"):
            start = damaged.index(f'(group "{name}"')
            group = configure.sexpr_block(damaged, start)
            damaged = damaged[:start] + damaged[start + len(group):]
        problems, repaired = configure.image_group_fixes(damaged)
        self.assertEqual(3, len(problems))
        self.assertEqual(([], None), configure.image_group_fixes(repaired))
        self.assertEqual(configure.drawing_groups(self.board), configure.drawing_groups(repaired))
        problems, repaired = configure.image_group_fixes(damaged, check_stackup=False)
        self.assertEqual(2, len(problems))
        self.assertEqual(([], None), configure.image_group_fixes(repaired, check_stackup=False))
        self.assertNotIn("kibot_fancy_stackup", configure.drawing_groups(repaired))

    def test_toggle_stackup_in_existing_config(self):
        # Older projects may rely on KiBot's default instead of spelling out enabled.
        legacy = "preflight:\n  update_xml: true\n  draw_fancy_stackup:\n    draw_stackup: true\n"
        with patch.object(configure, "read", return_value=legacy) as read, \
             patch.object(configure, "ask_yes_no", return_value=False) as answer, \
             patch.object(configure, "commit") as commit:
            path = configure.STACKUP_YAML
            self.assertTrue(configure.stackup_enabled(legacy))
            configure.action_stackup_generation(dry_run=True)
            plan, dry_run = commit.call_args.args
            self.assertTrue(dry_run)
            disabled = plan.text_of(path)
            self.assertEqual("preflight:\n  update_xml: true\n  draw_fancy_stackup: false\n    # draw_stackup: true\n",
                             disabled)
            self.assertFalse(configure.stackup_enabled(disabled))
            read.return_value = disabled
            answer.return_value = True
            configure.action_stackup_generation(dry_run=False)
            plan, _ = commit.call_args.args
            self.assertEqual(legacy, plan.text_of(path))

    def test_notes_text_must_be_on_its_drawing_layer(self):
        self.assertEqual([], configure.manufacturing_note_problems(self.board))
        damaged, count = re.subn(r'(\(gr_text "\$\{FABRICATION_NOTES\}".*?\(layer )"User\.6"',
                                 r'\1"User.5"', self.board, count=1, flags=re.DOTALL)
        self.assertEqual(1, count)
        problems = configure.manufacturing_note_problems(damaged)
        self.assertEqual(1, len(problems))
        self.assertIn("FABRICATION_NOTES", problems[0])
