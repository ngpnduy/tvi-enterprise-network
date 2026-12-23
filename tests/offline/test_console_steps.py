import unittest
from lab.tools.console_steps import dc, policies, wan, SITES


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
                    block = policies(edge, stage)
                    self.assertNotIn("line vty", block)
                    for name, marker in markers.items():
                        self.assertEqual(marker in block, name == stage)
                guest = policies(dist, "Vlan40")
                self.assertEqual(guest.count("interface "), 1)
                self.assertIn("TVI-GUEST-IN-V6", guest)
                self.assertNotIn("line vty", guest)
                for device in (edge, dist):
                    for action in ("prepare","rollback"):
                        self.assertTrue(policies(device, action).endswith("\nend"))
                for device, action in [(edge,"vty"), (edge,"Vlan40"), (dist,"Vlan99"), (dist,"nat")]:
                    with self.assertRaises(ValueError):
                        policies(device, action)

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
        self.assertEqual(prepare.count("permit udp any eq bootpc host 10.10.2.12 eq bootps"), 2)

    def test_corp_separate_from_guest_and_vty(self):
        from lab.tools.console_steps import t08_hq
        prep, apply, detach = [t08_hq(action, corp=True) for action in ("prepare", "apply", "detach")]
        for family in (4, 6):
            name = f"TVI-CORP-IN-V{family}"
            self.assertEqual(prep.count(name), 1)
            self.assertEqual(apply.count(name), 3)
        self.assertEqual(detach.replace(" no ", " "), apply)
        for vlan in (10, 20, 30):
            self.assertIn(f"interface Vlan{vlan}\n", apply)
        for token in ("helper-address", "VTY", "GUEST", "IOT", "Vlan99", "write memory"):
            self.assertNotIn(token, prep + apply + detach)

    def test_t08_specific_deny(self):
        from lab.tools.services_security import deny_hits
        output = """Extended IP access list TVI-GUEST-IN-V4
    150 deny ip any 10.0.0.0 0.255.255.255 (8 matches)
    200 deny ip any any
IPv6 access list TVI-GUEST-IN-V6
    deny ipv6 any 2001:DB8:10::/48 (3 matches) sequence 180
    deny ipv6 any any (1 match) sequence 260
IPv6 access list preauth_ipv6_acl (per-user)
    deny ipv6 any any sequence 100"""
        self.assertEqual(deny_hits(output), {"TVI-GUEST-IN-V4#150": 8, "TVI-GUEST-IN-V4#200": 0,
                                            "TVI-GUEST-IN-V6#180": 3, "TVI-GUEST-IN-V6#260": 1})

    def test_ipv6_vpcs_reply(self):
        from lab.tools.services_security import reachable
        timeout = "2001:db8:10:20::11 icmp6_seq=1 timeout"
        reply = "2001:db8:10:20::11 icmp6_seq=2 ttl=62 time=10.399 ms"
        self.assertTrue(reachable(timeout + "\n" + reply))
        self.assertFalse(reachable(timeout))
        self.assertFalse(reachable("*2001:db8:10:40::3 icmp6_seq=1 ttl=64 time=9.621 ms (ICMP type:1, code:1)"))

    def test_hq_vty_definitions_only(self):
        from lab.tools.console_steps import hq_vty_prepare
        block = hq_vty_prepare()
        for site in (10, 20, 30):
            self.assertIn(f" permit 10.{site}.1.0 0.0.0.127", block)
            self.assertIn(f" permit tcp 2001:DB8:{site}:99::/64 any eq 22", block)
        self.assertEqual(block.count(" permit "), 6)
        for token in ("line vty", "access-class", "interface ", "no ", "write memory"):
            self.assertNotIn(token, block)

    def test_voice_reuses_active_iot_lists(self):
        from lab.tools.console_steps import t08_hq
        prep, apply, detach, check = [t08_hq(s, voice_iot150=True)
                                      for s in ("prepare", "apply", "detach", "check")]
        self.assertNotIn("TVI-IOT", prep)
        self.assertIn("permit udp 10.10.8.2 0.0.0.1 host 224.0.0.102 eq 1985", prep)
        self.assertEqual(apply.count("interface Vlan"), 2)
        for vlan, zone in ((60, "VOICE"), (150, "IOT")):
            self.assertIn(f"interface Vlan{vlan}\n ip access-group TVI-{zone}-IN-V4 in\n"
                          f" ipv6 traffic-filter TVI-{zone}-IN-V6 in", apply)
            self.assertIn(f"show ipv6 access-list TVI-{zone}-IN-V6", check)
        self.assertEqual(detach.replace(" no ", " "), apply)
        for token in ("interface Vlan50", "helper-address", "line vty", "write memory"):
            self.assertNotIn(token, prep + apply + detach)
