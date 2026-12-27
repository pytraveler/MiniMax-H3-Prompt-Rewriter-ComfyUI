"""Ref2VA edit instructions for typed and mixed reference captions."""

import json

import pytest

from minimax_h3_rewriter import checks, ref_edit, repair
from minimax_h3_rewriter.api_contract import ContractError
from minimax_h3_rewriter.api_multimedia import arrange_references


@pytest.mark.parametrize("block", ["Video 2: walk\nPicture 1: dancer", "Video 1: walk", "Picture 1: dancer"])
def test_text_edit_needs_the_driving_clip_and_a_target(block):
    with pytest.raises(ValueError, match="reference_assets.*Video 1:.*Picture 1:"):
        ref_edit.instructions("Ref2VA", ref_edit.MOTION, (), None, block=block, text_only=True)


def test_typed_and_connected_references_share_the_same_roles():
    typed = ref_edit.instructions("Ref2VA", ref_edit.MOTION, (), None,
                                  block="- <Video 1> walk\n- Picture 1: dancer", text_only=True)
    mixed = ref_edit.instructions("Ref2VA", ref_edit.MOTION, ["Subject"], None, block="Video 1: walk")
    assert typed == mixed
    assert "attribute_transfer" in typed


def test_inactive_modes_keep_the_original_prompt():
    for task, mode in [("Ref2VA", ref_edit.STANDARD), ("FL2VA", ref_edit.REPLACE)]:
        edit = ref_edit.instructions(task, mode, (), None)
        assert ref_edit.extend("Original", edit) == "Original"


@pytest.mark.parametrize("mode,marker,source", [
    (ref_edit.SUBJECT, "[video editing + reference generation]", "partially_preserved"),
    (ref_edit.REMAKE, "[reference generation]", "attribute_transfer"),
])
def test_new_edits_require_driver_and_target_only_in_ref(mode, marker, source):
    assert ref_edit.input_spec()[0][:3] == ["Standard", "Motion Transfer", "Character Replacement"]
    assert mode in ref_edit.input_spec()[0]
    for roles in [[], ["Picture"], ["Video", "Audio"]]:
        with pytest.raises(ValueError, match="video.*image"):
            ref_edit.instructions("Ref2VA", mode, roles, None)
    rule = ref_edit.instructions("REF2AV", mode, ["Video", "Subject"], None)
    assert marker in rule and source in rule
    assert ref_edit.instructions("I2VA", mode, [], None) == ""
    plan = ref_edit.instructions("Ref2VA", mode, ["Video", "Picture"], None, planning=True)
    assert mode in plan and "six Ref2VA sections" not in plan


@pytest.mark.parametrize("task", ["Ref2VA", "REF2AV"])
def test_character_clothing_choice_preserves_old_mode_and_changes_only_the_outfit_source(task):
    modes, _ = ref_edit.input_spec()
    assert modes[-1] == "Character Replacement (clothing from video)"
    assert modes[2] == ref_edit.REPLACE
    groups = (ref_edit.Binding(1, "the actor", (1, 2)),)
    for mode in [ref_edit.REPLACE, ref_edit.KEEP_CLOTHING]:
        with pytest.raises(ValueError, match="video.*image"):
            ref_edit.instructions(task, mode, ["Video"], None)
        assert not ref_edit.instructions("T2VA", mode, [], None)
        bound = ref_edit.with_bindings("Swap.", groups, mode)
        assert "<Video 1> is the scene to be edited." in bound
        assert "<Picture 1> and <Picture 2>" in bound
        typed = ref_edit.instructions(task, mode, (), None, block="Video 1: dance\nPicture 1: actor", text_only=True)
        assert typed == ref_edit.instructions(task, mode, ["Video", "Picture"], None)
        assert "partially_preserved" in typed and "camera" in typed
        plan = ref_edit.instructions(task, mode, ["Video", "Subject"], None, planning=True)
        if mode == ref_edit.KEEP_CLOTHING:
            assert "original outfit from <Video 1>" in typed and "Ignore clothing in the picture" in typed
            assert "original outfit from Video 1" in plan
            assert "build and clothing from the picture" not in typed
        else:
            assert "build and clothing from the picture" in typed and "their clothing" in plan


