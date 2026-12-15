from eval import (
    BASELINE,
    CONFERENCE_DIRECTORY,
    NAME_ONLY,
    OUTPUTS,
    Policy,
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
