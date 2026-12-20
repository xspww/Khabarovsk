"""Tests for the VIP link check verdict.

Pure stdlib unittest - no Roblox, no network, no account data.
"""
import unittest

from domain.roblox_private_servers import check_vip_link, share_link_uri

PLACE = "8304191830"
ACCESS_CODE = "12345678-1234-1234-1234-123456789abc"


class TestCheckVipLink(unittest.TestCase):
    def test_empty(self):
        for value in ("", "   "):
            check = check_vip_link(value)
            self.assertFalse(check.ok)
            self.assertEqual(check.reason, "empty")

    def test_share_link_has_code_but_no_place(self):
        check = check_vip_link(
            "https://www.roblox.com/share?code=f9e744a2e199fa42a853e484160"
        )
        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "share_link")
        self.assertEqual(check.place_id, "")
        self.assertEqual(check.link_code, "f9e744a2e199fa42a853e484160")

    def test_place_without_code(self):
        check = check_vip_link(f"https://www.roblox.com/games/{PLACE}")
        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "no_code")
        self.assertEqual(check.place_id, PLACE)

    def test_valid_link_code(self):
        check = check_vip_link(
            f"https://www.roblox.com/games/{PLACE}?privateServerLinkCode=ABC123"
        )
        self.assertTrue(check.ok)
        self.assertEqual(check.reason, "ok")
        self.assertEqual(check.place_id, PLACE)
        self.assertEqual(check.link_code, "ABC123")

    def test_valid_access_code(self):
        check = check_vip_link(
            f"https://www.roblox.com/games/{PLACE}?accessCode={ACCESS_CODE}"
        )
        self.assertTrue(check.ok)
        self.assertEqual(check.reason, "ok")
        self.assertEqual(check.access_code, ACCESS_CODE)

    def test_share_link_is_not_joinable(self):
        check = check_vip_link(
            "https://www.roblox.com/share?code=SHARE123&type=Server", PLACE
        )
        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "share_link")

    def test_share_links_path_detected(self):
        check = check_vip_link(
            f"https://www.roblox.com/share-links?code=SHARE123&type=Server", PLACE
        )
        self.assertEqual(check.reason, "share_link")

    def test_link_place_wins_over_fallback(self):
        check = check_vip_link(
            f"https://www.roblox.com/games/{PLACE}?privateServerLinkCode=ABC123",
            "999",
        )
        self.assertEqual(check.place_id, PLACE)

    def test_place_without_code_with_fallback_place(self):
        check = check_vip_link(f"https://www.roblox.com/games/{PLACE}", PLACE)
        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "no_code")

    def test_malformed_text(self):
        check = check_vip_link("not-a-link")
        self.assertFalse(check.ok)
        self.assertEqual(check.reason, "no_place")


class TestShareLinkUri(unittest.TestCase):
    def test_builds_client_deep_link(self):
        self.assertEqual(
            share_link_uri(
                "https://www.roblox.com/share?code=ABC123&type=Server"
            ),
            "roblox://navigation/share_links?code=ABC123&type=Server&v=v2",
        )

    def test_defaults_type_to_server(self):
        self.assertEqual(
            share_link_uri("https://www.roblox.com/share?code=ABC123"),
            "roblox://navigation/share_links?code=ABC123&type=Server&v=v2",
        )

    def test_non_share_link_rejected(self):
        self.assertEqual(
            share_link_uri(
                "https://www.roblox.com/games/1?privateServerLinkCode=ABC123"
            ),
            "",
        )

    def test_share_link_without_code_rejected(self):
        self.assertEqual(
            share_link_uri("https://www.roblox.com/share?type=Server"), ""
        )


if __name__ == "__main__":
    unittest.main()