def test_reorder_disable_and_change_role_keep_the_slot_names():
    from types import SimpleNamespace
    image = SimpleNamespace(shape=(1, 64, 64, 3))
    supplied = {f"ref_{n}": image for n in range(5)}
    layout = dict(order=["ref_4", "ref_0", "ref_2", "ref_3", "ref_1"],
                  roles={"ref_0": "Video"}, off=["ref_3"],
                  subjects={"ref_4": " bag ", "ref_1": "bag", "ref_2": "coat", "ref_3": "ignored",
                            "ref_0": "ignored", "ref_8": "disconnected"})

    def read():
        raw = json.dumps(layout)
        assets = arrange_references(supplied, raw)
        assert all(a.handed is image for a in assets)
        return ref_edit.bindings("Ref2VA", raw, ((a.spec.slot, a.spec.role) for a in assets), None)

    assert read() == (ref_edit.Binding(1, "bag", (1, 3)), ref_edit.Binding(2, "coat", (2,)))
    layout["off"].append("ref_4")
    assert read() == (ref_edit.Binding(1, "coat", (1,)), ref_edit.Binding(2, "bag", (2,)))
    layout["roles"]["ref_2"] = "Subject"
    assert read() == (ref_edit.Binding(2, "bag", (1,)),)


def test_typed_and_connected_pictures_and_prior_subject_numbers():
    raw = json.dumps({"subjects": {"picture_1": "bag", "ref_1": "bag", "mod_1": "shoes"}})
    pairs = [("ref_0", "Video"), ("ref_1", "Picture"), ("mod_1", "Picture")]
    typed = "<Subject 2> woman\n- <Picture 1> front\nPicture 3: coat"
    bindings = ref_edit.bindings("Ref2VA", raw, pairs, None, block=typed)
    assert bindings == (ref_edit.Binding(3, "bag", (1, 4)), ref_edit.Binding(4, "shoes", (5,)))
    text = ref_edit.with_bindings("Keep the coat.", bindings, ref_edit.STANDARD)
    assert "<Subject 3> is bag from <Picture 1> and <Picture 4>." in text
    assert "<Video 1>" not in text
    assert not ref_edit.bindings("FL2VA", raw, pairs, None, block=typed)
    assert not ref_edit.bindings("Ref2VA", "{}", pairs, None, block=typed)
    assert ref_edit.with_bindings("Original", (), ref_edit.SUBJECT) == "Original"


def test_subjects_check_the_same_definition_and_can_request_repair():
    groups = (ref_edit.Binding(1, "bag", (1, 2)),)
    good = "<Subject 1> is the bag shown in <Picture 2> and <Picture 1>."
    bad = "<Subject 1> is the bag from <Picture 1>.\n<Picture 2> is blue."
    assert not checks._bindings(good, groups)
    for wrong in [bad, bad.replace("<Picture 2>", "<Subject 2> from <Picture 2>"), ""]:
        issues = checks._bindings(wrong, groups)
        assert len(issues) == 1 and issues[0].level == checks.WARN
        assert "<Picture 1> and <Picture 2>" in repair.instruct(issues)


@pytest.mark.parametrize("name", [123, "x" * 121, "<Picture 7>", "bag\nclip"])
def test_invalid_assignment_rejected(name):
    with pytest.raises(ValueError, match="subject name"):
        ref_edit.bindings("Ref2VA", json.dumps({"subjects": {"ref_0": name}}), [("ref_0", "Picture")], None)
    with pytest.raises(ContractError, match="assignments"):
        arrange_references({}, '{"subjects":{"wrong":"bag"}}')
