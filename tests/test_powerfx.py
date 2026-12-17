import pytest

from legacy_analyzer.powerfx import translate


@pytest.mark.parametrize(
    "xpath, context, expected",
    [
        ('. = ""', "my:employeeName", "IsBlank(employeeName)"),
        ("my:reason != ''", None, "!IsBlank(reason)"),
        ("string-length(.) > 500", "my:justification", "Len(justification) > 500"),
        ("my:endDate < my:startDate", None, "endDate < startDate"),
        ("my:startDate < today()", None, "startDate < Today()"),
        ('my:leaveType = "Unpaid" and my:days > 5', None, 'leaveType = "Unpaid" && days > 5'),
        ("my:days >= 10 or my:leaveType = 'Medical'", None, 'days >= 10 || leaveType = "Medical"'),
        ("count(my:expenses/my:expense) = 0", None, "CountRows(expenses) = 0"),
        ("sum(my:expenses/my:expense/my:amount) > 5000", None, "Sum(expenses, amount) > 5000"),
        ('contains(my:email, "@")', None, '"@" in email'),
        ("not(starts-with(my:costCenter, 'CC'))", None, 'Not(StartsWith(costCenter, "CC"))'),
        ("my:approver = xdUser:get-UserName()", None, "approver = User().FullName"),
    ],
)
def test_translates_common_rules(xpath, context, expected):
    assert translate(xpath, context).formula == expected


@pytest.mark.parametrize(
    "xpath",
    [
        "substring-before(my:email, '@') = ''",
        "../my:group/my:item[my:flag = 'Y']",
        "xdMath:Eval(my:items, 'my:qty * my:price') > 100",
        "normalize-space(my:code) = ''",
    ],
)
def test_refuses_what_it_cannot_translate_safely(xpath):
    t = translate(xpath)
    assert t.formula is None and "unsupported XPath" in t.reason
