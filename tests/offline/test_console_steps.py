import unittest
from lab.tools.console_steps import dc, n4, wan, SITES


class ConsoleTest(unittest.TestCase):
    def test_dc(self):
        for i in [1, 2]:
            cfg = dc(f"LEAF0{i}", "config")
            for expected in (f"neighbor 10.10.200.{5-i} peer group POC-EVPN",
                             "vxlan vlan 110 vni 10110", "switchport access vlan 110",
                             f"ip address 10.10.200.{32+i}/32"):
                self.assertIn(expected, cfg)
            self.assertNotIn("reload", cfg)
            self.assertIn(dc(f"DCHOST0{i}", "check").split()[-1],
                          dc(f"DCHOST0{3-i}", "config"))

    def test_wan(self):
        for i, peers in [(1, [2,10]), (2,[6,14])]:
            block = wan(f"HQ-EDGE0{i}")
            self.assertEqual(block.count("advertised-routes"), 4)
            for peer in peers:
                self.assertIn(f"10.255.1.{peer} ", block)

    def test_isolation(self):
        markers = {"nat":"ip nat outside", "wan":"ip access-group TVI-WAN-IN-V4 in",
                   "qos":"service-policy output TVI-WAN-SHAPE"}
        for site in SITES:
            for i in (1,2):
                edge, dist = (f"TVI-{site}-{role}0{i}" for role in ("EDGE", "DIST"))
                for stage in markers:
                    block = n4(edge, stage)
                    self.assertNotIn("line vty", block)
                    for name, marker in markers.items():
                        self.assertEqual(marker in block, name == stage)
                guest = n4(dist, "Vlan40")
                self.assertEqual(guest.count("interface "), 1)
                self.assertIn("TVI-GUEST-IN-V6", guest)
                self.assertNotIn("line vty", guest)
                for device in (edge, dist):
                    for action in ("prepare","rollback"):
                        self.assertTrue(n4(device, action).endswith("\nend"))
                for device, action in [(edge,"vty"), (edge,"Vlan40"), (dist,"Vlan99"), (dist,"nat")]:
                    with self.assertRaises(ValueError):
                        n4(device, action)

    def test_hq_t08_preserves_relay_and_management(self):
        from lab.tools.console_steps import t08_hq
        prepare, apply, detach, check = map(t08_hq, ("prepare", "apply", "detach", "check"))
        self.assertNotIn("interface ", prepare)
        self.assertNotIn("no ", prepare)
        self.assertEqual(apply.count("interface Vlan"), 2)
        self.assertEqual(detach.count(" no "), 4)
        self.assertEqual(detach.replace(" no ", " "), apply)
        for name in ("GUEST", "IOT"):
            for family in (4, 6):
                acl = f"TVI-{name}-IN-V{family}"
                for block in (prepare, apply, detach, check):
                    self.assertEqual(block.count(acl), 1)
        for token in ("helper-address", "Vlan99", "line vty", "write memory", "reload"):
            self.assertNotIn(token, prepare + apply + detach)
        self.assertEqual(prepare.count("eq 1985"), 3)
        self.assertEqual(prepare.count("host FF02::12"), 4)
        self.assertEqual(prepare.count("host 10.10.2.12 eq bootps"), 2)
