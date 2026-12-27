import pytest
from _group_vars import group_var


@pytest.mark.parametrize("group, label", [(None, "gpu-primary"), ("llm_gpu_legacy_group", "gpu-secondary")])
def test_accelerator_label_for_serving_group(group, label):
    assert group_var("llm_gpu_accelerator", group) == label
