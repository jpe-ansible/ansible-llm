from test_engine_profiles import _profiles, _registry_profiles
from test_sglang_profiles import _sglang_profiles


def test_profiles_outside_the_gpu_registry_stay_disabled():
    profiles = {**_profiles(), **_sglang_profiles()}
    for name in profiles.keys() - _registry_profiles().keys():
        assert profiles[name]["enabled"] is False, name
