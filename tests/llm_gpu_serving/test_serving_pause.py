from _group_vars import load_group_vars_all


def test_shared_pause_flag_defaults_to_false():
    assert load_group_vars_all()["llm_gpu_serving_paused"] is False
