import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock


class RunSingleLocationScriptTest(unittest.TestCase):
    def test_root_script_can_resolve_project_imports(self):
        project_root = Path(__file__).resolve().parents[1]
        script_path = project_root / "run_single_location.py"
        original_sys_path = list(sys.path)
        try:
            sys.path = [
                str(path)
                for path in original_sys_path
                if Path(path or ".").resolve() != project_root
            ]
            sys.path.insert(0, str(project_root))

            globals_after_run = runpy.run_path(str(script_path), run_name="run_single_location_test")

            self.assertIn(str(project_root), sys.path)
            self.assertEqual(globals_after_run["input_config"].PROJECT_ROOT, project_root)
        finally:
            sys.path = original_sys_path

    def test_does_not_load_fertility_file_when_fertility_is_disabled(self):
        project_root = Path(__file__).resolve().parents[1]
        original_sys_path = list(sys.path)
        try:
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            import run_single_location

            with mock.patch.object(
                run_single_location.input_config,
                "MANAGEMENT_CONFIG",
                {"irrigation_method": 0, "fert_or_not": False, "fertility_rate": None},
            ), mock.patch.object(
                run_single_location, "load_fertility_rates", side_effect=AssertionError("should not load")
            ):
                self.assertIsNone(run_single_location.resolve_fertility_rate(object()))
        finally:
            sys.path = original_sys_path


if __name__ == "__main__":
    unittest.main()
