"""Tests for Swedish personal identity numbers. pii-scan: synthetic"""

import pytest

from regkit_privacy.pnr import is_valid_pnr, luhn_ok, with_check_digit

pytestmark = pytest.mark.req("SH-PII")

SYNTHETIC_NINE_DIGITS = "811218987"
BASE = SYNTHETIC_NINE_DIGITS


def test_check_digit_makes_a_luhn_valid_number() -> None:
    assert luhn_ok(with_check_digit(BASE))


def test_wrong_check_digit_fails() -> None:
    full = with_check_digit(BASE)
    wrong = full[:-1] + str((int(full[-1]) + 1) % 10)
    assert not luhn_ok(wrong)


@pytest.mark.parametrize(
    "fmt",
    ["{d6}-{d4}", "{d6}+{d4}", "{d6}{d4}", "19{d6}-{d4}", "19{d6}{d4}"],
)
def test_valid_formats_are_found(fmt: str) -> None:
    full = with_check_digit(BASE)
    text = fmt.format(d6=full[:6], d4=full[6:])
    assert is_valid_pnr(text)


def test_impossible_date_is_not_a_pnr() -> None:
    month_13 = with_check_digit("811318987")
    assert not is_valid_pnr(month_13)


def test_coordination_number_day_plus_60_is_valid() -> None:
    day_18_plus_60 = with_check_digit("811278987")
    assert is_valid_pnr(day_18_plus_60)


def test_check_digit_follows_the_luhn_rule() -> None:
    assert with_check_digit("123456789") == "1234567897"
    assert with_check_digit("090000000") == "0900000001"


@pytest.mark.parametrize("date6", ["810101", "810131", "811231", "810161", "810191"])
def test_first_and_last_days_and_months_are_valid(date6: str) -> None:
    assert is_valid_pnr(with_check_digit(date6 + "987"))


@pytest.mark.parametrize("date6", ["810132", "810100", "810001", "810160", "810192"])
def test_days_and_months_out_of_range_are_not_a_pnr(date6: str) -> None:
    assert not is_valid_pnr(with_check_digit(date6 + "987"))
