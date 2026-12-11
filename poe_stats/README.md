# PoE stats from Aruba 2930M switches

Logs in to each 2930M, reads its PoE totals with `show power-over-ethernet`
(read-only), and saves them in one CSV. See `SPEC.md` for the full details.

CSV columns: `switch, ip, used_w, available_w, max_w`
- `used_w` = Total Power Reserved
- `available_w` = Total Remaining Power
- `max_w` = Total Available Power

## Setup (once, in WSL)

Keep this folder in your Linux home (e.g. `~/ansiblepractice`), not under `/mnt/c`.
Ansible ignores `ansible.cfg` in world-writable folders like `/mnt/c`.

```bash
source ~/aruba-env/bin/activate
pip install ansible paramiko pytest
ansible-galaxy collection install arubanetworks.aos_switch ansible.netcommon
cd poe_stats
cp .env.example .env
nano .env          # fill in ARUBA_USERNAME and ARUBA_PASSWORD
```

Then put the real switch names and IPs in `hosts.ini`.
**This repo is public: never commit real IPs.** This tells git to ignore your
local changes to `hosts.ini`:

```bash
git update-index --skip-worktree hosts.ini
# undo later with: git update-index --no-skip-worktree hosts.ini
```

## Run

From the `poe_stats` folder:

```bash
set -a; source .env; set +a      # load the login into this terminal
ansible-playbook -i hosts.ini poe_stats.yml
ansible-playbook -i hosts.ini poe_stats.yml --limit SWITCH-01   # one switch only
```

- The CSV goes to `output/poe_stats_<YYYY-MM-DD_HHMM>.csv`.
- A switch that can't be read is skipped and listed at the end, with a reason
  (`unreachable`, `login failed`, `host key changed`, `no PoE output`).
- Exit code 0 if at least one switch was read. Non-zero if none were, or if the
  login variables aren't set.
- The first connect to a new switch saves its SSH host key (see `ansible.cfg`).
  If a key later changes, that switch is skipped.

## Tests

```bash
python3 -m pytest tests -q
```

The tests never contact a real switch. `tests/samples/2930M_show_power-over-ethernet.txt`
is real output (hostname changed). Files starting with `made_up_` are made-up samples.

## Review decisions

Findings from the code review that were deliberately not changed (owner's choice):

- Host key checking is not forced on in `hosts.ini`. Not needed for this task.
- `skip_reason` returning `""` for OK and calling unknown errors `unreachable`. OK as is.
- Output parsed twice per switch, column names in two places. OK as is.
- The switch/ip/result shape built in YAML and read in Python. OK as is.
- Test IPs `10.0.0.x`. OK as is.
- Login failure and changed host key reasons: checked by hand on real switches,
  not by more tests.
- No end-to-end test for a partly successful run, file name, or summary. OK as is.
- `poe_output_dir` variable (used by tests) and the generic `unreachable` reason. OK as is.
