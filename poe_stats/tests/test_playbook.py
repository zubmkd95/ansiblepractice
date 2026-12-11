"""Runs the real playbook and inventory with ansible-playbook / ansible.

No real switch is ever contacted: these tests use fake inventories where the
"switches" can't run cli_command, or stop before connecting.
The password values here are dummy test strings, not real secrets.
"""
import json
import os
import subprocess

import pytest
import yaml

POE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYBOOK = os.path.join(POE_DIR, "poe_stats.yml")
HOSTS = os.path.join(POE_DIR, "hosts.ini")
DUMMY_PASSWORD = "dummy-test-pw-8431"


def clean_env(**extra):
    env = dict(os.environ)
    env.pop("ARUBA_USERNAME", None)
    env.pop("ARUBA_PASSWORD", None)
    env["ANSIBLE_NOCOLOR"] = "1"
    env.update(extra)
    return env


def run_playbook(inventory, out_dir, env):
    return subprocess.run(
        ["ansible-playbook", "-i", str(inventory), PLAYBOOK,
         "-e", "poe_output_dir=" + str(out_dir)],
        cwd=POE_DIR, env=env, capture_output=True, text=True, timeout=120,
    )


@pytest.fixture
def fake_inventory(tmp_path):
    # Two "switches" with a local connection: cli_command can't run on them,
    # so both fail without touching the network.
    inv = tmp_path / "fake_hosts.ini"
    inv.write_text(
        "[aruba_2930m]\n"
        "SW-A ansible_host=127.0.0.1 ansible_connection=local\n"
        "SW-B ansible_host=127.0.0.1 ansible_connection=local\n"
    )
    return inv


# ---------- syntax ----------

def test_playbook_passes_syntax_check():
    r = subprocess.run(["ansible-playbook", "--syntax-check", "-i", HOSTS, PLAYBOOK],
                       cwd=POE_DIR, env=clean_env(), capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr


# ---------- Errors: missing login variables ----------

@pytest.mark.parametrize("env_vars", [
    {},
    {"ARUBA_USERNAME": "testuser"},
    {"ARUBA_PASSWORD": DUMMY_PASSWORD},
])
def test_missing_login_vars_stops_before_any_switch(env_vars, fake_inventory, tmp_path):
    out_dir = tmp_path / "out"
    r = run_playbook(fake_inventory, out_dir, clean_env(**env_vars))
    output = r.stdout + r.stderr
    assert r.returncode != 0
    assert "Set ARUBA_USERNAME and ARUBA_PASSWORD (see .env.example)" in output
    assert "SW-A" not in output and "SW-B" not in output  # never got to the switches
    assert not out_dir.exists() or list(out_dir.iterdir()) == []


# ---------- Errors: every switch skipped ----------

def test_all_switches_skipped_gives_no_csv_and_nonzero_exit(fake_inventory, tmp_path):
    out_dir = tmp_path / "out"
    r = run_playbook(fake_inventory, out_dir,
                     clean_env(ARUBA_USERNAME="testuser", ARUBA_PASSWORD=DUMMY_PASSWORD))
    output = r.stdout + r.stderr
    assert r.returncode != 0
    assert "No switches could be read" in output
    assert "SW-A" in output and "SW-B" in output  # listed as skipped
    assert not out_dir.exists() or list(out_dir.iterdir()) == []


# ---------- Safety: password never printed ----------

def test_password_is_never_printed(fake_inventory, tmp_path):
    r = run_playbook(fake_inventory, tmp_path / "out",
                     clean_env(ARUBA_USERNAME="testuser", ARUBA_PASSWORD=DUMMY_PASSWORD))
    output = r.stdout + r.stderr
    assert "SW-A" in output  # the run really reached the switch tasks
    assert DUMMY_PASSWORD not in output


# ---------- Safety: read-only ----------

def test_only_show_commands_are_sent_to_switches():
    with open(PLAYBOOK) as f:
        plays = yaml.safe_load(f)
    commands = []
    count = len(plays)
    i = 0
    while i < count:
        tasks = plays[i].get("tasks", [])
        j = 0
        while j < len(tasks):
            task = tasks[j]
            if "ansible.netcommon.cli_command" in task:
                commands.append(task["ansible.netcommon.cli_command"]["command"])
            if "cli_command" in task:
                commands.append(task["cli_command"]["command"])
            j = j + 1
        i = i + 1
    assert commands, "playbook sends no commands"
    assert all(c.strip().startswith("show ") for c in commands), commands


# ---------- hosts.ini (Inputs + Safety) ----------

def inventory_vars(env):
    r = subprocess.run(
        ["ansible", "aruba_2930m", "-i", HOSTS, "-m", "ansible.builtin.debug",
         "-a", "msg={{ {'user': ansible_user, 'pw_ok': ansible_password == '"
               + DUMMY_PASSWORD + "', 'host': ansible_host,"
               " 'auto_add': ansible_paramiko_host_key_auto_add | bool,"
               " 'timeout': ansible_command_timeout | int,"
               " 'hkc': ansible_host_key_checking | default(true) | bool} | to_json }}"],
        cwd=POE_DIR, env=env, capture_output=True, text=True, timeout=120,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    found = []
    lines = r.stdout.splitlines()
    count = len(lines)
    i = 0
    while i < count:
        line = lines[i].strip()
        if line.startswith('"msg":'):
            found.append(json.loads(json.loads(line[len('"msg":'):].strip().rstrip(","))))
        i = i + 1
    assert found, r.stdout
    return found


def test_hosts_ini_reads_login_from_env_and_keeps_safe_settings():
    found = inventory_vars(clean_env(ARUBA_USERNAME="testuser",
                                     ARUBA_PASSWORD=DUMMY_PASSWORD))
    count = len(found)
    i = 0
    while i < count:
        h = found[i]
        i = i + 1
        assert h["user"] == "testuser"
        assert h["pw_ok"] is True
        assert h["host"] == "x.x.x.x"          # placeholders only, public repo
        assert h["auto_add"] is True
        assert h["timeout"] == 60
        assert h["hkc"] is True                 # host key checking never turned off


# ---------- Safety: no_log on tasks that log in or copy switch results (review S1/P5) ----------

def test_tasks_that_log_in_or_copy_results_use_no_log():
    with open(PLAYBOOK) as f:
        plays = yaml.safe_load(f)
    risky = []
    count = len(plays)
    i = 0
    while i < count:
        tasks = plays[i].get("tasks", [])
        j = 0
        while j < len(tasks):
            task = tasks[j]
            logs_in = "ansible.netcommon.cli_command" in task or "cli_command" in task
            copies_results = "hostvars" in yaml.safe_dump(task)
            if logs_in or copies_results:
                risky.append(task)
            j = j + 1
        i = i + 1
    assert len(risky) >= 2, "expected the switch task and the gather task"
    k = 0
    while k < len(risky):
        assert risky[k].get("no_log") is True, risky[k].get("name")
        k = k + 1


# ---------- Safety: new host keys saved on first connect (review P3) ----------

def test_ansible_cfg_turns_on_host_key_auto_add_for_network_cli():
    # network_cli only reads this from ansible.cfg [paramiko_connection]
    # or ANSIBLE_HOST_KEY_AUTO_ADD, not from hosts.ini.
    import configparser
    cfg = configparser.ConfigParser()
    assert cfg.read(os.path.join(POE_DIR, "ansible.cfg")), "poe_stats/ansible.cfg missing"
    assert cfg.getboolean("paramiko_connection", "host_key_auto_add") is True
