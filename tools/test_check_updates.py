"""Regression cases for real incremental-documentation failure modes, without app writes."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from check_updates import compare, entry_hash, observe, version_parts


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.product = {"coveredVersion": "5.9.9.16", "changelogEntries": {
            "changelog-5.9.json:5.9.9.16": {"hash": "old", "version": "5.9.9.16", "title": "Release"}},
            "sourceFingerprints": {"SHEndevour/Views/SettingView.xaml": "old"}}
        self.observed = {"version": "5.9.9.16", "entries": copy.deepcopy(self.product["changelogEntries"]),
                         "sourceFingerprints": copy.deepcopy(self.product["sourceFingerprints"])}

    def test_numeric_revision_and_build_order(self):
        self.assertGreater(version_parts("5.9.10.0"), version_parts("5.9.9.19"))
        self.assertGreater(version_parts("1.0.3.10"), version_parts("1.0.3.9"))
        with self.assertRaises(ValueError): version_parts("5.9")

    def test_unchanged_checkpoint_is_clean(self):
        self.assertEqual(compare(self.product, self.observed), [])

    def test_same_version_changelog_correction_requires_review(self):
        self.observed["entries"]["changelog-5.9.json:5.9.9.16"]["hash"] = "corrected"
        self.assertEqual(compare(self.product, self.observed)[0]["kind"], "edited-entry")

    def test_missing_changelog_does_not_hide_source_change(self):
        self.observed["sourceFingerprints"]["SHEndevour/Views/SettingView.xaml"] = "changed"
        result = compare(self.product, self.observed)
        self.assertEqual(result[0]["kind"], "source-changes")
        self.assertEqual(result[0]["files"], ["SHEndevour/Views/SettingView.xaml"])

    def test_new_version_does_not_advance_checkpoint(self):
        before = copy.deepcopy(self.product)
        self.observed["version"] = "5.9.10.0"
        self.observed["entries"]["changelog-5.9.json:5.9.10.0"] = {"hash": "new", "version": "5.9.10.0", "title": "Next"}
        self.assertEqual({p["kind"] for p in compare(self.product, self.observed)}, {"new-version", "application-version"})
        self.assertEqual(self.product, before)

    def test_removed_history_and_added_old_history_are_visible(self):
        self.observed["entries"].clear()
        self.observed["entries"]["changelog-5.9.json:5.9.8.1"] = {"hash": "new", "version": "5.9.8.1", "title": "Older"}
        self.assertEqual({p["kind"] for p in compare(self.product, self.observed)}, {"added-history", "removed-entry"})

    def test_json_formatting_does_not_look_like_a_correction(self):
        self.assertEqual(entry_hash({"Version": "1.0.3.5", "Titulo": "Fix"}), entry_hash({"Titulo": "Fix", "Version": "1.0.3.5"}))

    def test_wpf_build_artifacts_do_not_create_documentation_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            app = repo / "App"
            app.mkdir()
            (app / "App.csproj").write_text("<Project><Version>1.0.3.5</Version></Project>", encoding="utf8")
            (app / "App.xaml.cs").write_text('string CurrentVersion = "1.0.3.5";', encoding="utf8")
            history = repo / "History"
            history.mkdir()
            (history / "release.json").write_text(json.dumps([{"Version": "1.0.3.5", "Titulo": "Fix"}]), encoding="utf8")
            metadata = {"project": "App/App.csproj", "changelogDirectory": "History", "sourceRoots": ["App"]}
            baseline = observe(repo, metadata)
            (app / "App_random_wpftmp.csproj").write_text("<Project/>", encoding="utf8")
            (app / "obj").mkdir()
            (app / "obj/generated.cs").write_text("generated", encoding="utf8")
            self.assertEqual(observe(repo, metadata), baseline)


if __name__ == "__main__": unittest.main()
