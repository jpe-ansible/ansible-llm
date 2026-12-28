from test_engine_profiles import _registry_profiles


def test_disabled_sweep_profiles_have_no_active_route():
    registry = _registry_profiles()
    for name in ("flash-next-64k-8-fp8-mtp", "flash-next-64k-8-fp8-mtp0"):
        assert name not in registry or registry[name]["enabled"] is False
