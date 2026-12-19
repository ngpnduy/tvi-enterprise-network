import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch

from netmiko.exceptions import NetmikoAuthenticationException, ReadTimeout
import yaml

import auto_provision as app
from backup_device import BASE, load_inventory
from campus_policy import eligible, offline_plan, plan, validate


def policy():
    return [yaml.safe_load((BASE / "payloads" / (key + ".yaml")).read_text())
            for key in ("baseline", "vlans")]


class PolicyTests(TestCase):
    def test_twelve_real_exports(self):
        devices = load_inventory(BASE / "inventory.yaml")
        self.assertEqual(len(devices), 12)
        complete = {"TVI-HQ-DIST01", "TVI-HQ-ACC01", "TVI-HQ-ACC02",
                    "TVI-HN-ACC01", "TVI-HN-ACC02", "TVI-DN-ACC01", "TVI-DN-ACC02"}
        self.assertTrue(complete <= {d["hostname"] for d in devices})
        expected = [
            "ntp server 10.10.2.11", "ntp server 10.10.2.12",
            "logging host 10.10.2.11", "logging host 10.10.2.12",
            "banner motd @Authorized TVI lab access only.@",
        ]
        for device in devices:
            with self.subTest(name=device["hostname"]):
                changes = offline_plan(device, BASE.parent, *policy())
                self.assertEqual(changes, [] if device["hostname"] in complete else expected)
                self.assertFalse(any(c.startswith("vlan ") for c in changes))

    def test_site_vlan_lists(self):
        common = {10, 20, 30, 40, 50, 60, 99, 150, 999}
        for site in ["HQ", "HN", "DN"]:
            commands = plan("", "1 default active", *policy(), site)
            ids = {int(c.split()[1]) for c in commands if c.startswith("vlan ")}
            self.assertEqual(ids, common | ({70} if site == "HQ" else {151, 152}))

    def test_invalid_payloads(self):
        baseline, catalog = policy()
        for row in [{"id": True, "name": "X"}, {"id": 10, "name": "X"},
                    {"id": 500, "name": "X\nexit"}, {"id": 800, "name": "X", "sites": ["NY"]}]:
            with self.assertRaises(ValueError):
                validate(baseline, dict(catalog, vlans=catalog["vlans"] + [row]))
        for bad in [dict(aaa={"approved": True, "commands": []}), dict(banner="x@exit"),
                    dict(ntp_servers=["bad"])]:
            with self.assertRaises(ValueError):
                validate({**baseline, **bad}, catalog)

    def test_invalid_inventory(self):
        d = load_inventory(BASE / "inventory.yaml")[0]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.yaml"
            for devices in [[], [d, d], [d, dict(d, hostname="OTHER")], [dict(d, port=True)],
                            [dict(d, host="bad")], [dict(d, hostname="../test")], [dict(d, password="x")]]:
                path.write_text(yaml.safe_dump({"devices": devices}))
                with self.assertRaises(ValueError):
                    load_inventory(path)
        with self.assertRaises(ValueError):
            eligible(dict(d, site="DN"), policy()[1])

    def test_unrecognized_or_suspended_vlan(self):
        for table in ["garbage", "1 default active\n10 EXEC_FINANCE suspended"]:
            with self.assertRaises(ValueError):
                plan("", table, *policy())


