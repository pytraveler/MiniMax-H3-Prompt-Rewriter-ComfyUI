"""Ref2VA edit instructions for typed and mixed reference captions."""

import pytest

from minimax_h3_rewriter import ref_edit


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
