"""The customers' OrcaSlicer bundle: imports as normal user presets, and every preset fits its printer."""
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import orca_profile  # noqa: E402


def test_bundle_presets_match_the_printer():
    with zipfile.ZipFile(os.path.join(orca_profile.OUT, "StarStack-S1.orca_printer")) as z:
        data = {n: json.loads(z.read(n)) for n in z.namelist()}
    # with this file Orca renames the printer on import and hides every filament and process
    assert "bundle_structure.json" not in data
    expected = {f"{f}/{os.path.basename(p)}": orca_profile.load(f, orca_profile.stem(p))
                for f, p in orca_profile.presets() if not orca_profile.derived(f, orca_profile.stem(p))}
    assert data == expected  # run `python tools/orca_profile.py pack` after changing a preset
    assert [n for n in data if n.startswith("printer/")] == ["printer/StarStack S1.json"]
    for name, preset in data.items():
        if not name.startswith("printer/"):
            assert "StarStack S1" in preset["compatible_printers"], name
