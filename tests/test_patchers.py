from contextcut.patchers import apply_patches
from contextcut.profiler import profile


def test_apply_patches_dry_run(sample_intercepts):
    report = profile(sample_intercepts)
    _, patches = apply_patches(sample_intercepts, report.issues, apply=False)
    assert len(patches) >= 1
    assert all(not p.patch_applied for p in patches)


def test_history_pruner(sample_intercepts):
    report = profile(sample_intercepts)
    patched, patches = apply_patches(sample_intercepts, report.issues, apply=True)
    assert len(patched) == len(sample_intercepts)
