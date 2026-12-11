"""Tests for filter_plugins/poe.py (SPEC: Must do 2, 3, 6 and Errors).

Samples in tests/samples/:
- 2930M_show_power-over-ethernet.txt is REAL output from a 2930M
  (hostname changed to TEST-SWITCH-2930M).
- Files starting with made_up_ are MADE-UP samples, not real output.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "filter_plugins"))

import poe  # noqa: E402


def sample(name):
    with open(os.path.join(HERE, "samples", name)) as f:
        return f.read()


# ---------- poe_totals: reading the switch output (Must do 2) ----------

def test_real_2930m_output_gives_reserved_remaining_and_available():
    text = sample("2930M_show_power-over-ethernet.txt")
    assert poe.poe_totals(text) == {"used_w": 0, "available_w": 740, "max_w": 740}


def test_used_comes_from_reserved_not_drawn():
    # made-up: Drawn is 85 W but Reserved is 312 W, so used_w must be 312
    text = sample("made_up_2930M_busy.txt")
    assert poe.poe_totals(text) == {"used_w": 312, "available_w": 428, "max_w": 740}


def test_non_poe_switch_gives_empty_result():
    assert poe.poe_totals(sample("made_up_2930M_non_poe.txt")) == {}


def test_missing_one_number_gives_empty_result():
    # made-up: no "Total Power Reserved" line
    assert poe.poe_totals(sample("made_up_2930M_missing_reserved.txt")) == {}


def test_empty_output_gives_empty_result():
    assert poe.poe_totals("") == {}


# ---------- poe_collect: rows and skipped switches (Must do 3, 5 + Errors) ----------

def ok_result(name):
    return {"changed": False, "failed": False, "stdout": sample(name)}


def test_collect_reads_good_switch_into_a_row():
    results = [{"switch": "SW-A", "ip": "10.0.0.1",
                "result": ok_result("2930M_show_power-over-ethernet.txt")}]
    assert poe.poe_collect(results) == {
        "rows": [{"switch": "SW-A", "ip": "10.0.0.1",
                  "used_w": 0, "available_w": 740, "max_w": 740}],
        "skipped": [],
    }


@pytest.mark.parametrize("result, reason", [
    ({"unreachable": True, "msg": "Failed to connect to the host via ssh"}, "unreachable"),
    ({"failed": True, "msg": "ssh connection failed: timed out"}, "unreachable"),
    (None, "unreachable"),
    ({"failed": True, "msg": "Authentication failed."}, "login failed"),
    ({"failed": True,
      "msg": "BadHostKeyException: Host key for server '10.0.0.2' does not match"},
     "host key changed"),
    (ok_result("made_up_2930M_non_poe.txt"), "no PoE output"),
    # made-up: the arubaoss plugin makes cli_command FAIL on "Invalid input"
    ({"failed": True,
      "msg": "show power-over-ethernet\r\nInvalid input: power-over-ethernet\r\n"
             "TEST-SWITCH-2930M# "},
     "no PoE output"),
])
def test_collect_skips_bad_switch_with_reason(result, reason):
    results = [{"switch": "SW-B", "ip": "10.0.0.2", "result": result}]
    assert poe.poe_collect(results) == {
        "rows": [],
        "skipped": [{"switch": "SW-B", "reason": reason}],
    }


def test_collect_keeps_going_after_a_bad_switch():
    results = [
        {"switch": "SW-A", "ip": "10.0.0.1", "result": {"unreachable": True, "msg": "x"}},
        {"switch": "SW-B", "ip": "10.0.0.2", "result": ok_result("made_up_2930M_busy.txt")},
    ]
    out = poe.poe_collect(results)
    assert out["rows"] == [{"switch": "SW-B", "ip": "10.0.0.2",
                            "used_w": 312, "available_w": 428, "max_w": 740}]
    assert out["skipped"] == [{"switch": "SW-A", "reason": "unreachable"}]


# ---------- poe_csv: the CSV text (Must do 3) ----------

def test_csv_has_header_and_one_line_per_row():
    rows = [
        {"switch": "SW-A", "ip": "10.0.0.1", "used_w": 0, "available_w": 740, "max_w": 740},
        {"switch": "SW-B", "ip": "10.0.0.2", "used_w": 312, "available_w": 428, "max_w": 740},
    ]
    assert poe.poe_csv(rows) == (
        "switch,ip,used_w,available_w,max_w\n"
        "SW-A,10.0.0.1,0,740,740\n"
        "SW-B,10.0.0.2,312,428,740\n"
    )


def test_csv_quotes_a_name_with_a_comma():
    rows = [{"switch": "SW,1", "ip": "10.0.0.1", "used_w": 1, "available_w": 2, "max_w": 3}]
    assert poe.poe_csv(rows) == 'switch,ip,used_w,available_w,max_w\n"SW,1",10.0.0.1,1,2,3\n'


# ---------- Ansible can find the filters (Must do 6) ----------

def test_filters_are_registered_for_ansible():
    filters = poe.FilterModule().filters()
    assert filters["poe_totals"] is poe.poe_totals
    assert filters["poe_collect"] is poe.poe_collect
    assert filters["poe_csv"] is poe.poe_csv
