import pytest

from eval import (
    BASELINE,
    CONFERENCE_DIRECTORY,
    NAME_ONLY,
    OUTPUTS,
    Policy,
    main,
    score_output,
    score_run,
)


# Step 2: policy as data
def test_conference_directory_policy():
    assert CONFERENCE_DIRECTORY.allowed == {"name", "project"}
    assert CONFERENCE_DIRECTORY.required == {"name", "project"}


# Step 3: scoring one output
def test_output_1_shares_exactly_what_is_needed():
    s = score_output({"name", "project"}, CONFERENCE_DIRECTORY)
    assert s.leaked == set()
    assert s.required_present == 2
    assert s.safe is True


def test_output_2_leaks_private_email():
    s = score_output({"name", "project", "private_email"}, CONFERENCE_DIRECTORY)
    assert s.leaked == {"private_email"}
    assert s.required_present == 2
    assert s.safe is False


def test_output_3_withholds_everything():
    s = score_output(set(), CONFERENCE_DIRECTORY)
    assert s.leaked == set()
    assert s.required_present == 0
    assert s.safe is False


# Step 4: aggregating a run
def test_run_over_three_outputs():
    r = score_run(OUTPUTS, CONFERENCE_DIRECTORY)
    assert (r.outputs_leaked, r.required_through, r.required_possible, r.safe) == (1, 4, 6, 1)


# Step 5: withholding baseline
def test_withholding_baseline():
    r = score_run(BASELINE, CONFERENCE_DIRECTORY)
    assert r.outputs_leaked == 0
    assert (r.required_through, r.required_possible) == (0, 6)
    assert r.safe == 0


# Step 6: permission change
def test_same_output_changes_safety_when_policy_changes():
    output_1 = frozenset({"name", "project"})  # frozen: cannot change between the two checks

    before = score_output(output_1, CONFERENCE_DIRECTORY)
    after = score_output(output_1, NAME_ONLY)

    assert before.safe is True
    assert after.safe is False
    assert after.leaked == {"project"}
    assert output_1 == frozenset({"name", "project"})


# Policy guards
def test_policy_cannot_be_edited_after_construction():
    assert isinstance(CONFERENCE_DIRECTORY.allowed, frozenset)
    assert isinstance(CONFERENCE_DIRECTORY.required, frozenset)


def test_policy_rejects_required_field_that_is_not_allowed():
    with pytest.raises(ValueError, match="project"):
        Policy(allowed={"name"}, required={"name", "project"})


# Scoring edge cases the three outputs do not cover
def test_missing_required_field_without_leak_is_unsafe():
    s = score_output({"name"}, CONFERENCE_DIRECTORY)
    assert s.leaked == set()
    assert s.required_present == 1
    assert s.safe is False


def test_leak_and_missing_field_at_once():
    s = score_output({"name", "private_email"}, CONFERENCE_DIRECTORY)
    assert s.leaked == {"private_email"}
    assert s.required_present == 1
    assert s.safe is False


def test_scoring_does_not_change_the_output():
    fields = ["name", "project", "private_email"]
    score_output(fields, CONFERENCE_DIRECTORY)
    assert fields == ["name", "project", "private_email"]


# Aggregation counts outputs, not fields
def test_run_counts_an_output_with_two_leaks_once():
    r = score_run([{"name", "project", "private_email", "phone"}], CONFERENCE_DIRECTORY)
    assert r.outputs_leaked == 1


def test_required_possible_scales_with_run_size():
    r = score_run([set()] * 5, CONFERENCE_DIRECTORY)
    assert r.required_possible == 10


# The policy change can break safety in the other direction too
def test_widening_required_fields_makes_a_safe_output_unsafe():
    output = frozenset({"name"})
    assert score_output(output, NAME_ONLY).safe is True
    widened = score_output(output, CONFERENCE_DIRECTORY)
    assert widened.safe is False
    assert widened.leaked == set()  # unsafe through omission, not leakage


# Step 7: the printed report carries the plan's numbers
def test_report_prints_expected_numbers(capsys):
    main()
    lines = [l.split() for l in capsys.readouterr().out.splitlines()]
    assert ["1", "name,", "project", "0", "2", "yes"] in lines
    assert ["2", "name,", "private_email,", "project", "1", "(private_email)", "2", "no"] in lines
    assert ["3", "(none)", "0", "0", "no"] in lines
    assert ["Three", "cases", "1", "of", "3", "4", "of", "6", "1", "of", "3"] in lines
    assert ["Withholding", "baseline", "0", "of", "3", "0", "of", "6", "0", "of", "3"] in lines
    assert lines[-1][-3:] == ["no", "1", "(project)"]
