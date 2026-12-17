from pathlib import Path

import pytest
from cabarchive import CabArchive, CabFile

from legacy_analyzer.infopath import analyze_form


def by(report, pattern):
    return [f for f in report.findings if f.pattern == pattern]


def test_leave_request_is_a_simple_wave_one_form(samples):
    r = analyze_form(samples / "src" / "leave-request")
    assert r.name == "LeaveRequest"
    assert (r.tier, r.wave, r.count("escalate")) == ("Simple", 1, 0)
    assert [f.name for f in r.fields if f.required] == ["employeeName", "leaveType"]
    assert r.views == ["Request"]


def test_validation_rules_become_power_fx(samples):
    r = analyze_form(samples / "src" / "leave-request")
    assert {f.power_fx for f in by(r, "validation")} == {
        "IsBlank(employeeName)",
        "endDate < startDate",
        "Len(justification) > 500",
    }
    assert by(r, "assignmentAction")[0].power_fx == "Set(requestedBy, User().FullName)"


def test_controls_are_identified_including_activex_people_picker(samples):
    r = analyze_form(samples / "src" / "leave-request")
    assert {f.pattern for f in r.findings if f.category == "control"} == {
        "PlainText",
        "ContactSelector",
        "dropdown_lookup",
        "DTPicker",
        "CheckBox",
        "Button",
    }


def test_hide_rule_is_inverted_into_visible(samples):
    r = analyze_form(samples / "src" / "leave-request")
    (hide,) = by(r, "formatting_hide")
    assert hide.power_fx == 'Visible: !(leaveType <> "Unpaid")'
    assert hide.location == "Request / justification"


def test_travel_request_escalates_code_and_web_service(samples):
    r = analyze_form(samples / "src" / "travel-request")
    assert {f.pattern for f in r.findings if f.disposition == "escalate"} == {"webServiceAdapter", "managedCode"}
    assert r.wave == 3
    assert {f.name: f.group for f in r.fields if f.repeating} == {"category": "expense", "amount": "expense"}


def test_conditions_wrap_actions_and_unknown_xpath_is_flagged(samples):
    r = analyze_form(samples / "src" / "travel-request")
    sets = {f.location: f for f in r.findings if "Flag high-cost" in f.location}
    assert next(iter(sets.values())).power_fx == 'If(Sum(expenses, amount) > 5000, Set(needsVpApproval, "true"))'
    (manual,) = by(r, "formulaUntranslated")
    assert "translate(" in manual.detail and manual.power_fx is None


def test_form_library_submit_is_a_redesign(samples):
    r = analyze_form(samples / "src" / "travel-request")
    (dav,) = by(r, "davAdapter")
    assert dav.disposition == "redesign"
    assert "folderURL=https://contoso.sharepoint.com/sites/finance/TravelRequests" in dav.detail


def test_purchase_request_redacts_database_password(samples):
    r = analyze_form(samples / "src" / "purchase-request")
    (ado,) = by(r, "adoAdapter")
    assert "Password=***" in ado.detail and "Summer2011" not in ado.detail


def test_print_view_is_not_counted_twice(samples):
    r = analyze_form(samples / "src" / "purchase-request")
    assert len(by(r, "FileAttachment")) == 1
    assert by(r, "printView")[0].location == "Print"
    assert {f.pattern for f in r.findings if f.category == "form feature"} >= {
        "digitalSignature",
        "userRoles",
        "printView",
    }


@pytest.mark.parametrize("name", ["leave-request", "travel-request", "purchase-request"])
def test_xsn_and_extracted_folder_give_the_same_report(samples, name):
    a = analyze_form(samples / "forms" / f"{name}.xsn").to_dict()
    b = analyze_form(samples / "src" / name).to_dict()
    a.pop("source"), b.pop("source")
    assert a == b


def test_rejects_files_that_are_not_templates(tmp_path: Path):
    bad = tmp_path / "notes.xsn"
    bad.write_bytes(b"hello")
    with pytest.raises(ValueError, match="not a CAB archive"):
        analyze_form(bad)
    arc = CabArchive()
    arc["readme.txt"] = CabFile(b"x")
    empty = tmp_path / "empty.xsn"
    empty.write_bytes(arc.save())
    with pytest.raises(ValueError, match="no manifest.xsf"):
        analyze_form(empty)


def test_entity_expansion_attacks_are_refused(tmp_path: Path):
    folder = tmp_path / "evil"
    folder.mkdir()
    (folder / "manifest.xsf").write_text(
        '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;">]><x>&b;</x>'
    )
    with pytest.raises(Exception, match="(?i)entit"):
        analyze_form(folder)
