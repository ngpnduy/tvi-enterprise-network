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

    def test_submission_layout(self):
        from build_inventory import select
        with TemporaryDirectory() as work:
            root = Path(work)
            folder = root / "Automation"
            folder.mkdir()
            shutil.copy(BASE / "inventory.yaml", folder)
            for device in load_inventory(folder / "inventory.yaml"):
                name, site = device["hostname"], device["site"]
                self.assertEqual(select([name], folder), [device])
                label = {"HQ": "HQ", "HN": "Hanoi", "DN": "DaNang"}[site]
                target = root / "Configurations" / f"{label}_Startup_Configs"
                target.mkdir(parents=True, exist_ok=True)
                shutil.copy(BASE.parent / "configurations" / label.lower() / f"{name}_startup.cfg", target)
                self.assertEqual(offline_plan(device, root, *policy()),
                                 offline_plan(device, BASE.parent, *policy()))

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

    def test_unknown_vlan_state_blocks_plan(self):
        with self.assertRaises(ValueError):
            plan("", "1 default active\n10 FINANCE shutdown", *policy())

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

    def test_partial_write_capture_does_not_mask_failure(self):
        args = self.preview()
        for prompt, expected in [(self.name + "#", "CAPTURE_COMPLETE"),
                                 (self.name + "(config)#", "NOT_AT_EXEC"),
                                 (ReadTimeout(self.password), "ReadTimeout")]:
            conn = self.session()
            self.connect.return_value = conn
            conn.find_prompt.side_effect = [self.name + "#", prompt]
            conn.send_command.side_effect = self.state() * 2
            conn.send_config_set.side_effect = ValueError(self.password)
            path, report = self.invoke(args, 1)
            row = report["devices"][self.name]
            self.assertEqual(row["error"], "ValueError")
            self.assertEqual(row["failure_capture"], expected)
            self.assertEqual((path / self.name / "after").exists(), expected == "CAPTURE_COMPLETE")
            conn.save_config.assert_not_called()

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

    def test_aaa_review_relogin_and_repeat(self):
        from campus_policy import LOCAL_AAA
        before = self.state(complete=True)
        before[0] = before[0].replace("no aaa new-model", "username tester privilege 15 secret 9 REDACTED")
        after = before.copy()
        after[0] = after[0].replace(
            "username tester", "\n".join(LOCAL_AAA) + "\naaa session-id common\nusername tester"
        ).replace(" login local\n", "")
        args = self.targets + ["--aaa-local"]
        preview, write, check, repeat, check2 = [self.session() for _ in range(5)]
        self.connect.side_effect = [preview, write, check, repeat, check2]
        preview.send_command.side_effect = before
        path, report = self.invoke(args)
        self.assertEqual(report["devices"][self.name]["commands"], list(LOCAL_AAA))
        run = ["--apply", "--reviewed-run", path.name]
        self.assertEqual(app.main(self.targets + run), 2)
        with self.assertRaises(SystemExit):
            app.main(args + run)
        write.send_command.side_effect = before + after
        repeat.send_command.side_effect = after * 2
        for c in (check, check2):
            c.send_command.return_value = "Current privilege level is 15"
        for status in ("VERIFIED_SAVED", "VERIFIED_NO_CHANGE"):
            _, report = self.invoke(args + run + ["--console-ready"])
            self.assertEqual(report["devices"][self.name]["status"], status)
        write.save_config.assert_called_once()
        repeat.save_config.assert_not_called()
        repeat.send_config_set.assert_not_called()

    def test_ios_aaa_padding_preserves_policy_checks(self):
        from campus_policy import LOCAL_AAA, local_aaa_plan
        config = self.state(complete=True)[0].replace(
            "no aaa new-model", "username tester privilege 15 secret 9 REDACTED\n"
            + "\n".join(LOCAL_AAA) + " \naaa session-id common\t"
        ).replace(" login local\n", "")
        self.assertEqual(local_aaa_plan(config, "tester"), [])
        for invalid in ("", LOCAL_AAA[-1] + " if-authenticated"):
            with self.assertRaises(ValueError):
                local_aaa_plan(config.replace(LOCAL_AAA[-1], invalid), "tester")

    def test_aaa_failed_new_session_prevents_save(self):
        from campus_policy import LOCAL_AAA
        before = self.state(complete=True)
        before[0] = before[0].replace("no aaa new-model", "username tester privilege 15 secret 5 REDACTED")
        after = before.copy()
        after[0] = after[0].replace("username tester", "\n".join(LOCAL_AAA) + "\nusername tester")
        args = self.targets + ["--aaa-local"]
        preview, write = self.session(), self.session()
        self.connect.side_effect = [preview, write, NetmikoAuthenticationException(self.password)]
        preview.send_command.side_effect = before
        path, _ = self.invoke(args)
        write.send_command.side_effect = before + after
        _, report = self.invoke(args + ["--apply", "--console-ready", "--reviewed-run", path.name], 1)
        self.assertEqual(report["devices"][self.name]["stage"], "relogin")
        write.save_config.assert_not_called()
        self.assertNotIn(self.password, (self.root / "logs/automation.log").read_text())

    def test_aaa_rejects_external_policy_and_missing_local_user(self):
        from campus_policy import local_aaa_plan
        state = self.state(complete=True)[0]
        account = "username tester privilege 15 secret 8 REDACTED\n"
        for bad in (state, account + "aaa new-model\naaa authentication login default group tacacs+\n" + state,
                    account + state.replace("transport input ssh", "transport input all"),
                    "banner motd ^C\n" + account + "^C\n" + state):
            with self.assertRaises(ValueError):
                local_aaa_plan(bad, "tester")
        for flag in ("--aaa-local", "--vlan-demo"):
            with self.assertRaises(SystemExit):
                app.main(["--site", "HQ", flag])
        self.connect.assert_not_called()

    def test_vlan_demo_full_lifecycle_and_collision(self):
        before = self.state(complete=True)
        after = before.copy()
        after[2] += "\n998 TVI_STEP9_DEMO active"
        conflict = before.copy()
        conflict[2] += "\n998 PRODUCTION active"
        args = self.targets + ["--vlan-demo"]
        conn = self.session()
        self.connect.return_value = conn
        conn.send_command.side_effect = before * 2 + after * 3 + conflict
        path, _ = self.invoke(args)
        apply = args + ["--apply", "--reviewed-run", path.name]
        self.invoke(apply)
        self.invoke(apply)
        self.invoke(apply, 1)
        self.assertEqual(conn.send_config_set.call_args.args[0], ["vlan 998", "name TVI_STEP9_DEMO", "exit"])
        conn.send_config_set.assert_called_once()
        conn.save_config.assert_called_once()

    def test_fleet_evidence_rejects_drift_and_missing_files(self):
        from check_fleet import check
        device = next(d for d in load_inventory(BASE / "inventory.yaml") if d["hostname"] == self.name)
        (self.root / "inventory.yaml").write_text(yaml.safe_dump({"devices": [device]}))
        old, new = self.state(), self.state(complete=True)
        conn = self.session()
        self.connect.return_value = conn
        conn.send_command.side_effect = old[:2] + old + old[:2] + old + new + new[:2]
        args = self.targets + ["--fleet"]
        preview, _ = self.invoke(args)
        names = [self.name]
        self.assertEqual(check(self.root, preview.name, names, names)["events"], 4)
        with self.assertRaises(ValueError):
            check(self.root, preview.name, names, names, unchanged=True)
        with self.assertRaises(ValueError):
            check(self.root, preview.name, names + ["other"], names)
        run, _ = self.invoke(args + ["--apply", "--reviewed-run", preview.name])
        self.assertEqual(check(self.root, run.name, names, names)["events"], 5)
        (run / self.name / "plan.txt").write_text("")
        with self.assertRaises(ValueError):
            check(self.root, run.name, names, names)
        shutil.copy(preview / self.name / "plan.txt", run / self.name)
        next((run / "fleet_after").rglob("*.cfg")).unlink()
        with self.assertRaises(FileNotFoundError):
            check(self.root, run.name, names, names)
        (self.root / "logs/automation.log").write_text("")
        with self.assertRaises(ValueError):
            check(self.root, preview.name, names, names)

    def test_standard_vlan_apply_and_recheck(self):
        final = self.state(complete=True)
        old = final.copy()
        old[2] = "\n".join(line for line in old[2].splitlines()
                           if line.split()[0] not in {"10", "20", "30", "99"})
        conn = self.session()
        self.connect.return_value = conn
        conn.send_command.side_effect = old * 2 + final * 3
        path, _ = self.invoke(self.targets)
        args = self.targets + ["--apply", "--reviewed-run", path.name]
        self.invoke(args)
        self.invoke(args)
        self.assertEqual(conn.send_config_set.call_args.args[0][::3], ["vlan 10", "vlan 20", "vlan 30", "vlan 99"])
        conn.send_config_set.assert_called_once()
        conn.save_config.assert_called_once()

    def test_fleet_capture_brackets_changes_and_blocks_on_failure(self):
        device = next(d for d in load_inventory(BASE / "inventory.yaml") if d["hostname"] == self.name)
        devices = [device, dict(device, hostname="EDGE", host="10.10.0.3", role="edge"),
                   dict(device, hostname="LEAF", host="10.10.200.3", role="leaf", device_type="arista_eos")]
        (self.root / "inventory.yaml").write_text(yaml.safe_dump({"devices": devices}))

        def fleet():
            connections = []
            for d in devices:
                c = self.session(d["hostname"])
                c.send_command.side_effect = ["hostname " + d["hostname"] + "\nend", "Interface IP-Address"]
                connections.append(c)
            return connections
        args = self.targets + ["--fleet"]
        preview, write = self.session(), self.session()
        preview.send_command.side_effect = self.state()
        write.send_command.side_effect = self.state() + self.state(complete=True)
        first, second, third, last = fleet(), fleet(), fleet(), fleet()
        last[1] = ReadTimeout(self.password)
        self.connect.side_effect = first + [preview] + second + [write] + third + last
        path, _ = self.invoke(args)
        apply = args + ["--apply", "--reviewed-run", path.name]
        self.assertEqual(app.main(self.targets + apply[-3:]), 2)
        result, _ = self.invoke(apply)
        for phase in ("fleet_before", "fleet_after"):
            self.assertEqual(len(list((result / phase).rglob("*_backup.cfg"))), 3)
        for conn in first + second + third:
            conn.send_config_set.assert_not_called()
        _, summary = self.invoke(apply, 1)
        self.assertEqual(summary["counts"]["skipped"], 1)
        self.assertEqual(summary["result"], "FAILED")
        self.assertEqual(self.connect.call_count, 14)
        log = self.root / "logs/automation.log"
        self.assertEqual(log.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(self.password, log.read_text())
        events = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertTrue(any(e["error"] == "ReadTimeout" for e in events))
        self.assertTrue(any(e["status"] == "VERIFIED_SAVED" for e in events))

    def test_planned_inventory_selection_and_roles(self):
        from build_inventory import select
        rows = select([])
        path = self.root / "inventory.yaml"
        path.write_text(yaml.safe_dump({"devices": rows}))
        self.assertEqual(len(load_inventory(path)), 24)
        switches = [d for d in rows if eligible(d, policy()[1])]
        self.assertEqual(switches, load_inventory(BASE / "inventory.yaml"))
        self.assertEqual(select(["TVI-HQ-EDGE01"])[0]["host"], "10.10.0.3")
        self.assertEqual(select(["TVI-HQ-SPINE01"])[0]["device_type"], "arista_eos")
        for suffix, octet in zip(("SPINE01", "SPINE02", "LEAF01", "LEAF02"), range(13, 17)):
            endpoint = select(["TVI-HQ-" + suffix])[0]
            self.assertEqual(endpoint["host"], f"10.10.1.{octet}")
            self.assertEqual(endpoint["role"], suffix[:-2].lower())
        for names in [["UNKNOWN"], [self.name, self.name]]:
            with self.assertRaises(ValueError):
                select(names)
        self.connect.assert_not_called()

    def test_fleet_after_failure_never_reports_complete(self):
        from netmiko.exceptions import NetmikoTimeoutException
        from build_inventory import select
        rows = select([self.name])
        (self.root / "inventory.yaml").write_text(yaml.safe_dump({"devices": rows}))
        preview, write = self.session(), self.session()
        preview.send_command.side_effect = self.state()
        write.send_command.side_effect = self.state() + self.state(complete=True)
        pre1, pre2 = self.session(), self.session()
        pre1.send_command.side_effect = self.state()[:2]
        pre2.send_command.side_effect = self.state()[:2]
        self.connect.side_effect = [pre1, preview, pre2, write, NetmikoTimeoutException(self.password)]
        args = self.targets + ["--fleet"]
        path, _ = self.invoke(args)
        _, report = self.invoke(args + ["--apply", "--reviewed-run", path.name], 1)
        self.assertEqual(report["devices"][self.name]["status"], "VERIFIED_SAVED")
        self.assertEqual(report["result"], "FAILED")
        self.assertEqual(report["fleet_after"][self.name]["error"], "NetmikoTimeoutException")
        self.assertNotIn(self.password, (self.root / "logs/automation.log").read_text())