class WorkflowTests(TestCase):
    name = "TVI-HQ-ACC01"
    password = "PRIVATE_FIXTURE_ONLY"

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(BASE / "payloads", self.root / "payloads")
        shutil.copy(BASE / "inventory.yaml", self.root)
        self.targets = ["--device", self.name]
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(app, "BASE", self.root))
        self.stack.enter_context(patch.dict(os.environ, NET_USERNAME="tester", NET_PASSWORD=self.password))
        self.connect = self.stack.enter_context(patch.object(app, "connect"))
        self.output = io.StringIO()
        self.stack.enter_context(contextlib.redirect_stdout(self.output))
        self.stack.enter_context(contextlib.redirect_stderr(self.output))
        self.addCleanup(os.umask, os.umask(0o077))

    def session(self, name=None):
        name = name or self.name
        conn = MagicMock()
        conn.__enter__.return_value = conn
        conn.find_prompt.return_value = name + "#"
        conn.send_config_set.return_value = "ok"
        conn.save_config.return_value = "[OK]"
        return conn

    def state(self, name=None, complete=False):
        name = name or self.name
        config = (BASE.parent / "configurations/hq" / (name + "_startup.cfg")).read_text()
        table = "1 default active\n" + "\n".join(
            f"{vid} {label} active" for vid, label in re.findall(r"^vlan (\d+)\n name (\S+)", config, re.M))
        # Model drift explicitly even after the saved access exports catch up.
        if not complete and "-ACC" in name:
            config = config.replace("ntp server 10.10.2.11\n", "")
        if complete:
            config = config.replace("\nend\n", "\n" + "\n".join(plan(config, table, *policy())).replace(
                "banner motd @Authorized TVI lab access only.@", "banner motd ^CAuthorized TVI lab access only.^C") + "\nend\n")
        ip = next(d["host"] for d in load_inventory(BASE / "inventory.yaml") if d["hostname"] == name)
        return [config, f"Interface IP-Address OK? Method Status Protocol\nVlan99 {ip} YES manual up up", table]

    def invoke(self, args, code=0):
        self.assertEqual(app.main(args), code, self.output.getvalue())
        path = sorted((self.root / "backups").iterdir())[-1]
        report = json.loads((path / "summary.json").read_text())
        for f in path.rglob("*"):
            if f.is_file():
                self.assertEqual(f.stat().st_mode & 0o777, 0o600)
                self.assertNotIn(self.password, f.read_text())
        self.assertNotIn(self.password, self.output.getvalue())
        return path, report

    def preview(self):
        conn = self.session()
        self.connect.return_value = conn
        conn.send_command.side_effect = self.state()
        path, report = self.invoke(self.targets)
        self.assertEqual(report["devices"][self.name]["status"], "PLAN_ONLY")
        conn.send_config_set.assert_not_called()
        conn.save_config.assert_not_called()
        return self.targets + ["--apply", "--reviewed-run", path.name]

    def test_apply_repeat_and_private_snapshots(self):
        args = self.preview()
        conn = self.session()
        self.connect.return_value = conn
        final = self.state(complete=True)
        conn.send_command.side_effect = self.state() + final * 3
        path, report = self.invoke(args)
        self.assertEqual(report["devices"][self.name]["status"], "VERIFIED_SAVED")
        for stage in ("before", "after"):
            self.assertEqual(len(list((path / self.name / stage).iterdir())), 3)
        _, report = self.invoke(args)
        self.assertEqual(report["devices"][self.name]["status"], "VERIFIED_NO_CHANGE")
        conn.send_config_set.assert_called_once()
        conn.save_config.assert_called_once()

    def test_vlan_create_and_rename(self):
        config, _, table = self.state(complete=True)
        changed = table.replace("10 EXEC_FINANCE active", "10 OLD active").replace("150 IOT_Z2 active", "")
        self.assertEqual(plan(config, changed, *policy()),
                         ["vlan 10", "name EXEC_FINANCE", "exit", "vlan 150", "name IOT_Z2", "exit"])
        self.assertEqual(plan(config, table, *policy()), [])

    def test_changed_live_plan(self):
        args = self.preview()
        conn = self.session()
        self.connect.return_value = conn
        state = self.state()
        state[2] = state[2].replace("EXEC_FINANCE", "OTHER")
        conn.send_command.side_effect = state
        _, report = self.invoke(args, 1)
        self.assertEqual(report["devices"][self.name]["stage"], "review")
        conn.send_config_set.assert_not_called()
        conn.save_config.assert_not_called()

    def test_reject_wrong_target_and_edited_plan(self):
        args = self.preview()
        self.connect.reset_mock()
        self.assertEqual(app.main(["--device", "TVI-HQ-ACC02"] + args[2:]), 2)
        (self.root / "backups" / args[-1] / self.name / "plan.txt").write_text("changed")
        self.assertEqual(app.main(args), 2)
        self.connect.assert_not_called()

    def test_cli_rejection_verify_and_save_failure(self):
        args = self.preview()
        for stage in ("apply", "verify", "save"):
            conn = self.session()
            self.connect.return_value = conn
            conn.send_command.side_effect = self.state() + self.state(complete=stage == "save")
            if stage == "apply":
                conn.send_config_set.return_value = "% Invalid input"
            conn.save_config.return_value = "% Error"
            _, report = self.invoke(args, 1)
            self.assertEqual(report["devices"][self.name]["stage"], stage)
            self.assertEqual(conn.save_config.call_count, int(stage == "save"))

    def test_site_failure_then_continue_no_secret_leak(self):
        conn = self.session()
        conn.send_command.side_effect = self.state()
        other = self.session("TVI-HQ-ACC02")
        other.send_command.side_effect = self.state("TVI-HQ-ACC02")
        self.connect.side_effect = [NetmikoAuthenticationException(self.password), ReadTimeout(self.password), conn, other]
        _, report = self.invoke(["--site", "HQ"], 1)
        self.assertEqual(report["counts"], {"failed": 2, "success": 2, "skipped": 0})
        self.assertEqual(self.connect.call_count, 4)
        conn.send_config_set.assert_not_called()

    def test_routers_and_eos_read_only(self):
        d = load_inventory(BASE / "inventory.yaml")[0]
        for platform in ("cisco_ios", "arista_eos"):
            device = dict(d, hostname="TVI-HQ-EDGE01", role="edge", device_type=platform)
            (self.root / "inventory.yaml").write_text(yaml.safe_dump({"devices": [device]}))
            conn = self.session(device["hostname"])
            self.connect.return_value = conn
            conn.send_command.side_effect = ["hostname TVI-HQ-EDGE01\nend", "Interface IP-Address"] * 2
            path, report = self.invoke(["--all"])
            self.assertEqual(report["devices"][device["hostname"]]["status"], "BACKUP_ONLY")
            self.assertEqual(conn.send_command.call_count, 4)
            self.assertEqual(len(list(path.rglob("*_backup.cfg"))), 2)
            conn.send_config_set.assert_not_called()
            conn.save_config.assert_not_called()

    def test_no_unreviewed_apply(self):
        for args in [self.targets + ["--apply"], ["--all", "--apply", "--reviewed-run", "any"],
                     self.targets + ["--offline", "--apply", "--reviewed-run", "any"]]:
            with self.assertRaises(SystemExit):
                app.main(args)
        self.connect.assert_not_called()

    def test_batch_apply_continues_after_cli_error(self):
        args = ["--site", "HQ"]
        devices = [d["hostname"] for d in load_inventory(BASE / "inventory.yaml") if d["site"] == "HQ"]
        preview, apply = [], []
        for name in devices:
            first = self.session(name)
            first.send_command.side_effect = self.state(name)
            preview.append(first)
            second = self.session(name)
            second.send_command.side_effect = self.state(name) + self.state(name, complete=True)
            apply.append(second)
        apply[1].send_config_set.return_value = "% Invalid input"
        self.connect.side_effect = preview + apply
        path, _ = self.invoke(args)
        _, result = self.invoke(args + ["--apply", "--reviewed-run", path.name], 1)
        self.assertEqual(result["counts"], {"success": 3, "failed": 1, "skipped": 0})
        self.assertEqual([c.save_config.call_count for c in apply], [0, 0, 1, 1])

    def test_mismatched_management_ip(self):
        args = self.preview()
        conn = self.session()
        self.connect.return_value = conn
        state = self.state()
        state[1] = state[1].replace("10.10.1.11", "10.10.1.12")
        conn.send_command.side_effect = state
        _, result = self.invoke(args, 1)
        self.assertEqual(result["devices"][self.name]["stage"], "before")
        conn.send_config_set.assert_not_called()

    def test_offline_never_connects_or_authorizes_apply(self):
        source = BASE.parent / "configurations/hq" / (self.name + "_startup.cfg")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "configurations/hq").mkdir(parents=True)
            shutil.copy(source, root / "configurations/hq")
            shutil.copytree(self.root, root / "automation")
            with patch.object(app, "BASE", root / "automation"):
                self.assertEqual(app.main(self.targets + ["--offline"]), 0)
                path = next((app.BASE / "backups").iterdir())
                self.assertEqual(app.main(self.targets + ["--apply", "--reviewed-run", path.name]), 2)
        self.connect.assert_not_called()
