# SPEC: PoE stats from Aruba 2930M switches to CSV

## Goal
An Ansible playbook that logs in to each Aruba 2930M switch, reads its PoE power
totals, and saves them all in one CSV file.

## Inputs
- `hosts.ini`: the switches, in group `aruba_2930m`, one line per switch with its IP.
  Committed with `x.x.x.x` placeholders only; the user fills in real IPs in WSL.
- Login comes from environment variables `ARUBA_USERNAME` and `ARUBA_PASSWORD`
  (filled in `.env` by the user, never in any committed file).
- Command run on each switch: `show power-over-ethernet`.
- All switches are standalone (not stacked).

## Must do
1. Run `show power-over-ethernet` on every switch in `aruba_2930m`.
2. From the output, read three whole numbers in watts (only the number; anything
   after it, like `+/- 6W`, is ignored):
   - **used_w**: "Total Power Reserved"
   - **available_w**: "Total Remaining Power"
   - **max_w**: "Total Available Power"
3. Write one CSV file with a header row and one row per switch that was read:
   `switch,ip,used_w,available_w,max_w`
4. Save the CSV as `output/poe_stats_<YYYY-MM-DD_HHMM>.csv` inside `poe_stats/`,
   creating the `output` folder if needed.
5. At the end, print the CSV path, how many switches were saved, and each skipped
   switch with its reason. Skipped switches are never written into the CSV.
6. The reading of the switch output lives in a small Python filter
   (`filter_plugins/poe.py`) so it can be tested without a real switch.

## Errors
- Switch can't be reached, login fails, or its host key has changed: skip it, keep
  going, list it as skipped. One bad switch never stops the run.
- No PoE numbers in the output (e.g. a non-PoE model): skip it, reason `no PoE output`.
- Some switches skipped, at least one read: write the CSV, exit code 0.
- Every switch skipped: no CSV, print "No switches could be read", non-zero exit code.
- `ARUBA_USERNAME` or `ARUBA_PASSWORD` not set: stop before connecting to anything,
  with the message "Set ARUBA_USERNAME and ARUBA_PASSWORD (see .env.example)",
  and a non-zero exit code.

## Safety
- Read-only: only `show` commands. No config changes, no `write memory`.
- Never print the password: `no_log: true` on any task that could show it.
- Host key checking stays on. New switch keys are saved on first connect
  (`ansible_paramiko_host_key_auto_add=true`); a changed key skips that switch.
- Each switch command has a timeout (`ansible_command_timeout=60`).
- Public repo: no real IPs in `hosts.ini`; test samples use the fake hostname
  `TEST-SWITCH-2930M`.

## Out of scope
- Stacked switches (per-member PoE).
- Per-port PoE details (`show power-over-ethernet brief`).
- "Total Power Drawn" and the `+/-` margin.
- A time stamp column, alerts or emails, Ansible Vault.
- Changing any switch setting.

## Code style
- Loops use a count variable or a while loop (`count = retries`, `while count > 0:`,
  `count = count - 1`), not `for ... in range(...)`.
- Update variables the long way: `wait = wait * 2`, not `wait *= 2`.
- Secrets come from environment variables, never hard-coded, never printed.
- Keep TLS / host key checking on. Add timeouts to network calls.
