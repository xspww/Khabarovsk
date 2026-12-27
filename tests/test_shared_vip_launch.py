"""Tests for the shared VIP launch plan and its auto-create fallback.

A Shared VIP link is tried first. When its code cannot be resolved, the
plan falls back to the owned-server path instead of failing the launch.
Pure stdlib unittest, no network.
"""
import unittest
from unittest.mock import patch

from services.roblox.roblox_launcher import HybridLauncher, _LaunchPlan

PLACE = "8304191830"
VIP_LINK = (
    f"https://www.roblox.com/games/{PLACE}/"
    "?privateServerLinkCode=f9e744a2e199fa42a853e484160357b1"
)
OWNED = f"https://www.roblox.com/games/{PLACE}/?privateServerLinkCode=OWNED"
SHARE_LINK = (
    "https://www.roblox.com/share"
    "?code=f9e744a2e199fa42a853e484160357b1&type=Server"
)
SHARE_URI = (
    "roblox://navigation/share_links"
    "?code=f9e744a2e199fa42a853e484160357b1&type=Server&v=v2"
)


class TestSharedVipLaunchPlan(unittest.TestCase):
    def _run(self, data, target, resolve):
        calls = []

        def fake_auto(plan, *args, **kwargs):
            calls.append("auto")
            plan.vip_link = OWNED
            plan.vip_resolution = {"ok": True, "access_code": "AC"}
            plan.vip_resolved = True
            return None

        def fake_resolve(plan, cookie):
            calls.append(("resolve", plan.vip_link))
            return resolve(plan)

        with (
            patch.object(
                HybridLauncher, "_plan_auto_private", staticmethod(fake_auto)
            ),
            patch.object(
                HybridLauncher, "_resolve_plan_vip", staticmethod(fake_resolve)
            ),
            patch("core.flog_kv"),
        ):
            plan, error = HybridLauncher._resolve_launch_plan(
                data, target, {"cookie_user_id": "1"}, "user", object(), "cookie"
            )
        return plan, error, calls

    def test_unresolvable_link_falls_back_to_auto(self):
        plan, error, calls = self._run(
            {"place_id": PLACE, "auto_create_private_server_enabled": True},
            {"shared_direct_vip": VIP_LINK},
            lambda plan: (
                {"ok": False, "msg": "cannot resolve"}
                if plan.vip_link == VIP_LINK
                else None
            ),
        )
        self.assertIsNone(error)
        self.assertEqual(plan.vip_link, OWNED)
        self.assertEqual(
            [call[0] if isinstance(call, tuple) else call for call in calls],
            ["resolve", "auto", "resolve"],
        )

    def test_resolvable_link_skips_auto(self):
        plan, error, calls = self._run(
            {"place_id": PLACE, "auto_create_private_server_enabled": True},
            {"shared_direct_vip": VIP_LINK},
            lambda plan: None,
        )
        self.assertIsNone(error)
        self.assertEqual(calls, [("resolve", VIP_LINK)])

    def test_unresolvable_link_without_auto_keeps_error(self):
        plan, error, calls = self._run(
            {"place_id": PLACE},
            {"shared_direct_vip": VIP_LINK},
            lambda plan: {"ok": False, "msg": "cannot resolve"},
        )
        self.assertEqual(error["msg"], "cannot resolve")
        self.assertNotIn("auto", calls)


class TestShareLaunch(unittest.TestCase):
    def test_plan_uses_share_uri_without_resolution(self):
        def fail_resolve(*args):
            raise AssertionError("resolve must not run for a share link")

        with patch.object(
            HybridLauncher, "_resolve_plan_vip", staticmethod(fail_resolve)
        ):
            plan, error = HybridLauncher._resolve_launch_plan(
                {"place_id": PLACE, "auto_create_private_server_enabled": True},
                {"global_vip_link": SHARE_LINK},
                {"cookie_user_id": "1"},
                "user",
                object(),
                "cookie",
            )
        self.assertIsNone(error)
        self.assertEqual(plan.share_uri, SHARE_URI)
        self.assertEqual(plan.place_id, PLACE)

    def test_start_client_opens_share_uri_without_ticket(self):
        class Client:
            def get_auth_ticket(self):
                raise AssertionError("share launch must not request an auth ticket")

        opened = []
        plan = _LaunchPlan(place_id=PLACE, share_uri=SHARE_URI)
        with (
            patch("services.roblox.roblox_launcher.open_roblox_uri", opened.append),
            patch("services.roblox.roblox_launcher._store_launch_record"),
        ):
            result = HybridLauncher._start_client(
                {"username": "user"},
                plan,
                {},
                "tracker",
                Client(),
                True,
                "",
                {"killed": [], "count": 0},
                True,
            )
        self.assertTrue(result["ok"])
        self.assertEqual(result["mode"], "share")
        self.assertEqual(opened, [SHARE_URI])
        self.assertNotIn("f9e744", result["launch_uri_preview"])


if __name__ == "__main__":
    unittest.main()
