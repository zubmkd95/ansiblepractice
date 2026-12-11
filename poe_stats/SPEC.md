# SPEC: PoE stats from Aruba 2930M switches to CSV

## Goal
An Ansible playbook that logs in to each Aruba 2930M switch, reads its PoE power
totals, and saves them all in one CSV file.

## Inputs
- `hosts.ini`: the switches, in group `aruba_2930m`, one line per switch with its IP.
- Login comes from environment variables `ARUBA_USERNAME` and `ARUBA_PASSWORD`
  (filled in `.env` by the user, never in any committed file).
- Command run on each switch: `show power-over-ethernet`.

## Must do
1. Run `show power-over-ethernet` on every switch in `aruba_2930m`.
2. From the output, read three numbers in watts:
   - **used_w**: "Total used Power"
   - **available_w**: "Total Remaining Power" (power still free)
   - **max_w**: "Total Available Power" (the switch's full PoE budget)
3. Write one CSV file with a header row and one row per switch:
   `switch,ip,used_w,available_w,max_w,collected_at`
4. Save the CSV as `output/poe_stats_<YYYY-MM-DD_HHMM>.csv` inside `poe_stats/`,
   creating the `output` folder if needed.
5. At the end, print the CSV path, how many switches were saved, and the names of
   any switches that were skipped.
6. The reading of the switch output lives in a small Python filter
   (`filter_plugins/poe.py`) so it can be tested without a real switch.

## Errors
- Switch can't be reached or login fails: skip it, keep going with the others,
  list it as skipped at the end. One bad switch never stops the run.
- Output can't be read (numbers missing): skip that switch, list it as skipped
  with the reason "could not read PoE output".
- `ARUBA_USERNAME` or `ARUBA_PASSWORD` not set: stop before connecting to anything,
  with the message "Set ARUBA_USERNAME and ARUBA_PASSWORD (see .env.example)",
  and exit with a non-zero code.

## Safety
- Read-only: only `show` commands. No config changes, no `write memory`.
- Never print the password: `no_log: true` on any task that could show it.
- Do not turn off SSH host key checking in these files.
- Each switch command has a timeout (`ansible_command_timeout=60`).

## Out of scope
- Per-port PoE details (`show power-over-ethernet brief`).
- Alerts or emails when PoE is high.
- Ansible Vault.
- Changing any switch setting.

## Code style
- Loops use a count variable or a while loop (`count = retries`, `while count > 0:`,
  `count = count - 1`), not `for ... in range(...)`.
- Update variables the long way: `wait = wait * 2`, not `wait *= 2`.
- Secrets come from environment variables, never hard-coded, never printed.
- Keep TLS / host key checking on. Add timeouts to network calls.
