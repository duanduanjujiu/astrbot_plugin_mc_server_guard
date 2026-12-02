"""services.py 平台适配检测与消息链构造测试。"""

from __future__ import annotations

import unittest

import _support  # noqa: F401

from minecraft_multi_monitor import services


class _FakeApi:
    def __init__(self, has_call_action: bool = True) -> None:
        if has_call_action:

            async def call_action(*args, **kwargs):
                return {}

            self.call_action = call_action


class _FakeClient:
    def __init__(self, api=None) -> None:
        if api is not None:
            self.api = api


class _FakePlatform:
    def __init__(self, client) -> None:
        self._client = client

    def get_client(self):
        return self._client


class SupportsGroupSendTest(unittest.TestCase):
    def test_onebot_style_client_is_supported(self):
        self.assertTrue(services._supports_group_send(_FakePlatform(_FakeClient(_FakeApi()))))

    def test_client_without_api_call_action_is_unsupported(self):
        """QQ 官方等适配器有 get_client()，但没有 OneBot 的 api.call_action。"""
        self.assertFalse(services._supports_group_send(_FakePlatform(_FakeClient(_FakeApi(False)))))
        self.assertFalse(services._supports_group_send(_FakePlatform(_FakeClient())))

    def test_platform_without_get_client_is_unsupported(self):
        self.assertFalse(services._supports_group_send(object()))

    def test_get_client_exception_is_unsupported(self):
        class _BrokenPlatform:
            def get_client(self):
                raise RuntimeError("boom")

        self.assertFalse(services._supports_group_send(_BrokenPlatform()))


class MessageChainTest(unittest.TestCase):
    def test_plain_text_chain_disables_markdown(self):
        chain = services._build_message_chain("hello *MOTD*")
        self.assertIs(getattr(chain, "use_markdown_", None), False)


class PlatformCandidatesTest(unittest.TestCase):
    def test_candidates_exist_in_platform_adapter_type(self):
        from astrbot.api.event.filter import PlatformAdapterType

        for name in services._PLATFORM_CANDIDATES:
            with self.subTest(name=name):
                self.assertTrue(hasattr(PlatformAdapterType, name), name)


if __name__ == "__main__":
    unittest.main()
