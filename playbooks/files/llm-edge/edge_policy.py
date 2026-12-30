"""Close the two request fields that LiteLLM's model entry cannot bound by itself."""

from litellm.integrations.custom_logger import CustomLogger


class EdgePolicy(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        # LiteLLM puts a client's extra_body in place of the model entry's, which carries the priority.
        data.pop("extra_body", None)
        # LiteLLM caps only a whole number above 0; without the field the model entry's limit applies.
        wanted = data.get("max_tokens")
        if type(wanted) is not int or wanted < 1:
            data.pop("max_tokens", None)
        return data


edge_policy = EdgePolicy()
