import unittest
from lab.modules.wan.t07_edge02 import block, SITES


class Edge02Test(unittest.TestCase):
    def test_site_scope(self):
        for site, subnet, wan, index in (("HQ",10,2,1),("HN",20,6,2),("DN",30,10,3)):
            with self.subTest(site=site):
                nat = block(site, "nat")
                self.assertIn(f"deny ip 10.{subnet}.0.0 0.0.255.255 10.0.0.0 0.255.255.255", nat)
                self.assertEqual(nat.count(f"permit ip 10.{subnet}."), 4)
                acl = block(site, "prepare")
                self.assertIn(f"permit tcp host 2001:DB8:B:{index}::2 host 2001:DB8:B:{index}::1 eq bgp", acl)
                for peer in ([6, 10] if site == "HQ" else [2]):
                    self.assertIn(f"permit esp host 198.51.100.{wan} host 198.51.100.{peer}", acl)
                self.assertNotIn("interface ", acl)
                self.assertNotIn("no ip", acl)

    def test_stages(self):
        for site in SITES:
            for stage in ("nat", "prepare", "attach", "detach", "undo-nat"):
                text = block(site, stage)
                self.assertTrue(text.startswith("configure terminal\n") and text.endswith("\nend\n"))
                self.assertNotRegex(text, r"clear |service-policy|line vty|write memory|reload")
            for line in block(site, "attach").splitlines()[2:-1]:
                self.assertIn("no " + line, block(site, "detach"))
            for line in block(site, "nat").splitlines():
                if line.startswith("ip nat "):
                    self.assertIn("no " + line, block(site, "undo-nat"))
