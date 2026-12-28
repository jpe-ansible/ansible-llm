"""Check card sampling defaults and native context limits in rendered units."""

from test_engine_profiles import _profiles, _registry_profiles


def test_flash_next_native_context_profiles_are_retired_from_the_registry():
    profiles = _profiles()
    profile_name = next(name for name in profiles if name.startswith("flash-next-262k-"))

    assert profile_name not in _registry_profiles()
