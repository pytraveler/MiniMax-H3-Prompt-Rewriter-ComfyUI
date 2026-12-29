# Changelog

[Русская версия](CHANGELOG_RU.md)

The version in `pyproject.toml`, the git tag and the release on GitHub always say
the same thing; the release workflow refuses a tag that disagrees with
`pyproject.toml`, or one that neither changelog has a section for.

## 0.43.0 - 2026-12-29

- **Creative Candidate Lab** in Universal Writer and API Universal Writer generates two to four prompts in one writer response. Compare and edit them side by side before rendering.
- Save individual cards to the Prompt library or regenerate one while keeping the others. **Use this** passes your choice downstream on the next run without calling the model again. The workflow retains the cards and selection.

## 0.42.0 - 2026-12-27

### Added

- **Gemma Prompt Extend** and **Gemma Prompt Extend Options** run Wuli-art's Gemma 4 models locally. E4B and 12B each cover all five H3 tasks. Model list includes six original SFT files (BF16, FP8 scaled and INT8) and ten GGUF conversions (Q3_K_M through Q8_0). ComfyUI loads SFT directly. The node fetches a matching projector for GGUF and verifies the default instructions for both formats. Start with workflow 14.
- Two new LightX2V prompt modes for Ref2VA. **Subject Replacement** changes selected objects, outfits, people or places. **Creative Remake** restages a clip with new subjects while retaining its timing, camera moves and transitions.
- **Subjects** links several pictures to one subject. The chips show the shared number. Assignments follow enabled pictures through reordering, and the H3 self-check warns about missing links. MultiClip Writer applies the same mapping to the outline, every window and individual clip rewrites.
- **Character Replacement** can keep each outfit from the original clip or take it from the new character's picture. Pictures remain the default.
- In **LoRA Triggers**, enable **Exact** per row to preserve case, punctuation and spacing, including a trailing comma and space.

### Fixed

- The **+ instr** dialog opens in the center again in Gemma Prompt Extend, Qwen Rewriter, API Universal Writer, MultiClip Writer and Image Prompt Writer. Drag an edge or corner to resize it, or expand it to fill the tab. The browser remembers separate sizes for editors with one, two or three fields.

## 0.41.1 - 2026-12-25

### Fixed

- **Multi Reference Caption** no longer raises a `NameError` when the number of active references changes with `repeat_last` enabled (#26). The node reuses captions in order, generates any missing ones and drops extra captions.

## 0.41.0 - 2026-12-24

### Added

- **Last reasoning** in Qwen Rewriter and API Universal Writer keeps the available reasoning from the latest model attempt, including a token limit or interruption (#25). The window shows the model, status and output token count when known. Resize or maximize it, copy the text or clear the preview.
- Previews stay in the originating browser tab until cleared or reloaded. Failed generations leave the last successful prompt available to `repeat_last`.

## 0.40.0 - 2026-12-24

### Added

- MiniMax-H3 MultiClip Writer plans a story and writes connected H3 prompts with a local GGUF or API profile. Use the storyboard editor to adjust prompts and timing or regenerate one clip.
- Export text to LongMedia Planner, including the legacy 0.4.40 format. The optional MiniMax-H3 LongMedia Plan node passes durations to Cameras or Setup. Generic MultiClip produces readable sections.
- LightX2V Windows samples Video 1 at each interval and exports an ordered JSON array for Ref2VA edits, including Motion Transfer and Character Replacement.
- Example 13, Edit a storyboard, runs without model weights, an API key or LongMedia.

## 0.39.0 - 2026-12-22

### Added

- **Motion Transfer** takes the movement from the first enabled video and keeps the characters and setting from the reference images.
- **Character Replacement** swaps selected performers for the pictured characters while preserving the original scene, camera work and actions. Use **+ instr** on an image chip to identify the performer.
- Both modes write a single Ref2VA prompt in Prompt Writer (Ref2VA), Universal Writer, API Universal Writer, Qwen Rewriter, Prompt Rewriter Omni and the Omni tab of Universal Rewriter. Existing workflows use **Standard** by default.
- Chip hints explain each reference's role. If the video or image is missing, the node tells you what to enable before generation. In the text-only Prompt Writer, describe them on separate lines starting with `Video 1:` and `Picture 1:` in `reference_assets`.

## 0.38.0 - 2026-11-30

### Added

- **MiniMax-H3 RefMod Stack** groups saved RefMods from **Browse RefMods**. Reorder cards, toggle look and sound independently, set strength and copies per channel, and save named presets.
- **MiniMax-H3 Reference Adapter** accepts `H3_REF_MODS` from Fantastic H3 RefMod Stack. Ref2VA writers can mix stack components with regular references. **Reference Encode** receives their order, original latents and strengths.
- The Stack caches the first decoded frame as a 96x96 JPEG. After one run with the H3 video VAE, the node and library can show the preview after a ComfyUI restart.

### Fixed

- Universal Rewriter restores widget values from workflows saved before the RefMod strip was added, including numeric inputs such as `duration`.
- Qwen Rewriter shows how to enable a reference when Ref2VA has none. Bypass can pass through the original prompt with all references disabled.

## 0.37.0 - 2026-11-23

### Added

- Star catalog entries or models found on disk in **Model list**. Favorites appear first in the corresponding node dropdowns. Search by name or file and filter by availability.
- Select a model directly from **Model list**. Nodes with multiple model fields have a button for each field, such as **Captioner models** and **Writer models**. Each row shows the model folder or download destination relative to its configured directory.
- Enable **Search nested folders** in **Model list** to find and use models deeper in the configured model directories. The setting applies to the whole pack and starts off. **Rescan folders** refreshes the editor and node dropdowns after you copy model files.

### Changed

- Model dropdowns put **[On disk]**, **[Download needed]** or **[Files missing]** before the model name. Workflows store the original model value.
- **On disk** requires nonempty files, including the `mmproj` for multimodal GGUF and all shards listed in a safetensors index.

## 0.36.0 - 2026-11-20

### Added

- MiniMax-H3 Image Prompt Writer expands text-to-image and edit requests with up to 16 ordered image references. Connect its prompt and canvas dimensions to MiniMax H3 Image Conditioning.
- Image prompt expansion can use Local CLIP, a Local GGUF model, a Chat Completions model through API Writer, or MiniMax Context IR. Local GGUF uses a vision model with its matching projector for Image Edit.
- **System prompts...** in Rewriter Options, API Writer Options and Qwen Rewriter Options saves reusable guides. Create one from scratch, copy the default guide or import a UTF-8 `.md` or `.txt` file. The selected file applies when the writer's `system_prompt` is empty.

## 0.35.0 - 2026-11-12

### Added

- Qwen Rewriter and Qwen Rewriter Options for LightX2V's full Qwen3.5 9B and Qwen3.8 27B FL2VA/Ref2VA checkpoints, through Transformers SFT or an owned GGUF server.
- Ordered top reference chips, input checkboxes, per-reference instructions, first/last-frame tasks, sampled video, explicit sound descriptions, original reference passthrough, bypass/repeat and prompt-library controls.
- A separate model-list section with four original SFT checkpoints and their Q5_K_M/Q4_K_M conversions with matching F16 vision projectors, hosted under pytraveler on Hugging Face.
- Conversion tooling with source/file hashes and model cards, plus workflow 12 for the full Qwen model. Thinking and the final prompt use separate outputs; cancellation and unload release the node's owned runtime.
- Qwen setup guides in English, Russian and Chinese, updated README introductions and model comparisons, and links to both original SFT and GGUF weights.

### Fixed

- Qwen missing sound descriptions now show an actionable Stopped notification with reference labels, input slots and exact editor controls. Enabled audio/clip-sound chips have a red ! with a tooltip and a shortcut to the instructions editor.

## 0.34.0 - 2026-11-08

### Added

- GGUF captioner thinking control (`off` by default, `auto`, `on`) in Rewriter Options. Reads supported flags through cached `--help` probes and uses a compatible sibling server for a single reference when the CLI cannot set thinking (#24).
- API Universal Writer for T2VA, I2VA, FL2VA, L2VA and Ref2VA through configured local or remote Chat Completions servers. Sends the guide or custom system message, raw request and enabled references; original references pass through.
- JPEG images, sampled video frames with timestamps, WAV audio, decoded RefMods and an explicit descriptions mode. Model capabilities and limits are declared per connection and model.
- API providers editor with model selection, encrypted key replacement, and Test connection for unsaved settings. Windows uses current-user DPAPI; Linux/server storage uses an operator-supplied AES-GCM master key. Remote editing requires HTTPS and an administrator token.
- API Writer Options, shared reference controls, bypass/repeat badges, prompt-library support, a portable API workflow, Russian node descriptions/tooltips and a Russian setup guide.

### Fixed

- Empty GGUF captions stop the run with a caption-specific error; cancelling server startup releases the child process (#24).
- Cancelled streaming API requests close their connection, allowing supporting servers/proxies to cancel generation; network errors are never retried automatically.
- Removed reference previews release media requests and hover timers. Closing instruction and preset windows releases listeners, playback and observers; removing Effect Embeddings aborts client polling.
- Linked API configuration paths retain their specific rejection message instead of being reported as a generic unavailable location.

## 0.33.0 - 2026-11-04

### Added

- P-H3 Prompt Writer with Text2Image and Image2Image modes, using Pruna's native prompt upsampler through Load CLIP. Requires ComfyUI 0.44.0 or newer.
- Ordered image references, per-reference roles, keep instructions and matching canvas outputs. Visual RefMods expand to pictures for P-H3 to re-encode; audio RefMods are refused.
- Image prompt checks, library editing and repeat support, plus two P-H3 generation workflows.
- Optional use_ref_description in P-H3 Text2Image: the first active reference supplies one selected frame for a standalone prompt. The existing upsampler combines its appearance with the user request; the image generator receives text only.
- VIDEO and VHS IMAGE references with a visual frame picker: overview, nearby frames, exact frame numbers and workflow-saved selections. The same pictures reach the upsampler and generator.

### Fixed

- P-H3 RefMod thumbnails keep a single-line role above the preview; the lower mod badge identifies the source.
- P-H3 Text2Image ignores connected references instead of stopping with an error, matching Universal Writer. Its references output stays empty.
- P-H3 reference chips appear above the mode tabs without changing saved widget positions. Optional STRING/COMBO aspect_ratio overrides the picker and base-image ratio, including custom canvas ratios.

## 0.32.2 - 2026-10-26

### Fixed

- **The Ref2VA writer checks its tags against `reference_assets`.** The node
  never told the self-check which references were listed, so a `<Video 1>` or
  an `<Audio 1>` with nothing behind it passed as an ordinary Ref2VA tag. Writer
  models do add them: MiniMax's full-reference guide shows a sample
  `retention_analysis` entry for every kind of label, and a model can fill all
  of them in whatever it was given. Now a line of `reference_assets` that starts
  with a label lists that asset -- `Picture 1: ...`, `<Picture 1> is ...`, or the
  same as a list item -- and a tag with no such line is a warning; with
  `fix_once` on, the writer is asked once more. A block with no labels in it at
  all is not checked against rather than read as listing nothing. The Universal
  Writer and both caption nodes read labels by the same rule, so a hand-typed
  `<Picture 1>:` in `previous` now counts when the next number is picked.

## 0.32.1 - 2026-10-26

### Fixed

- **A writer that answers with nothing stops the node.** When a GGUF writer
  model ended its answer before writing a word, the empty answer went on as the
  prompt and the video was made from nothing -- with `self_check` off, not even
  the log said so. Every writer, rewriter and the reducer that runs a GGUF model,
  through llama-cpp-python or the official llama.cpp binaries, now stops with an
  error instead. From the binaries, the error ends with their last output, which
  says how many tokens the model ran -- the one line the report that led here
  did not have. With `greedy` on, the same input gets the same empty answer every
  time, so the error suggests turning it off or trying another writer model.
  Reference captions are unchanged: an empty one is still a warning.

## 0.32.0 - 2026-10-25

### Added

- **RefMods, read and used.** A RefMod is a reference encoded once and saved in
  `models/refmods`: the H3 VAE's latent of a picture, a clip, a stack of photos
  or a voice. The new **MiniMax-H3 RefMod** node picks one -- the files shared
  on Hugging Face, ComfyUI-MiniMaxH3Mod's single-file bundles and pairs named
  `<name>_visual` / `<name>_audio` included -- with a `visual` and an `audio`
  output, a `strength`, and optional `vae` / `audio_vae` to decode it once so a
  writer can see and hear it. None of the shared files keep pictures of
  themselves; a stack is decoded one photo at a time.
- **RefMods in the strip of the Universal Writer and the Prompt Rewriter Omni.**
  Each output goes into a square of its own, marked `mod`, and is numbered as
  what its file says it is: a clip or a stack of photos is a `<Video N>`, a
  voice an `<Audio N>`, and a picture can be a subject but not a clip. The
  Universal Writer describes it from its pictures, with what the file says --
  a stack being separate photos of one subject, a saved name, a saved
  appearance or voice -- added after the role's question, and writes a voice
  nobody decoded from its saved description. Its writer is told, ahead of each
  caption, what the file says the RefMod is -- a voice being the voice alone,
  not what plays behind it -- and which label holds the voice saved with a
  look and the look saved with a voice: the captioner reads the two apart, and
  without it a voice saved over music was taken for the music and borrowed
  for the score. The Omni adapter refuses one it
  cannot see or hear, and names the input to connect. Both hand the RefMod
  itself on in `references`.
- **MiniMax-H3 Reference Encode**, which stands in for Reference Slots and
  MiniMaxH3ReferenceToVideo together and takes the same settings. Pictures,
  clips and sounds are prepared with that node's own helpers; a RefMod is given
  to the generator as the latent it saved, in the place the writer numbered,
  and H3's text encoder is shown its pictures -- a clip at two frames a second,
  a stack every fourth photo. The order is MiniMaxH3ReferenceToVideo's, because
  the DiT matches a reference block to its label by position alone. Its
  `summary` says what went in and what it costs in tokens.
- **Template 8 - RefMods to video.** The whole chain on one screen: a RefMod
  node, the Universal Writer, and template 6's generator box with Reference
  Encode in it in place of the native reference node, the two VAEs outside it
  and shared with the RefMod node. The RefMod picker ships empty, like the
  image loaders, and an empty pick is refused as such rather than as a file
  gone missing. Template 6's note points here for a RefMod.
- **Screenshots of a RefMod in both strips** in the README, in all three
  languages.

### Changed

- **Reference Slots refuses a RefMod** and names Reference Encode: the native
  node encodes what it is given, and a RefMod is encoded already.
- **The Prompt Rewriter Omni on a safetensors base names what it cannot take.**
  That route shows the model pictures only, and its refusal used to read
  "clip, sound cannot be passed". It now names each slot and what is in it --
  a RefMod by its entry, and a stack of photos as the clip H3 reads it as --
  says it on screen too, and offers switching the squares off besides a GGUF
  base.

## 0.31.0 - 2026-10-24

### Changed

- **`trust_remote_code` is gone, and a model's own code never runs.** The switch
  on the Options node let Transformers run the Python a checkpoint ships with.
  It was off by default, but a workflow could turn it on, and ComfyUI's API,
  which asks for no login, can add any Hugging Face repository to the model
  list - on a ComfyUI reachable from the network, enough to download a model and
  run its code. The Comfy Registry flagged every version that had it (issue
  #21). A checkpoint whose `config.json` names its own code in `auto_map` is now
  refused with a message, and the tokenizer, the processor and the model are
  loaded with `trust_remote_code=False` throughout. None of the models the pack
  lists needs it.
- **Workflows saved with the switch still load.** ComfyUI restores widget values
  by position, so the removal would have moved `prompt_file`, `self_check`,
  `fix_once` and `downloader` one slot along and failed validation, as in issue
  #11. The Options node drops the old value before the rest are dealt out, for
  every layout from 0.17.2 to 0.30.0, and takes off the input slot a recent
  frontend saves alongside it. API-format workflows were never affected:
  ComfyUI ignores an input a node does not declare.
- **The registry package leaves out `tests/`, `tools/` and `.github/`.** Nothing
  in them runs in ComfyUI, and they held 10 of the 22 findings the registry's
  scanner reported for 0.28.1.

## 0.30.0 - 2026-10-18

### Added

- **A clip's own sound can be a reference of its own.** Click a clip's label
  band in the strip of the Universal Writer or the Prompt Rewriter Omni, or tick
  the new speaker box on the Universal Rewriter's `reference_video` row. On
  Ref2VA the clip's sound then takes an `<Audio N>` of its own, numbered ahead of
  every standalone sound - the order MiniMaxH3ReferenceToVideo and LightX2V's
  runner number them in - and the square reads `vid+a1`. The Universal Writer
  has the sound described as an `Audio N` line just before the clip. The Omni
  adapter hears it, handed over as a separate sound right before the clip, which
  is the only way its upstream inference ever passes a clip's sound. A
  standalone sound ahead of a sounding clip in the strip is presented after it,
  so the numbers agree. `references` says which clips were counted, and
  Reference Slots puts exactly those sounds on `video_audio_N`. A captioner that
  cannot hear is refused before anything loads, and a clip with no sound track
  is said on the node and left unnumbered.
- **Notices for references LightX2V's runner refuses.** A Ref2VA set of sounds
  alone, and a reference picture or clip narrower or wider than 1:4 to 4:1, are
  both errors there. ComfyUI's MiniMaxH3ReferenceToVideo takes them without
  checking, so the writers say so in a toast before they start rather than
  refusing.

### Changed

- **Reference Slots follows the writer.** With `soundtracks` off, a clip's sound
  goes across exactly when the writer counted it. On, every clip gets its sound
  as before, and the warning about moved labels counts only the clips the
  writer left silent.
- **A reference clip is described over what the generator keeps of it.**
  MiniMaxH3ReferenceToVideo keeps no more of a reference clip than the length of
  the video it makes, and LightX2V's runner cuts it there too. On Ref2VA the
  Omni rewriter and the Universal Writer's captioners now sample a clip's frames
  from that stretch alone, not across the whole file, and a batch of frames used
  as a clip is cut to the same count. Standalone sounds are still passed whole,
  because ComfyUI's generator encodes the whole of one.
- **The self-check lets a Ref2VA prompt cite up to `<Audio 6>`**, three standalone
  sounds and three clip sounds. The sockets still take three standalone sounds.

### Fixed

- **The Omni rewriter's snapped duration agrees with LightX2V.** The length is
  now rounded to a whole frame before it moves up to the 17n+5 grid, which is
  the order LightX2V's runner works in. Aligning the fraction instead pushed
  6.6 s to 7.29 s (175 frames where H3 makes 158), 7.3 s to 8.00 s, and 15.1 s
  to 15.79 s, past the 362 frames H3 makes at most - and the alignment line
  quoted those lengths. The duration widget's tooltip did the same arithmetic
  and has the same fix.
- **Two sounds or two clips on the Omni rewriter no longer show the model the
  last one twice.** Every reference was written into one folder under one name
  per kind - each sound as `audio.wav`, each clip's frames as `frame_000.png`
  onwards - so the second overwrote the first before llama.cpp read them. Each
  file is now named by its place in the turn.
- **A trimmed VIDEO is described over its trim.** The captioners and the Omni
  rewriter read a clip from the start of its file while Reference Slots handed
  the generator the trimmed stretch, so the description and the clip could be
  two different parts of one file. Previews and the library's thumbnails start
  at the trim as well.
- **The Universal Rewriter's Omni tab tooltip** said clips, sound and Ref2AV
  were only on the Prompt Rewriter Omni node. The tab has had Ref2VA with its
  clip and sound rows for a while.

## 0.29.0 - 2026-10-13

### Added

- **Unload model.** A button on every node that has `keep_model_loaded`. It
  unloads what the pack is keeping in memory, at once and without a run. Until
  now the only way to let a kept model go was to turn the switch off, and the
  switch is an input: the node ran again and wrote the same text a second time
  before it unloaded. Pressed while a node is still writing, the button waits
  for that run and unloads after it. Suggested in issue #20.
- **ComfyUI's `Unload Models` unloads this pack's models too.** They are not
  ComfyUI models, so its model management walked past them. The pack now hooks
  itself into `comfy.model_management.unload_all_models`, which also covers the
  `/free` route, ComfyUI's out-of-memory handler and the clean-up nodes of other
  packs: one of those between the writer and the sampler takes the writer out
  before the video model loads.

### Changed

- **`repeat_last` reads `keep_model_loaded`.** A node handing back a kept
  prompt, its own or one from the library, never reached the engine that
  honours the switch, so the model stayed whatever the switch said. With the
  switch off, such a run now unloads what the pack holds and says so in the
  caption under the node. `repeat_last` on and `keep_model_loaded` off gives the
  card back with nothing written twice.
- **A kept model no longer outlives a request to unload everything.** This
  follows from the hook, and it matters in two cases. A sampler that clears the
  card for itself by calling ComfyUI's unload takes a kept writer with it, where
  before the two competed for VRAM. And under `--disable-smart-memory` ComfyUI
  unloads all models after every workflow run, so `keep_model_loaded` holds
  within a run and not across runs.

## 0.28.1 - 2026-10-12

### Fixed

- **Qwen2.5-Omni runs on Transformers 4.57.** The Omni rewriter on a folder of
  safetensors stopped at `Unrecognized configuration class Qwen2_5OmniConfig for
  this kind of AutoModel: AutoModelForImageTextToText`. The checkpoint is a
  wrapper, and only the thinker inside it writes text; the pack found the
  thinker's class through the image-text-to-text auto mapping, which lists it
  from Transformers 5 on and not before. 4.57 ships the class all the same,
  beside the wrapper, and when no mapping names it the pack now finds it there
  by the config it is built from. Past that, a reference picture met the next
  4.57 difference: its Omni processor reads the system turn as a list of parts
  and failed on a plain string with `string indices must be integers`. The
  processor now gets every turn as parts, which the chat templates of all three
  bases render exactly as they rendered the string. The requirement stays at
  4.57.1. Issue #20.

## 0.28.0 - 2026-10-10

### Added

- **Check it lists what a repository holds.** A GGUF entry with a repository and
  no file used to be refused for having no file -- and for having no name, if
  none was typed yet. Now Check it answers the question that was being asked:
  the GGUF files in that repository, as buttons, smallest first. A click puts the
  file into the form, and a name in the style of the packaged entries
  (`Qwen2.5-Omni-7B Q4_K_M`) while none of your own is typed. The lists that run a
  pair get the projectors in a row of their own, for `mmproj`, filled in by
  themselves when the repository holds only one; once both halves are there the
  check runs and adds up the download. A model split into parts
  (`-00001-of-00003.gguf`) is counted and left out, because an entry names one
  file and only that file is downloaded. A folder on this machine in `repo` is
  listed the same way, and a file name the repository does not have brings up
  the same buttons. A name or a size typed by hand is never replaced; a size that
  disagrees with the files gets a warning instead.

- **The windows can be resized.** The prompt editor, the prompt library, the
  Model list and the bundled prompts drag from any edge or corner, fill the
  browser tab from a button in their top corner, and each kind remembers its own
  size. The prompt box in the editor grows with the window.

- **The library and the bundled prompts answer the keyboard.** The arrow keys
  walk the list without leaving the search box, Enter uses the lit record -- or
  picks the lit preset -- and a double click does the same. Both open scrolled to
  what the node is pointed at, preset #850 of the thousand included.

- **A line in the footer says what happened.** The library counts its prompts, or
  how many a search has left, and says what an edit or a delete did. The Model
  list counts the entries and says what was saved, deleted or put back, and how
  many nodes in this graph moved to an entry's new label. All of this used to go
  to the browser console, where nobody saw it.

### Changed

- **Nothing typed is thrown away without a question.** Escape or Cancel in the
  prompt editor, in "Save the last prompt" and in the Model list's entry form
  asks before closing on unsaved typing, and closes at once when nothing was
  typed. Escape is ignored while a save is on its way. "Save the last prompt" no
  longer closes on a click beside it.

- **Delete in the library asks first.** The record is gone for good -- the
  library keeps no other copy -- and the question says so, and says when the
  node's own choice goes with it.

- **Questions and failures come in the pack's own windows** rather than the
  browser's `alert` and `confirm` boxes. A dangerous question starts on Cancel,
  so a reflexive Enter does not answer it.

- **A change made from a window counts at once.** ComfyUI looks for changes on
  mouseup, which comes before the click, so Use in the library, an edited answer
  switching `repeat_last` on, an `+ instr` question set with its button and the
  like marked the workflow as modified only at the next click -- and Ctrl+Z took
  them back together with whatever came next. They now count straight away, one
  step each. Typing in a LoRA Triggers row counts as one step when the field is
  left, rather than one per letter.

- The Model list's entry form no longer underlines repository ids as spelling
  mistakes or offers the browser's typing history.

### Fixed

- **Deleting a model entry no longer clears the nodes that use it.** With nothing
  on disk to fall back to, the server leaves those nodes holding the old name, so
  that a run says the entry is gone rather than picking another model for them --
  and the window then wrote an empty value into them anyway. They keep the name
  now, and the footer says how many do.

- **A server that cannot be reached no longer leaves a window stuck.** Every
  request from the windows now comes back with an answer while ComfyUI restarts
  or is gone, so a Save button no longer stays greyed out for good. "New prompt
  file" says why a file was not made, "Edit the last prompt" says why the answer
  could not be read instead of opening an empty editor, a library that could not
  be read says so instead of "This set is empty", and the bundled prompts try
  again on the next open instead of remembering the failure.

- **"Opened" on the Open models.json button** appears only when the file did
  open, and Open guide folder says so too.

## 0.27.1 - 2026-09-29

### Fixed

- **An MTP build of the right base is no longer the wrong size.** A GGUF that
  carries a speculative-decoding draft head counts it in `block_count`, so a
  Qwen3.6-27B built with one read as 65 blocks and the rewriter refused it as
  `(wrong size for the adapter)`. The header records the head separately, in
  `nextn_predict_layers`; llama.cpp loads it only for `--spec-type draft-mtp`,
  which the pack never passes, and the adapter has no tensors for it. The shape
  check now compares the blocks without the head, and Check it mentions the head
  when there is one. Issue #18.

### Added

- **A warning when the header names another model.** The shape check cannot
  tell Qwen3.8-27B from Qwen3.6-27B: same architecture, 64 blocks of 5120.
  llama.cpp attaches the LoRA to it, to weights the LoRA was never trained on,
  and until now nothing said so. The 27B, 8B and Omni rewriters now read the
  names a GGUF gives itself (`general.name`, `general.basename` with its size
  label, every `general.base_model`) and say so on the node and in Check it when
  none of them is the adapter's base. It warns and does not refuse: those fields
  are optional and written by whoever quantised the file, so a file that names
  nothing gets no warning, and a fine-tune that names the base is taken at its
  word.

## 0.27.0 - 2026-09-26

### Added

- **Check it reads the chat template.** The 27B rewriter and the guided writers
  build their prompt from the model's own template, so a GGUF without one -- the
  base conversion of a model rather than the instruct one, typically -- passed
  every check and then stopped on the first run with "this GGUF has no embedded
  chat template". On those lists Check it now refuses such a file, and renders
  the template once on a system and a user turn, so one the pack cannot render
  is refused too. The captioners and the 8B and Omni rewriters leave the template
  to `llama-mtmd-cli`, which falls back to ChatML, so there a missing one is a
  warning.

- **The Prompt Reducer has the Model list button.** It reads the writer list, but
  was missing from the table of nodes that do: no button, and an entry added in
  the window never reached its dropdown until the page was reloaded.

- **An `on disk` tag in the Model list window** on every entry whose files are
  already here, so choosing it downloads nothing.

### Changed

- **One row per model.** An entry that had downloaded its file was offered twice:
  under its own name, and again as the `on disk:` row the folder scan found for
  that same file. The scanned row is now left out when an entry already stands
  for it -- on the machine this was written on, six such pairs across the five
  lists. A workflow saved with the `on disk:` label keeps running the same file,
  and is moved to the entry's label when it is opened.

- **A label saved before an edit keeps working.** Changing an entry's download
  size, VRAM note or note changed its label, and every workflow saved with the
  old one stopped at ComfyUI's "Value not in list". An entry is now found by its
  name: the old label passes validation, runs the entry, and is replaced by the
  new one when the workflow is opened. Renaming the entry itself still loses the
  choice in other workflows, and the edit form says which of the two a change is.

- **A model that is gone says so in words.** A dropdown value the list no longer
  has failed with "Value not in list" and forty labels; it now fails with what
  to do about it -- pick another entry, or add it back with the Model list
  button. Only what the dropdown can name passes: a path typed into an API
  prompt is refused as before.

- **Deleting an entry whose file is here moves its nodes to that file.** Its
  `on disk:` row comes back into the dropdown, and the nodes in the open graph
  that used the entry move to it. With nothing on disk they keep the value and
  the run says the entry is gone, rather than picking another model and starting
  a download.

- **The Universal Rewriter checks only the base the chosen tab runs.** An 8B entry
  deleted from the list stopped a graph that was running the 27B.

- **Editing the list reaches every node, not just the ones on the canvas.** A node
  added from the library afterwards, a workflow tab switched to later and a combo
  promoted out of a subgraph all went on offering the old list until the page
  was reloaded. The window now has ComfyUI re-read the node definitions after
  every change, in both renderers; it used to do that under Nodes 2.0 only.

### Fixed

- **A model already downloaded was downloaded again once `extra_model_paths.yaml`
  named an `LLM` folder of its own.** ComfyUI puts such a folder first, and the
  nodes looked for an entry's files in the first `LLM` folder only -- so
  everything fetched into `ComfyUI/models/LLM` before the line was added counted
  as missing, 19.5 GB for the 27B. Files are now looked for in every `LLM`
  folder, and only a new download goes to the first one. An interrupted second
  copy may have left a `.part` file in the new folder; it can be deleted.

- **A model and its projector put flat in an `LLM` folder were downloaded
  again.** A pair is fetched into a folder named after its repository, and that
  folder was the only place a pair was looked for -- so a pair sitting flat in
  `models/LLM`, fetched by an older version or by hand, counted as missing while
  Check it reported it on disk. 5 GB of Qwen3-VL-8B started downloading beside an
  exact copy of itself. A flat pair now counts when both files are in the same
  folder, and Check it asks the same question the node does. A single GGUF put by
  hand into a folder named after its repository is found too.

- **Downloads work behind an antivirus that inspects HTTPS.** An antivirus that
  scans encrypted connections re-signs huggingface.co with a root certificate it
  installs in the Windows store, so the browser opens the site and every
  download from this pack stopped at "self-signed certificate in certificate
  chain": `requests` checks certifi's bundle and nothing else. The pack's own
  requests -- the file listing, the transfer, Check it, the guides, the llama.cpp
  binaries -- now trust the system store as well as certifi. Verification stays
  on. A certificate that neither trusts gets a message saying what is likely in
  the way, and does not spend five retries on it. `huggingface_hub` and `hf_xet`
  bring their own TLS, so the `huggingface_hub` downloader still fails there; its
  error now says so and points at the built-in transfer.

- **The Universal Writer's self-check counted sockets, not labels.** A picture
  whose badge in the strip makes it a clip is `Video N` in the block the writer
  reads, and one made a subject is `Subject N`; the check still counted it as a
  picture. So a correct `<Video 2>` was reported as "cited, but only 1 video(s)
  reached this node", a `<Picture 5>` that was never written was reported as not
  cited -- and with `fix_once` on, the writer was asked to write the answer again
  to agree. Labels carried in on `previous` were not counted either. The check
  now reads the block the writer was given, and the memory and library checks
  count a badged picture as what the prompt calls it.

- **A download leaves lines in the console.** Only the caption under the node
  showed one, so a run that sat on a download for a minute and was cancelled left
  the console blank. It now says what is fetched into which folder, where a
  transfer stopped and that the next run carries on from there, and how many
  files arrived.

## 0.26.0 - 2026-09-14

### Added

- **The reference squares show what is plugged into them.** On Universal Writer,
  Prompt Rewriter Omni and Multi Reference Caption, a picture shows its
  thumbnail, a clip its first frame with a play mark in the corner, and a sound
  its waveform with a speaker and the file name. Hovering plays a clip and flips
  through a batch of frames; the tooltip adds the file, the size, the frame count
  and the length. A sound, after a short hover, plays its first six seconds and
  lights its wave up as it goes; a press on the square stops it. The number moves
  to a corner of the preview.

  A square wired to a loader -- Load Image, Load Video, Load Audio or
  VideoHelperSuite's loaders, through reroutes too -- shows the file before
  anything runs. One fed through other nodes shows what reached the node on its
  last run: small JPEG thumbnails, 24 waveform bars and a six-second MP3 of each
  sound are sent to the page, not the media, and a reloaded page asks for them
  again.

### Changed

- **A reference with its own instruction is hard to miss.** The band under it is
  amber for `+ instr` and orange for `= instr`, and the whole square gets a ring
  of the same colour. It used to be a slightly lighter band, and a question set
  on one reference could go unnoticed for hours.

### Fixed

- **Reference Adapter: a clip from a bundle is a clip again.**
  That pack puts its clips in the bundle as frames. Read by value they were
  pictures and, with `split_batches` on, one picture a frame: `video_N` stayed
  empty, the pictures ran over capacity, and the clip's paired soundtrack took
  the place of the first standalone sound. The frames now go out as a VIDEO at
  24 fps with the paired soundtrack inside it. A track not paired with a clip is
  still a sound of its own.

- **Captioning a high-resolution clip no longer overflows the context.** The
  captioner took a clip's frames at full size, and llama.cpp charges a picture
  by its resolution: eight frames of a 1080p clip are over twenty thousand
  tokens, and a context of 8192 refused the request whole. The pictures are now
  shrunk to share what the context has left once the answer and the text are set
  aside -- never more than 768 tokens a frame, which is what Qwen's own video
  processor allows, and never fewer than 128. A single picture is shrunk only
  when it would not fit otherwise. This is the captioning in Universal Writer,
  Multi Reference Caption and Reference Caption.

## 0.25.0 - 2026-09-14

### Added

- **`MiniMax-H3 Reference Slots`: a writer's references, handed on in the order
  its prompt numbers them.** Reorder the sound squares on a Universal Writer and
  the generated video speaks with the wrong voice. `MiniMaxH3ReferenceToVideo`
  numbers its references by the socket they arrive on, the writers number theirs
  by the strip, and with the same assets wired to both by hand the two orders
  agree only until a square is dragged. Switching a reference off went wrong the
  same way: gone from the prompt, still in the video.

  The writers now hand on what they numbered, and this node puts each reference
  on the socket carrying its number -- `picture_2` is `<Picture 2>`. Wire it
  straight across to `MiniMaxH3ReferenceToVideo` once and do the arranging in the
  strip from then on. A switched-off reference is not handed on at all, and the
  generator closes up its numbering around an empty socket the same way the
  writer closed up its labels.

  Clips are decoded here and not in the writer: at 24 fps, on the canvas the
  generator would scale them to anyway, and up to 15 seconds. A trimmed VIDEO is
  read over its trim. A clip's own sound goes to `video_audio_N` only with
  `soundtracks` on, and that is off by default -- the generator gives the sound
  an `<Audio N>` of its own ahead of every standalone sound, the writers do not
  count it, and so switching it on moves every `<Audio N>` in the prompt. The
  summary says by how much.

  It is a node of its own rather than a mode of the Reference Adapter. The
  adapter feeds the writers and hands a clip on as a VIDEO; this one feeds the
  generator, which takes a clip as frames and its sound on a socket of its own.

- **A `references` output on Universal Writer, Prompt Rewriter Omni and
  Universal Rewriter.** Appended after every existing output, so no link in a
  saved workflow moves. It carries what the prompt names and nothing else: every
  switched-on square in strip order, nothing on a text-only task, and on the
  Universal Rewriter only what the current tab reads.

  It is built from the live inputs on every path -- `bypass`, a library pick and
  `repeat_last` included -- and is never stored. The library and the node
  memory keep text only, so records saved before this version load exactly as
  they did.

  On the Universal Writer a picture badged as a subject goes after the pictures.
  The prompt calls it `Subject N`, never `<Picture N>`, and the generator has no
  subject socket, so the only number it can take without landing on a picture
  the prompt names is one past the last of them.

### Changed

- **Example 6, References to video, goes through Reference Slots.** The two
  pictures used to be wired to the writer and to the generator separately,
  which is exactly the arrangement that falls apart when a square is dragged.
  They now reach the generator from the writer's `references` output, so the
  order is set in the strip and nowhere else. The note on the canvas says how to
  wire clips and sounds the same way.

## 0.24.0 - 2026-09-13

### Added

- **`MiniMax-H3 LoRA Triggers`: the words an adapter answers to, kept with the
  workflow and put back into the prompt.** A LoRA trained with a trigger in the
  caption prefix does nothing at all until that word is in the text, and no
  other node in the pack has any reason to keep it: the writers write prose, the
  reducer shortens it, the self-check judges it, and a word that exists to wake
  an adapter three nodes later is exactly what all three drop. So it gets typed
  in by hand after every run and lost on the next one -- the only place in the
  pipeline where finished text is edited by hand, and the one part of a prompt
  that cannot be regenerated.

  One row is one adapter: a grip, a tick, a name for your own use, the words
  that go in verbatim, a mark saying which part of the prompt they go into, and
  a cross. A row can hold several words separated by commas, which is what an
  adapter with more than one trigger needs; they are checked and added one at a
  time, so a row is never half-duplicated. Rows are dragged by the grip into the
  order you want them, and that order is not decoration -- rows sharing a
  placement are written into the prompt in list order. Outputs are the prompt,
  the words this run actually added, and `findings`.

  The list is drawn with the pack's own DOM toolkit rather than on the canvas,
  so it survives ComfyUI's Nodes 2.0 renderer.

- **Placement is per row, not per node.** Five positions: the description, the
  soundscape and the music open their own field after its label, and the top and
  the end of the prompt are positions rather than fields -- which is why those
  two still work on a text carrying no labels at all. The mark in the row is
  short on purpose; seeing where every word is bound for without opening
  anything is half of what the list is for. Where these overlap the effect
  embeddings node they are worded identically, because they name the same place.

  The field set differs by task -- three for T2VA, six for Ref2VA -- and the
  node only ever sees a text, so a placement naming a field this prompt has not
  got falls back to the top and says so on `findings`. Unlike an embedding
  token, ordinary words do not flatten the line breaks under them, so the top of
  the prompt is a safe place here.

- **It checks for the word rather than removing it, and that is the difference
  from the effect embeddings node.** Those ten tokens are known strings and can
  be cut back out, which is how unticking one removes it. These words are
  somebody's own: cutting out a trigger spelled `detail` would eat the prose it
  was sitting in. So a word already in the text is not added a second time --
  matched on word boundaries, case-insensitively -- and unticking a row stops it
  being added rather than taking it away, because the word may well have come
  from the writer. Running the same text through twice changes nothing, which is
  what the node needs to be safe at the tail of a graph that gets run again and
  again.

- **A field that says `N/A` is pointed out rather than mended.** Ref2VA prompts
  are full of `non_diegetic_music: N/A`, and words put at the start of one leave
  a field that names something and then says there is none of it. The node says
  so on `findings` and changes nothing else. Replacing the marker would be the
  louder lie -- the field would then claim there *is* music, called `ohwx face`,
  and the self-check reads that field -- and dropping the words would be the node
  overruling a placement that was asked for on purpose. Both are decisions about
  somebody else's prompt, which is exactly what this node does not make.

- **Nothing is read out of the LoRA files, and that is not a shortfall.** Of
  forty-four adapters on the machine this was written on, one carried
  `trigger_word`, one carried an empty `trigger_words`, and none carried
  `ss_tag_frequency`. The pack can read a safetensors header already
  (`embeddings.header`), so this is not about cost -- the data is not there, and
  an adapter often answers to several words where the metadata has room for one.
  The list is yours.

- **`bypass` on both of the nodes that write into a finished prompt.** The
  pack's own switch, with the purple badge in the title bar the writers have:
  the prompt goes through untouched, `tokens` comes back 0, `added` and
  `findings` empty, and no file header is read.

  ComfyUI's own bypass is not the same thing on a node like this, which is why
  the switch exists. It stands an input in for each output by matching types,
  and there are three outputs here and one socket to fill them from. Measured on
  the triggers node: `prompt` arrives, `findings` is handed the whole prompt as
  though it were a finding, and `added` loses its link altogether -- leaving
  whatever it fed with no input at all. On the embeddings node `tokens` is an
  INT with no INT input to stand in for it, so that link goes the same way.
  Nothing reports any of it.

  Neither node runs a model, so this is not about VRAM: it is about judging a
  prompt with the words in and with the words out, without unwiring anything.
  Switching it on stops words being added; it does not take out words the text
  arrived with.

- **A seventh example workflow: `7 - LoRA triggers and effects`.** The bundled
  presets into the check into both of the nodes that write into a finished
  prompt, ending in four previews: the prompt, the words this run added, and
  what each of the two noticed. It loads nothing and downloads nothing -- the
  prompt comes from the thousand that ship with the pack.

  The list is set up with four rows, one per placement, so the marks read as a
  column, and the wiring makes the ordering rule visible: the check measures the
  text before either node lengthens it. The fourth row is switched off, which is
  the shortest way to show what that does and what it deliberately does not. The
  card the template browser draws beside it comes from `tools/template_cards.py`
  like the other six.

## 0.23.1 - 2026-09-08

### Added

- **`README_ZH.md`: the whole README in Simplified Chinese.** 
  This is the full text rather than a summary: the same 43 sections in the same
  order, the same screenshots, the same tables and the same measurements.

  It says at the top what it is. The author does not read Chinese, the
  translation was made by an AI, mistakes are worth an issue, and where the two
  pages disagree the English one is right.

  Node names, widget names, answer fields, paths, environment variables and
  model names stay in English -- the policy the Languages section already
  states for the Russian locale. They are identifiers, and a translated
  identifier matches nothing on the node, in the workflow JSON, in this
  changelog or in a search box. A node's section heading keeps its English name
  and adds a Chinese gloss after it, so the name can still be copied into
  ComfyUI's node search.

  `tools/toc.py` writes its contents list and its anchors like it does for the
  other two, and the doc tests cover it the same way: 43 sections, 43 internal
  links, every one of them resolving.

  The node interface itself is not translated. `locales/zh/` is a separate job.

## 0.23.0 - 2026-09-07

### Added

- **`MiniMax-H3 Effect Embeddings`: the ten published effects, put into a
  prompt.** Somebody asked for support for them (#15). They are not keywords --
  each file is a single `[N, 5120]` tensor, fifty to a hundred and forty
  positions of prompt that have already been through the text encoder -- so an
  effect costs prompt length rather than adjectives and arrives at full strength
  or not at all.

  The node ticks them off a grid that says what each one costs and which are on
  disk, fetches the missing ones into ComfyUI's own `models/embeddings` folder,
  and reports the real position count read out of each file's safetensors
  header. It is idempotent: unticking an effect takes its token back out.

  It is a node rather than a line you type because every way this fails is
  silent. ComfyUI drops a token it cannot use with one line in the console and
  nothing else -- the video generates, without the effect, looking exactly like
  a prompt that never asked for one. Needs ComfyUI 0.33.0 or newer, which is
  where `embedding:` started reaching the MiniMax-H3 tokenizer.

- **The self-check reads embedding tokens.** A capital `Embedding:`, a token
  stuck to the word in front of it, or a full stop on the end of a name is a
  token that will be dropped in silence; a name that is not one of the ten is a
  note rather than a warning, because it may well be your own textual inversion.
  The one rule in that module that is ComfyUI's rather than MiniMax's, and it is
  there because the failure has the same shape as all the others.

  It is deliberately not in `repair.FIXABLE`. The token was put there by a node,
  deterministically; a regeneration would not reproduce it, and the repair
  instruction would quote the finding back into the writer's prompt.

- **`placement` says where the tokens go, and it is not a matter of taste.**
  ComfyUI's tokenizer joins everything that follows a token onto one line, so a
  token at the top of a prompt flattens every blank line between the fields
  below it before H3 sees them. `end of the prompt` is the placement that leaves
  them alone; the default opens the description field, which is the position an
  effect was meant to modify. The node says on its `findings` output when line
  breaks are being flattened.

### Fixed

- **A prompt carrying effect tokens was read as a model stuck in a loop.**
  `embedding:a embedding:b ...` is a fixed unit repeating at a short period,
  which is exactly the shape `checks.looping` looks for. Worse than a spurious
  warning: that function is also a live stop condition for all three engines,
  and `"loop"` is in `repair.FIXABLE`, so the pack would have burned a second
  generation mending text a node wrote on purpose. Tokens are taken out before
  the text is read, and a real loop beside them is still found.

- **The Prompt Reducer capitalised `embedding:` at the start of a sentence.**
  ComfyUI's test is `word.startswith("embedding:")` and nothing else, so
  `Embedding:` is not a cosmetic slip -- the token is dropped and the effect
  never arrives. The tidying that raises the first letter of a sentence now
  leaves one alone.

## 0.22.0 - 2026-09-07

### Added

- **`downloader` on the Options node: the built-in transfer, or `huggingface_hub`.**
  Somebody reported a 15 GB file arriving at 4-8 MB/s, an hour where the Hugging
  Face CLI takes five minutes (#16). The reason is not mysterious: this pack
  moves bytes over one ranged HTTP connection at a time, and the Comfy-Org
  repositories are Xet-backed, where `hf_xet` fetches the chunks of a single
  file over many connections at once.

  The default does not move. `huggingface_hub` and `hf_xet` are not dependencies
  of this pack and are not going to become them -- install them into ComfyUI's
  own Python and pick the second value, or change nothing and keep the transfer
  that needs nothing. If the setting asks for a route this installation cannot
  take, the built-in one runs and says so on the node rather than failing: the
  value rides inside the workflow, and a graph authored on a machine that has
  those packages has to still run on a machine that does not.

  It covers Hugging Face repositories only. The llama.cpp binaries come from
  GitHub releases and the writing guides are one small request each; neither
  goes through it. Two things are worth knowing before switching mid-download:
  the two backends park half-finished files in different places, so switching
  restarts that one file, and `hf_xet`'s chunk cache sits under
  `~/.cache/huggingface/xet` -- on `C:`, whatever drive the models are on.

  A file already on disk at its full size is never handed to either backend.
  That is not an optimisation: a finished multi-gigabyte file sitting in the
  folder with no hub metadata beside it makes `huggingface_hub` read the whole
  thing back to hash it, on the calling thread, with nothing reported.


## 0.21.0 - 2026-09-05

### Added

- **Two nodes that go the other way: a finished H3 prompt back to the short line
  it was written from.** `MiniMax-H3 Prompt Reducer` runs a model from the
  writer list and hands back the line; `MiniMax-H3 Reduce Prompt (any LLM)`
  builds the same two messages as strings for an LLM node you already have, the
  way Guide Prompt does for the writers. Four hundred words of blocking, light
  and sound come back as "A black cat walks along a wooden fence in a yard at
  dusk."

  It is for changing one word of a prompt you liked without rewriting the other
  four hundred -- reduce, edit the line, feed it back to a writer -- for handing
  a prompt written for H3 to a generator that wants a short one, and for putting
  a readable line on a prompt in the library.

  **Half of it is not a job for a model, which is what makes a 4B enough.** An
  H3 prompt is not prose, it is a known shape: named fields, the alignment
  sentence at the top, `[Shot 2] At 0:03` markers through the body, `<Picture 1>`
  tags wherever a reference is cited, dialogue fenced in `<d>`. All of that is
  recognisable by rule and all of it comes off before the model is asked
  anything, so what it gets is one paragraph of ordinary description under a
  short instruction. Asked instead to reverse the whole document, a small model
  loses the format and the idea together.

  Reference bindings come off with the rest, deliberately: for Ref2VA,
  `subject_definitions` and `retention_analysis` describe the assets, and a short
  prompt that kept them would describe pictures the next run will not have. Both
  nodes also expose the cleaned text on its own output, `scene`, which no model
  has touched.

  Any of the five tasks is accepted without being told which -- the text is
  split against every field name either family uses, and one with no field names
  at all is read whole as the description.

- **Four axes on both nodes, rather than one abstraction dial.** `detail` is how
  much comes back (`idea`, `sentence`, `paragraph`); `subjects` is how
  specifically people are named (`as written`, `age and gender`, `impersonal`);
  `keep_camera`, `keep_style` and `keep_audio` each hold or drop one thing.
  They are separate because they are independent: a one-line prompt can still
  say "a woman in a red coat", and a three-sentence one can still say "a
  subject". Measured on a 4B against a documentary prompt about a fisherman,
  `impersonal` gives "A subject hauls a net over the side of a boat under a
  pre-dawn sky" and `keep_audio` appends "Waves slap the hull, rope creaks,
  gulls cry overhead" -- one axis at a time, as asked.

  The worked example in the instruction is assembled from those same axes, and
  that is load-bearing rather than tidy. Where the rules and the demonstration
  disagree, a small model follows the demonstration: with a fixed example whose
  answer had no camera in it, `keep_camera` silently did nothing no matter what
  the rule above it said. Every combination now shows an answer that obeys it.

- **A `language` widget on both nodes, and on the Reducer it is a second pass.**
  Empty means the language of the input; anything else is a language name.

  Asking for the reduction and the language in one request does not work, and
  the reason is the worked example again: it is written in English, it cannot be
  anything else, and a model copying the demonstration copies its language too.
  The failure is not uniform, which is what took measuring to see. With the
  three keeps off the example is short and the rule was obeyed; with them on,
  which lengthens the example, three models in a row answered in English however
  the rule was phrased and wherever it was put, including as the last line of
  the system prompt after the example.

  So the Reducer shortens first and translates the finished line afterwards, in
  its own request. That one has a single objective, no example to copy and
  nothing to trade off, and the same models obey it: every combination tried
  came back in the language asked for, on a 4B, a 9B and a 35B, in Russian and
  in Chinese. It costs one short generation on a model already loaded, and the
  node holds the model between the two passes whatever `keep_model_loaded` says
  about afterwards. The translate pass is sent the sentence with no label over
  it, because a label is text and a model told to translate the text translates
  the label with it.

  Two consequences. `system_prompt` does not switch the language off: `detail`,
  `subjects` and the keeps stop applying when the instruction is replaced,
  because they only exist to build it, but the language is not in that text at
  all. And `Reduce Prompt (any LLM)` cannot do this, since it builds one request
  and runs nothing -- there the language stays a rule inside the instruction,
  obeyed or not depending on the model, and the Reducer is the reliable path.

  It ships here and not on the writers because there is no format contract on
  this output: a wrong-language short prompt is visible immediately and breaks
  nothing downstream, where a wrong-language H3 answer would.

### Changed

- **The guided writers' engine handling moved into `run_messages`.** Picking the
  file out of the writer list, fetching it, refusing a LoRA that cannot run on
  its own, widening `n_ctx` to fit what is actually being sent and choosing
  between the wheel and the official binaries were all inside `_guided_text`,
  where only a guided rewrite could reach them. They are the same steps whatever
  the messages say, so the reducer runs through the same code rather than a
  second copy of it. No behaviour changes for the writers.

- **`ALL_FIELDS` moved from `universal` to `fields`.** Both field families in one
  tuple is a fact about the format, not about the Universal Writer, and the
  reducer needs it without pulling ComfyUI in behind it.

## 0.20.0 - 2026-09-05

### Changed

- **`duration` is the same widget on all nine nodes now, and it takes both
  number types.** It had four shapes for one number: two nodes had a `FLOAT`
  slider in tenths of a second, five had an `INT` box that stopped at 15, the
  Omni writer had a `FLOAT` box in half-seconds with that same ceiling, and
  Prompt Check had a `FLOAT` box already reaching 600, because prompts collected
  from elsewhere are often longer than this pack's own writers were asked for.
  The socket is `FLOAT,INT`
  everywhere, so an `INT` primitive, a node that counts frames and a `FLOAT` off
  a maths node all wire straight in with no converter between, and the widget is
  a float in tenths on every one of them.

  Tenths were already the truth of it. Every guide in the pack writes cut times
  to a thousandth -- `At 00:02.378, the camera cuts to` -- and every template
  already formatted the number as `{float(duration):g}s`, so a length of 7.5
  seconds went through intact and only the widget refused to say it. Two places
  were truncating with `int()` on the way in; they no longer do. The duration is
  a hint the model reads as one line of text, not a setting: how long the clip
  really turns out to be is settled downstream by whatever samples it.

- **The 15-second ceiling is gone, and where the widget stops is now yours to
  set.** People are stretching MiniMax-H3 to twenty and thirty seconds and
  further with pipelines nobody here wrote, and a widget that refuses to say 20
  is a widget arguing with what is actually on screen. The server accepts up to
  600 seconds on every node; the widget offers 30 until you move it.

### Added

- **A `duration` menu on every node that has the widget.** Right-click the node
  -- on the classic canvas, right-click the widget itself and the entry comes
  first -- for a submenu with two items: **Default value**, which puts the
  widget back to ten seconds, and **Longest offered...**, which asks for a number
  and makes it the widget's top end. What you type is rounded to a tenth of a
  second, clamped to what the server will take, and kept in the node's own
  `max_duration` property, so it is saved with the workflow and comes back with
  it.

  A widget's range is fixed when the node is declared and no single range suits
  every graph -- MiniMax's own guide is written around clips of a few seconds,
  those stretched pipelines run well past that -- so the server takes anything
  sane while the widget spans what you actually work with. A slider reaching ten
  minutes is a slider that cannot be nudged to 9.

  The Universal Writer has had this as a `max_duration` property since 0.14.0,
  reachable only through the Properties Panel. That property is still the same
  one and the panel still reaches it; the menu is the way to it that does not
  require knowing it exists, and the other eight nodes have both now.

- **The model list is a window now, not a file you open in Notepad.** The
  **Model list** button on every model-loading node opens a panel over the
  graph: the models that node offers, with **Add a model**, **Edit** and
  **Delete** beside them. It shows only the lists that node actually reads --
  the Universal Rewriter opens on three tabs, the captioner on one -- because
  the adapters take different architectures and an entry from one list will not
  load in another's node. Under the tabs is what the list requires: the
  architecture, the block count and width, whether a projector is needed and
  which encoders it has to carry.

  Everything still lives in the same `models.json`, and **Open models.json** in
  the footer still opens it, for the two things the window deliberately leaves
  alone: the `adapters` sections and a path to a network share. The models the
  pack found by itself -- in your ComfyUI model folders or in an Ollama store --
  are listed too, greyed out and not editable: they are offered in the dropdown,
  so their absence from the editor read as something the window had lost.

  While the file cannot be written -- it does not parse, or it could not be
  created in the user directory -- every button that would write is dead and the
  reason is printed in the footer.

  Adding or deleting a model updates the dropdowns in the open graph straight
  away, on every node fed from that list and inside subgraphs, without a browser
  refresh. The lists come back from the server built by the very functions
  `INPUT_TYPES` calls, so they are the same labels in the same order that the
  next `/object_info` would return.

- **A check that reads the model before you spend a download on it.** **Check
  it** in the add and edit form answers as much as can be answered without
  moving any weights. A file already on this machine is read outright:

  ```text
  - 'Qwen2.5-Omni-7B-Q4_K_M.gguf' is a 'qwen2vl' model, 28 blocks of width 3584. That fits.
  - 'mmproj-Qwen2.5-Omni-7B-Q8_0.gguf' carries the vision and audio encoder.
  ```

  Offer that same file to the 27B list and it says so before anything is saved.
  A transformers repository on Hugging Face is judged from its 4 KB
  `config.json`, and a GGUF repository is asked whether the files you named are
  in it -- which is what catches a typo in `file` or `mmproj`, until now a
  download that failed minutes in, and it fills in `download_gb` while it is
  there.

- **Restore the packaged entries.** `seed_offered` is what makes a deletion
  stick across updates, and dropping a list from it is what brings the pack's
  own entries back. The file's comment block has always said so; it is a button
  now. Entries you wrote yourself are untouched by it.

- **Models you already pulled for Ollama are offered as writers and
  captioners** (issue #12). They appear in the `writer_model` and
  `caption_model` dropdowns prefixed `ollama:`, named the way `ollama list`
  names them -- `ollama: qwen3:8b [qwen3, 4.7 GB]` -- and nothing is copied,
  converted or downloaded to get there.

  Ollama stores what it pulls as a plain GGUF, so llama.cpp reads it where it
  lies. This is the file rather than Ollama's API: the service can be stopped,
  disabled or removed and the models stay usable. A multimodal model reaches
  both lists, as a writer without its projector and as a captioner with it, and
  the pair comes out of the model's own manifest, where the two files are named
  together -- certain in a way that comparing file names in a folder is not.

  Three stores are found automatically: `OLLAMA_MODELS` if you set it,
  `~/.ollama/models`, and `/usr/share/ollama/.ollama/models` for a service
  install. One somewhere else -- inside WSL, in a container, on a drive the
  server knows nothing about -- is named by hand in `ollama_stores` in
  `models.json` or in `MINIMAX_H3_OLLAMA_MODELS`. Deliberately not automatic:
  reaching a path like `\\wsl$\...` starts a stopped WSL distribution, and
  these lists are rebuilt every time a dropdown is filled. Opening a ComfyUI tab
  should not boot a virtual machine.

### Fixed

- **An Omni entry without an `mmproj` failed after the download instead of
  before it.** `models_8b` skips a GGUF entry with no projector and says so in
  the log; `models_omni` offered it, and the run died on `'x.gguf' and '' were
  not both present after downloading` with the gigabytes already spent. It now
  skips the same way. The model-list window refuses to write one in the first
  place.

- **Deleting a model could bring it back on the next start.** The merge only
  records what the pack has offered you while it is running over a file it could
  parse, and the packaged `models.json` carries no such record at all -- so a
  deletion made before that had ever happened was undone by the next read.
  Deletions through the window record the name themselves. Only names the pack
  actually ships are recorded, since `seed_offered` is yours to edit and
  inventing names in it would silently refuse a future entry of the pack's own.

- **Two edits inside one second could show the older one.** The parsed list is
  cached under `(path, size, whole seconds)`, and changing a VRAM note from
  "8 GB" to "9 GB" moves neither the size nor the second. Hand-editing never hit
  it; a window does. The cache is now cleared by the write itself.

## 0.19.1 - 2026-09-04

### Fixed

- **The rewriter could answer with four broken tokens instead of a prompt, and
  the quantization was not why.** Asked to rewrite "The cat" on the Omni LoRA at
  int8, it returned nine characters -- the word "int", a line break, the word
  "Human" -- and stopped. The same node, the same seed, the same weights now
  return 1,871 characters with all three fields in place.

  What did it was a torch setting that belongs to the process rather than to
  this pack. Importing `comfy.model_management` turns
  `allow_fp16_bf16_reduction_math_sdp` on for everything running in ComfyUI, and
  unconditionally -- it is not one of the `--fast` options and there is no way
  to opt a model out of it from a workflow. It is a fair trade for a diffusion
  model, which does not notice the shorter accumulator. A 7B language model
  writing a page of structured text notices: where the flash and
  memory-efficient attention kernels decline the shape and torch falls back to
  the math one, the reduction lands in bf16, the first decoding step is decided
  wrong, and greedy decoding has no way back from a first token chosen wrong.

  It was never the quantization. nf4, int8 and bfloat16 all break with the
  switch on, and all three write the same answer with it off; nf4 was the milder
  half of the same fault, which is where the run-together words and the
  unclosed brackets came from. It also explains why accounts of it disagreed:
  whether a machine sees it at all depends on which attention kernel its GPU is
  given for the shape, and a card that gets flash or cuDNN never does.

  Generation now holds the reduction off and puts the switch back exactly as it
  was found, so ComfyUI's own models keep the setting it wants for them. This
  covers all three Transformers adapters, 27B, 8B and Omni. The GGUF engines
  were never affected -- llama.cpp uses its own kernels and reads none of this.

### Added

- **A generation that starts repeating is stopped, and the self-check says so.**
  Nothing here could see a cycle before. An answer that began writing "0000000"
  or "shot 1 shot 1 shot 1" ran on to `max_new_tokens`, and was then handed
  downstream as a finished prompt; the only sign of it was the self-check
  naming the fields the answer never reached, alongside advice about the
  temperature that greedy decoding does not read.

  On the Transformers engine the watch is on the tokens rather than on the
  text: six exact repeats of a block of up to 32 tokens, read every sixteenth
  step and never before 96 tokens are written, with the window taken from the
  answer alone so nothing the guide repeats can start the count. It has to be
  the ids, because the streamer hands over only what is up to the last space --
  a run with no space in it arrives as nothing at all, which is exactly the
  worst case.

  The llama.cpp engines get the same watch in text, which is sound there
  because llama-cpp-python hands over each token's text as it comes. `runner.run`
  and the server's `ask` now honour what their text callback returns, so a
  caption that starts repeating is cut short as well. Stopping is not a failure:
  the text written up to that point is kept and returned like any other.

  The self-check then names it -- `the answer gets stuck repeating "shot 1" for
  1,500 characters and gets no further` -- as a fact and not as advice, because
  the same rule reads prompts typed into the library, where no model ran and
  there is no knob to turn. Two shapes are covered rather than a general theory
  of the thing: a fixed unit of up to 120 characters cycling at the end, and a
  single character running 80 times or more. A sentence that comes back every
  137 characters is past that, and a drift like "shot 1 shot 2 shot 3" has no
  exact period.

  `fix_once` no longer gives up on it. Two missing fields out of three used to
  read as an answer too far from the format to be worth rescuing; on a cycle it
  is the opposite -- the model held the format perfectly until the moment it
  started repeating -- so one more attempt is worth spending. What goes back
  into the prompt is a rule and never the finding itself, since quoting
  "000000" back at the model is handing it the cycle to carry on.

## 0.19.0 - 2026-09-04

### Added

- **A thousand finished MiniMax-H3 prompts now come with the pack.** "MiniMax-H3
  Prompt Presets" hands one of them on. The browser behind its button filters by
  shooting style, subject, shape, shot count and speech, or searches the words,
  and shows the frame of the clip each prompt was written for; click a frame and
  the clip plays.

  They are finished T2VA prompts in the format this pack's own writers produce --
  the same three labelled fields -- so `prompt` can go to the generator as it
  stands, or into a writer's prompt input to be rewritten from. That choice is a
  wire rather than a widget, which is the reason this is a node of its own rather
  than another button inside the library window. The other outputs are the three
  fields separately, the size and length of the clip, and where the prompt came
  from.

  Nothing is downloaded, at install or during a run. The prompts, their tags and
  one 256-pixel frame each are 6 MB inside the pack, read off disk and unpacked
  the first time something asks for them; a run takes single-digit milliseconds.
  The one thing that reaches the network is the clip in the preview, and only
  when somebody clicks a frame: huggingface.co first, and hf-mirror.com when that
  does not answer, which is the address that answers from mainland China.

  The prompts and the clips they describe are ostris's work, carried here with
  credit and not relicensed --
  [ostris/minimax_h3_1k](https://huggingface.co/datasets/ostris/minimax_h3_1k).
  The shooting-style and subject tags are the
  [H3 Atlas](https://cohub.live/baize/video-altas/w/h3-atlas)'s reading of that
  collection; the frames were cut from those clips here. Every one of the
  thousand passes this pack's own self-check with nothing to report.

- **Any of them can be copied into your own prompt library.** "Save to the
  library" opens the editor the library already uses -- name, description,
  groups, the prompt itself, and the self-check running as you type -- and puts
  the copy in whichever of your prompt sets you choose.

  The copy says where it came from in its description, so a prompt that travels
  on from there still names whose it was, and it is an ordinary record from that
  point: editable, filed under your own groups, and available to every writer
  through the library window. The bundled preset is untouched, and the node goes
  on handing on the original.

### Changed

- **The one example workflow is now six.** What shipped before was ComfyUI's
  Ref2VA and FL2VA gallery templates stacked into a single graph: 59 nodes, 89
  links, saved at 19% zoom, seven nodes bypassed on open -- the prompt box of the
  lower half among them -- and one press of Run queuing both halves at once, two
  diffusion checkpoints and the 32B text encoder, before there was anything on
  screen to read. Three of the pack's fourteen nodes appeared in it, and the node
  it is named after was not one of them.

  In its place are six cards in the same browser, numbered in the order they are
  worth meeting. Four of them write prompts and never load a MiniMax-H3
  checkpoint at all: the small writer, the 27B LoRA, the reference writer and the
  bundled presets. Two generate, and those are ComfyUI's own current gallery
  templates -- the generator folded into one subgraph box, the way ComfyUI now
  ships them -- with a writer and the prompt check wired in ahead of it. Ten and
  thirteen nodes, not fifty-nine.

  Each of the six opens at a scale it can be read at, has nothing bypassed, ends
  every chain in something that shows the result, and carries a "Read me first"
  note saying what it does, what it downloads, what to set before Run and which
  template to open next. The image loaders ship empty rather than naming files
  nobody else has.

- **`tools/template_cards.py` draws the pictures the template browser shows.**
  ComfyUI builds a custom pack's card from the file name alone and looks the
  picture up at `<name>.jpg` beside the workflow, so every template needs one of
  its own. A screenshot cannot serve: prompt boxes, notes and previews are HTML
  drawn over the canvas and photograph blank. What the cards draw instead is the
  chain of nodes, with blue for a template that only writes text and amber for
  one that needs the video weights.

## 0.18.6 - 2026-09-01

### Added

- **A run with several references loads the captioner once, not once each.**
  `llama-mtmd-cli` starts a process per description, which is right for one
  picture and wasteful for six: the loop reloaded the model and the projector
  from scratch every time. It now holds one `llama-server` open for the whole
  loop and asks it per asset. Same model, same projector, same sampling, same
  seed and the same system turn, with the loading done once. Three references on
  an 8B captioner with a warm file cache went from 8.7 s to 3.6 s, and the
  saving grows with the strip.

  Each path is exactly repeatable: the same graph at the same seed gives the
  same caption every time, on either. Between the two, a caption can still come
  out a word apart -- "a blue circle centered on" against "a blue circle is
  centered on" -- where two tokens are near-tied and the runtimes' batching
  decides it differently. That is float arithmetic, not a different question.

  It is an optimisation and never a requirement. A build with no `llama-server`
  beside the captioner, a port that will not bind, a server that never reports
  healthy: each of those is written to the log and the run carries on one
  process at a time. A single reference does not start one at all, since there
  is no second load to save. `MINIMAX_H3_MTMD_SERVER` takes `auto`, `never` or
  `always` for a machine where this misbehaves.

  Nothing is downloaded for it. `llama-server` ships in the same release
  archive as `llama-mtmd-cli`, so it is looked for beside the captioner already
  resolved -- and only there, since a server from a different build could pair
  the model with an older mtmd that cannot read the projector this one just
  accepted.

- **A new node takes references that arrive together and hands them back one to
  a socket.** "MiniMax-H3 Reference Adapter" reads an image batch, a list from
  another node, or a reference bundle from another pack, works out what each
  item is from the value itself, and puts it on a picture, clip or sound output
  -- which is the shape the writers take, so the reference strip below them
  keeps working exactly as it does.

  That was previously not possible at all: a node handing over its references
  collected has nothing a per-slot input can accept, and receiving a real
  ComfyUI list means declaring `is_input_list`, a flag that rewrites the shape
  of every input on the node it is set on. So it lives on a node of its own,
  which is the whole reason this is a separate node rather than an input.

  Nine pictures, three clips and three sounds are what Ref2VA can hold, so that
  is the room there is; anything past it is reported on the summary output
  rather than dropped in silence. Outputs left over hand on nothing, and a
  writer already skips those, so wiring a socket that turns out empty costs
  nothing. An image batch is split into one reference per frame by default,
  which `split_batches` turns off when the frames are one shot seen several
  times.

### Changed

- **A description now states its system turn instead of leaving it out**, which
  changes the captions an upgrade produces. Left out, it is not one thing: asked
  with no system turn, `llama-mtmd-cli` and `llama-server` build different
  conversations and answer differently. On Qwen2.5-Omni-3B at the same seed and
  sampling, one described a sine sweep as "a variety of synthesized sounds,
  including a sine wave, square wave, and a sweeping tone" and the other as "a
  descending sweep" -- the second being the true one. No value of the system
  prompt reproduces either program's own default in the other; what agrees is a
  turn given to both, so both are given one.

  It also takes the answer out of the hands of two programs' defaults, which are
  free to move in a llama.cpp release without either calling it a change. The
  8B and Omni rewriters pass a system prompt of their own and are untouched, as
  is captioning through a model ComfyUI has already loaded.

- **No llama.cpp child outlives ComfyUI any more, however ComfyUI ends.** The
  `atexit` hook only runs on a tidy exit, so a crash, a kill from a task
  manager or a stop from the console left a child holding whole gigabytes of
  VRAM. Every child is now also in a job object that dies with this process, on
  Windows, and gets `PR_SET_PDEATHSIG` on Linux. Verified by killing the parent
  the way a crash does: the child is gone within a second, and survives past
  fifteen without it.

## 0.18.5 - 2026-09-01

### Added

- **A new node reads a prompt that was written somewhere else.** "MiniMax-H3
  Prompt Check" takes the text on a socket and applies exactly the rules the
  writers apply to their own answers -- shot numbering, cut times against the
  duration, dialogue markup, reference tags against what the task can take and
  what is actually connected -- then splits the text into the same fields.
  Anything that produces MiniMax-H3 prose can feed it: another pack's node, a
  text file loaded into the graph, a prompt found online, or something typed in.

  No model is loaded and nothing is generated; the run costs a few
  milliseconds. What goes in comes out of the first output untouched, so the
  node can sit in the middle of a graph. The last output carries the findings,
  and always carries all of them: `self_check` governs what is announced on
  screen, which is a question about noise, and wiring the output is asking.
  "Save the last prompt" is on it too, so a prompt that arrived from elsewhere
  and read clean goes into the library like one this pack wrote.

- **The answer a node is holding can be edited.** "Edit the last prompt", beside
  "Save the last prompt" on every writer, opens it in the editor the library
  already uses: the prompt in a box you can write in, read as you type by the
  rules the run was read by. The two share one row, because they act on the same
  thing and a column of five full-width buttons said nothing about which of them
  belonged together.

  Saving splits the fields out of the new text again, so the section outputs
  stay in step with the prose; whatever the node kept past its fields -- a
  reference block, a list of captions -- belongs to the run rather than to the
  prose and stays as it was. Nothing reaches disk: this is the session store,
  and an edit worth keeping is saved to the library afterwards. The captioners
  keep a record too, and theirs is refused rather than mangled -- a line about
  one asset is not a prompt with fields.

### Changed

- **The READMEs have a contents list.** Two thousand lines with no map is a
  page you scroll rather than read. It covers every section and subsection,
  under the anchors GitHub actually gives them.

- **Ref2VA refuses an over-full strip before anything loads.** A task that
  cannot use what is connected was already refused before any weights moved;
  the reference task was not, because it has no fixed picture count -- only a
  ceiling, nine pictures, three clips and three sounds. Going over it used to be
  described first and flagged afterwards, which spent a full captioning pass and
  a rewrite on something countable in advance. Subjects are counted apart from
  pictures, so a badge is often the whole fix.

- **The writers' cache key now covers the answer they are holding**, not only
  the library record they are pointed at. Editing either changes none of a
  node's inputs, so without this ComfyUI would go on serving the answer from
  before the edit. Off `repeat_last` the value is constant and caching is
  exactly as it was.

- **`tools/locales.py` says when it cannot read a node's registered name**
  instead of skipping it. A name built from a constant is invisible to the AST
  read, and a node missed that way is never offered for translation, silently --
  which is how the check node was nearly shipped untranslated.

### Fixed

- **"Save the last prompt" opened a window with nothing in it to do.** With no
  answer kept, every control in that box was dead and a line at the bottom
  explained why -- while "Edit the last prompt", asking the very same question,
  refused before opening anything. Both refuse up front now, out of one place,
  and each says the thing that is easy to get wrong: a prompt handed on from the
  library was never this node's own answer, so it is not kept here -- it is
  already in the library under its own name.

- **A node that refuses a run now says so on screen.** Every refusal -- a task
  the connected references cannot serve, a strip holding more than H3 can take
  -- was only ever an exception: it stopped the run and landed in the console
  with a traceback, which is not where anyone looks first. The same sentence is
  now a toast before the exception goes up, under **Stopped**.

- **Toasts stay long enough to be read.** Eight seconds was fine for one short
  line and nowhere near enough for four findings. The life is now taken from
  how much there is to read -- roughly 45 ms a character, floored at ten
  seconds and capped at thirty.

- **The prompt editor says whether an edit will reach the output.** Editing what
  a node is holding does nothing on its own: a saved prompt wins over the node's
  own answer, and with `repeat_last` off the next run writes a new one over the
  edit -- on a greedy seed, byte for byte the same text, so the edit looks
  silently ignored. The editor now says which of the two is in the way before you
  type, saving switches `repeat_last` on when nothing else stands in the way, and
  the toast afterwards says what will actually happen.

- **A message written on a button's own face did not appear until something
  else repainted that node.** "Saved to global" and the like were set on the
  widget and then left there: the graph was asked to repaint, the node was not,
  so the confirmation surfaced later, attached to an unrelated click.

  Every button in the pack now lives in a shared row widget rather than in a
  canvas widget of its own -- which is what lets two sit side by side, gives
  them all the same look whether a row holds one or two, and makes a passing
  message appear the moment it is written, since the text lives in the document
  and nothing has to be told to repaint. "Open model list" and "Open guide
  folder" share a row for the same reason Save and Edit do, and the rows sit
  closer together than the pack's other controls: they are one block of things
  you can do to the node, not four unrelated ones. The look is defined once, in
  `mmx_controls.js`, with the rest of the pack's controls.

- Refusals from "Edit the last prompt" are toasts rather than a two-second
  label, since a button's face is the wrong size for a reason and the wrong
  place to look when you expected a window. The one for an empty memory also
  says the thing that is easy to get wrong: a prompt handed on from the library
  was never this node's own answer, and is edited in the library window.

## 0.18.4 - 2026-09-01

### Added

- **A saved prompt can now be edited where it is kept.** Every card in the
  library window has an **Edit** button beside Use, Copy and Delete: it opens
  the record's name, description and groups, and the prompt itself in a box you
  can write in. What produced the record -- the writer, the settings, the
  duration, the reference thumbnails -- is shown but not editable, and does not
  change: that half is the account of a run, and a card that misreported its own
  provenance would be worse than no card.

- **The self-check reads what you type, as you type it.** The editor runs the
  same rules the writers run over a model's answer, out of the same module, and
  against the record's own task, duration and references -- so a cut time that
  has drifted past the end of the video is named while you are still looking at
  it. It is the reason to edit here rather than in the JSON file, which will
  take anything. `self_check` on the Options node governs what the nodes say
  during a run; the editor always shows everything it found, since you asked
  for it by opening the box.

  Changing the text drops the writer's own split of that answer into fields,
  because the split was made from the text as it was. Without it the node
  reading the record splits the text itself -- exactly what it already does with
  a prompt written by a different kind of node -- so the section outputs stay in
  step with what you wrote. A change that changes nothing is not written at all,
  and a real one stamps the record with the time of the edit, which the card
  shows beside the time it was saved.

  `library.edit` and `library.inspect` back it, over the routes
  `library/update` and `library/check`, with the test suite under `tests/`
  covering both: `cd tests && ../.venv/Scripts/python.exe -m pytest`.

### Fixed

- **A node pointed at a saved prompt now notices when that prompt changes.**
  ComfyUI decides whether to run a node at all from its inputs, and editing a
  record changes none of them -- the pick is still the same id in the same
  file -- so the answer came straight back out of the execution cache, still
  saying what it said before the edit, with nothing on screen to explain it.
  The writers now report the picked record's own content from `IS_CHANGED`
  (`fingerprint_inputs` on the v3 nodes), so an edit makes the node run and
  hand on what it now says. Nothing else about caching moves: with no saved
  prompt in play the value is constant, and renaming a record or rewording its
  description does not make every node holding it run again. A pick whose
  record has been deleted from elsewhere now runs and raises, rather than
  quietly serving the answer from a record that is gone.

- **The "New prompt file" box left a promise unsettled when it was dismissed**
  rather than answered -- closed with Escape or by a click beside it. Nothing
  visible came of it, but the caller waited forever. Dismissing any of these
  windows now answers the caller the same way Cancel does.

- **Escape reached every open window at once.** With one window on screen that
  never showed; the editor opens over the library, and would have closed both.
  The panels now track their own order, and Escape closes the top one only. A
  click beside the editor does not close it at all, since a prompt is worth
  hundreds of words of typing and a backdrop is easy to hit.

## 0.18.3 - 2026-08-30

### Added

- **`self_check` on the Options node decides how much the check says out
  loud**: `warnings and notes` (the default), `warnings only` -- which drops
  the guide's softer suggestions, such as the 350-500 words -- or `off`. The
  reading always happens, since it costs nothing, so the setting decides what
  is reported rather than what is looked at, and an unreadable value reports
  everything: a stale workflow should leave the check louder than intended,
  never silent. It does not cover the nodes' own warnings about their inputs,
  which are about your wiring rather than the model's prose.

- **`fix_once` on the Options node acts on what the check found**, instead of
  only reporting it. Off by default, and off is a promise: the answer you get
  is exactly what the model wrote.

  On, the alignment line of the frame tasks goes back where it is missing --
  fixed text the node already formats, so no model runs and nothing can
  regress -- and the mechanical findings buy exactly one more generation, with
  those findings folded into the prompt as rules. Once, never a loop. The
  re-run is refused outright on an answer missing half its fields, because a
  model that cannot hold the format will not hold it on the second pass; the
  constraints travel inside the prompt rather than as a second conversational
  turn, keeping the single-turn shape the LoRAs were trained on; and the second
  answer is kept only if it is genuinely better, ties going to the first. The
  worst case is a minute spent, never a worse prompt. Whatever it did is said
  on the node.

  What is looked for lives in `minimax_h3_rewriter/checks.py` and what is done
  about it in `minimax_h3_rewriter/repair.py`, both free of ComfyUI, with the
  test suite under `tests/` covering them:
  `cd tests && ../.venv/Scripts/python.exe -m pytest`.

Both widgets are appended after `prompt_file`, so a workflow saved before this
release keeps every other value where it was.

- **A Russian locale.** Set ComfyUI to Russian and the nodes come up in
  Russian: what each node is, and all 153 widget tooltips -- the long
  explanations, which are what you actually read.

  Widget names stay English on purpose. They are identifiers rather than
  prose: the keys in the workflow JSON and in an API call, what the READMEs
  and the issue tracker call things, and what the tooltips name widgets by.
  Translating the label would leave every one of those references pointing at
  nothing, so a Russian tooltip says `repeat_last` and it matches the node.
  `device` is left English as well -- it is built at run time and ends with the
  machine's own GPU list, which a static file must not carry.

  Translations live in `locales/<lang>/nodeDefs.json` at the root of the pack;
  adding a language is adding a folder. `python tools/locales.py report ru`
  says what is missing and what has gone stale, asking a running ComfyUI what
  the nodes are rather than a checked-in copy that could drift; `fill` adds the
  missing keys in English to translate over, never touching one already done.
  The tests cover what fails silently: a key ComfyUI does not read, a node from
  another pack, an empty string, a file that is not JSON.

  A node already on a canvas keeps the title it was created with -- that title
  is saved in the workflow, so switching language does not rename it.

## 0.18.2 - 2026-08-30

### Added

- **The answer is checked.** Every fresh answer is read back against the rules
  of MiniMax's own writing guides before it leaves the node: shot numbering and
  cut times against the requested duration, dialogue markup and its language
  tags, reference tags against both what the task can carry and what is
  actually connected, retention entries for every defined subject, the
  350-500-word guidance, and the fixed alignment line of the frame tasks. What
  it finds is said in three places -- a toast in the ComfyUI window with the
  first few findings, the node's caption with the full list above the answer,
  and the console -- and nothing is ever blocked: the model is sometimes right
  to bend a rule, and only you know whether this is that time. A clean answer
  adds not a single line. Prompts handed on from the library are not
  re-checked; they were checked when they were written.

  The rules live in one pure module, `minimax_h3_rewriter/checks.py`, with a
  test suite under `tests/` that runs without ComfyUI:
  `cd tests && ../.venv/Scripts/python.exe -m pytest`.

- **The `bypass` and `repeat_last` badges are always on the title bar**, not
  only when the node is collapsed or the switch is on. On the tall writers the
  widget itself is a screenful away, and a badge that appears and disappears
  moves its neighbour around; two badges in a stable row are a switch you can
  hit without scrolling, expanded or not.

- **The nodes' own warnings became toasts too**, under "Heads-up" instead of
  "Self-check": a reference the chosen task will not read (the 8B's spare
  frame, the 27B tab's unread frames, the Universal Writer's ignored T2VA
  references), a saved prompt whose references no longer match what the node
  is shown, and a captioner that came back with nothing for a connected asset.
  All of these were already said on the node and in the console; now they are
  also impossible to miss.

## 0.18.1 - 2026-08-30

### Added

- **A bundled example workflow** (issue #10). `example_workflows/` ships a
  ready graph that ComfyUI's template browser lists under this pack's name:
  the stock MiniMax-H3 Ref2VA and FL2VA templates with a Universal Rewriter
  and a Universal Writer wired in ahead of each branch. The checkpoints it
  names are the stock ones, offered for download when missing.

- **Qwen3.8-27B in the writer catalog.** `unsloth/Qwen3.8-27B-GGUF` joins the
  guided writers' list in four of unsloth's dynamic quants - Q2_K_XL (9.2 GB,
  a 16 GB card), Q3_K_XL (12.2 GB), Q4_K_M (15.3 GB, a 24 GB card) and the
  near-lossless Q6_K_XL (23.6 GB, a 32 GB card) - the strongest prose the list
  offers at every one of those sizes. The writers are where it belongs:
  Qwen3.8-27B has 65 layers where the 27B rewriter's LoRA was trained on
  Qwen3.6-27B's 64, so the adapter cannot ride it - as a rewriter base it
  would run as a plain model. The entries are merged into existing
  installations' `models.json` the usual way; nothing you edited is touched.

- **The model scans look in `text_encoders` and `clip` now, and the adapter
  scan in `loras`.** ComfyUI's own GGUF loaders file Qwen-VL encoders under
  `text_encoders` and `clip`, so that is where people already keep the files -
  and a scan that skipped those folders read as "can't find any models"
  (issue #11 and more than one report since). `models/LLM` stays the
  recommended home; the wider scan is for the files already living elsewhere.
  The architecture and shape filters still apply, so the new folders add the
  models that fit rather than everything they hold - and the guided writers,
  which accept any architecture, now skip the encoder halves of image
  pipelines and embedding models (`t5`, `t5encoder`, `bert`, `nomic-bert`,
  `nomic-bert-moe`, `clip`): no chat template, nothing to say, and every
  `text_encoders` folder has one.

### Fixed

- **Workflows saved before 0.17.2 load with the right Options values again**
  (issue #11). ComfyUI restores a node's widget values by position, and 0.17.2
  put `merge_lora` into the middle of the list, between `use_lora` and
  `auto_download`. Every Options node saved before that came back one slot
  askew: `merge_lora` showed a boolean, `gpu_layers` got `n_ctx`'s 8192,
  `n_ctx` read `auto` as NaN -- and validation refused the whole graph with
  four errors that named none of this.

  The node now recognizes the old layout on load -- a boolean in
  `merge_lora`'s slot, which a combo never saves -- and deals the values back
  onto the widgets they were written from, with `merge_lora` at its `auto`
  default. Nothing to redo by hand; reloading the workflow is enough.

- **The Universal Rewriter's `duration` is a `FLOAT` now, like the Universal
  Writer's.** As an `INT` it refused the wire from any float seconds source
  that the writer accepted. The value also stays fractional all the way down:
  the 8B path used to truncate it on the way into the request, and now `7.5`
  arrives as `duration: 7.5s` while whole numbers keep rendering exactly as
  before -- `10s`, not `10.0s`. The Omni tab already took fractions and snaps
  them to the frame grid; the standalone rewriter nodes keep their integer
  widget.

## 0.18.0 - 2026-08-29

### Added

- **A prompt library.** `repeat_last`, added in 0.17.3, holds one answer per node
  and forgets it when ComfyUI restarts. This is the other half: prompts you name
  and keep, in a JSON file under the ComfyUI user directory, available to every
  workflow and every node.

  **Save the last prompt** on any writer or rewriter opens a box asking for a
  name, a description and any number of groups -- the groups already in the file
  come back as chips, a new one is a word and Enter. What is saved is the run
  itself: the text, the sections after it, the task, the model, the ratio, the
  duration, the seed, and a 50x50 thumbnail of every reference the node was
  shown.

  Those thumbnails are taken **during the run**, which is the only moment they
  can be: by the time a save box opens the node has returned strings and the
  tensors are gone. So the session record and the library record are one shape,
  and saving is a matter of naming something already complete. Only what
  genuinely exists is measured -- an image has a size; a clip that arrived as a
  real `VIDEO` has frames, seconds and a frame rate, while one that arrived as a
  batch of images has a frame count and nothing else, having no container to
  ask; a sound has a duration, a rate and a channel count. References are
  labelled by position, `ref1-image` and `ref2-audio`, rather than by a file name
  a node cannot see.

  **Prompt library** opens the list: the node's own last answer first, then the
  file, newest first. Filter by group with the chips, or search across names,
  descriptions, prompts, groups, references and settings at once. **Use** points
  the node at a record, **Delete** removes it for good.

  A chosen prompt reaches `rewritten_prompt` and the section outputs exactly as a
  fresh one would -- no model is loaded, nothing is generated, and the run takes
  about a tenth of a second against the fifty a real rewrite costs. A record
  written by another kind of node works too: matching classes hand the outputs
  back verbatim, and otherwise the text is split into sections by the node
  reading it, the same way it splits an answer it wrote itself.

  The choice lives in a hidden widget, so it is saved with the workflow and
  reaches an API run -- a graph reopened tomorrow returns the same prompt. A
  record deleted since stops the run and says so rather than quietly writing a
  new one: the graph asked for a particular prompt.

- **A saved prompt is checked against the references the node is actually being
  shown.** A T2VA prompt is self-contained, but a prompt for a frame task or for
  Ref2VA names its references and describes them inside the text, so reusing one
  over a different set of assets describes something that is not there. When the
  kinds and counts no longer match what the record was written for, the node says
  so -- on the node, in the console -- and hands the prompt on anyway, because
  reusing a description as a template is a legitimate thing to do. The thumbnails
  on the card cover what no check can: one picture swapped for another of the same
  kind.

- **Copy buttons in the library window**, on every record and on the Last Prompt
  row, and beside Save in the save box. They put the prompt on the clipboard
  without pointing the node at anything.

- **`prompt_file` on the Options node, and a `New prompt file` button beside
  it.** One file is one working set, `global` unless a workflow says otherwise,
  and the nodes wired to that Options node save into it and list it. The files
  are plain JSON in `ComfyUI/user/minimax_h3_rewriter/prompts/`, so they can be
  edited by hand, copied between machines or deleted. A record with one thumbnail
  and a full-length prompt is about 11 KB.

- **A badge for `repeat_last`, next to the one `bypass` already had.** It reads
  `REPEAT` when the node is handing back its own last answer and `LIBRARY` when a
  saved prompt is driving it, shows the dim switch name on a collapsed node, and
  toggles the switch when clicked -- the same behaviour as the bypass badge, which
  it now shares its implementation with. It does not recolour the node: bypass
  does that, the two appear together often, and one colour cannot mean both.

### Changed

- **`repeat_last` is the one switch, and the library window only chooses what it
  hands back.** Picking a saved prompt switches it on; switching it off gives the
  node back to the model and leaves the choice waiting, and `Write a new one` in
  the window does both. Before this, a saved prompt applied whatever the switch
  said, which left the visible control doing nothing while an invisible one
  decided -- the button now reads `Library: <name>`, with `(repeat_last is off)`
  after it when that is the case.

## 0.17.3 - 2026-08-29

### Added

- **`repeat_last`, on every writer, rewriter and captioner.** A switch that hands
  back the answer the node produced last instead of running the model again. With
  nothing kept yet the node runs once, keeps what it wrote and says so; from then
  on it returns that same text for as long as the switch is on, whatever else
  changes. That is the point of it: a fifty-second rewrite is not something to pay
  for twice while wiring up everything downstream of it.

  ComfyUI's own cache cannot do this. A node's cache key is its class, its
  `IS_CHANGED` value and every input it received, so editing the prompt is exactly
  what drops the entry, and `IS_CHANGED` can only add invalidation, never mask it.
  So the answers are kept in a store of the pack's own, one per node.

  The store lives in memory for the ComfyUI session and nowhere else: it is not
  written to disk, it does not travel with the workflow, and a restart empties it.
  Every run says where its answer came from in three places -- the caption under
  the node, the ComfyUI console, and the switch's own tooltip, which carries the
  time it was kept, its length and the opening of the text. When the inputs no
  longer match the ones that produced it, all three say so rather than pretending
  nothing changed. `bypass` still wins over it.

  On the two caption nodes it is the caption that is kept, not the assembled
  block: the numbering belongs to the chain, so the line is written again around
  whatever arrives on `previous`, and an asset connected since is described for
  real.

### Fixed

- **The `bypass` badge and tint were missing from three nodes.** The purple
  colour and the BYPASSED chip that mark a switched-off node come from an
  extension with a list of node types in it, and that list was never extended
  when the 8B rewriter, the Omni rewriter and the Universal Rewriter were added.
  All nine nodes with a `bypass` switch now look alike, collapsed or not, and the
  chip on a collapsed node toggles the switch as it does everywhere else.

## 0.17.2 - 2026-08-29

### Added

- **`merge_lora`, and about twice the tokens a second on the safetensors
  route.** PEFT keeps an attached adapter beside the base model and computes it
  on every token, on top of the base weights; folding it into those weights once
  at load does the same arithmetic ahead of time. Measured on Qwen3-VL-8B with
  the 8B adapter, 128 tokens on a 5090: **14.3 tokens a second attached against
  25.0 folded in** on `bfloat16`, and 13.6 against 25.1 on `nf4`. The merge
  itself costs 0.07 s on an unquantized base and 4.6 s on a bitsandbytes one,
  which has to be dequantized and quantized back a layer at a time.

  `auto`, the default, takes the free half: it folds the adapter in on an
  unquantized base and leaves it attached on `nf4`/`int8`, where the cost is
  real and so is the extra rounding. `on` folds it in there as well; `off` is
  the behaviour up to now. The GGUF route is untouched -- llama.cpp applies an
  adapter its own way, and `merge_lora` says nothing about it.

  **A folded run is not word-for-word the attached one.** `W + BA` computed once
  is not bit-for-bit `Wx + B(Ax)` computed per token, so a token here and there
  falls differently and the sentence follows it: two differences in 128 tokens
  on `bfloat16` at the same seed, more on `nf4`, where PEFT prints a warning of
  its own about the requantization. Neither answer is the better one. A workflow
  tuned to the token is a reason to set `off`.

  Worth recording what turned out not to be the problem, since the measuring was
  the work: reusing a loaded model costs 0.00 s, the tokenizer 0.28 s and the
  processor 0.48 s against a 6-15 s load, and `device_map` pinned to one card
  came out level with `"auto"`. The adapter was the whole of it.

## 0.17.1 - 2026-08-28

### Added

- **32:9 and 48:9**, for the frame that spans more than one monitor -- 32:9 is
  two 16:9 screens side by side, 48:9 three. The value travels as text, one line
  of the task message, and neither this pack nor MiniMax's guides parse it, so
  the list was free to grow. Worth knowing before you reach for them: no adapter
  was trained on those strings, so the model composes wider by reading the
  request rather than by recognising a shape it was taught.

  The picker had to grow with it. Every rectangle is drawn to its own proportion
  inside one budget, so the wide end reads as how little height is left, and at
  the old budget 32:9 and 48:9 came out 8 and 6 pixels tall -- the second one
  clamped, both of them the same line. The budget is wider now and the floor
  lower, which steps 21:9, 32:9 and 48:9 apart at roughly 15, 10 and 6 pixels. A
  node too narrow to hold eight of them wraps the row onto a second line and
  grows by exactly that much, rather than cutting the last rectangles off.

  Requested by [@Geese586](https://github.com/Geese586) in
  [#9](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/9).

- **`aspect_ratio`, an input on every writer and rewriter**, because the shape of
  the frame is usually decided elsewhere in the graph and spelled differently
  there. ComfyUI's own Resolution Selector calls 16:9 `16:9 (Widescreen)`; a size
  node says `3840x1080`; a divider says `1.78`. All three are read, and a label
  around the pair is read through -- the number pair is what counts, wherever it
  sits. A frame size within 2% of a listed ratio is called by that ratio's name,
  which is what turns `1376x768` -- the Resolution Selector's own answer for 16:9
  at 1 MP -- into `16:9` rather than into `43:24`. A ratio that is on no list
  passes through as itself, which is how `2.39:1` and `5:4` get in, and something
  that is not a ratio at all is refused by name rather than composed for.

  The socket takes a `STRING` or a `COMBO` link, so the primitive that already
  drives the Resolution Selector drives this from the same wire. Draw that one
  from the selector first: a primitive adopts the type of whatever it is plugged
  into first, and a primitive that has become a STRING has nothing a COMBO widget
  will take.

  It outranks the picker while it is connected, and the interface says so: the
  squares dim, nothing stays lit, clicks are refused. Unplugging clears the
  field, because the upstream node writes its value into the widget -- that is
  how a wire feeds a widget input at all -- and a value left sitting there would
  go on outranking a picker that has just lit up again.

- **The Open model list button on the Prompt Rewriter Omni node**, which was the
  one node in the pack without it. Its tooltip now names `models_8b` and
  `models_omni` beside `models`, since three rewriters read three sections and
  the button opens the file for all of them.

### Changed

- **The ratio picker has no socket any more.** `resolution` is `socketless`, on
  every node that has it: a ratio arriving from the graph belongs on
  `aspect_ratio`, which reads the spellings other nodes actually use, and two
  doors into one setting meant the parser could be walked around. A workflow that
  had `resolution` converted to an input loses that link when it loads -- the
  input it pointed at no longer exists -- and the value it was feeding is worth
  checking on the picker afterwards.

### Fixed

- **The buttons stop appearing in the prompt.** `Open model list` and `Open guide
  folder` are canvas buttons with no value, but they still reached the API-format
  export as `"Open model list": null` -- an input the node never declared, in
  every workflow using this pack. `serialize = false` only keeps a widget out of
  the saved `widgets_values`; the prompt needs `serializeValue` as well. ComfyUI
  drops unknown keys, so this was noise rather than a failure.

- **Four things the README said that the code did not do.** The captioner was
  described as costing no runtime on a machine that had run one rewrite, which is
  true only when that rewrite went through the binaries: `gguf_runtime` defaults
  to `llama-cpp-python` wherever the wheel imports, and a safetensors base never
  touches llama.cpp at all, so for most installations the first caption is what
  pays for the archive. `llama_backend = auto` was documented as Vulkan at 34 MB
  when it takes CUDA -- 511 MB -- on Windows with an NVIDIA card of compute
  capability 8.6, 8.9, 12.0 or 12.1. The unpacked runtime was described as "its
  own `runtime/` folder" when the lookup is per backend, so a Vulkan build
  unpacked by hand does not answer for a run that resolved to CUDA. And the
  requirements table listed `llama-cpp-python` as what GGUF needs, against a
  section three pages down headed "nothing to install".

## 0.17.0 - 2026-08-26

### Added

- **MiniMax-H3 Prompt Rewriter Omni**, for LightX2V's third adapter - the first
  that hears. It is trained on Qwen2.5-Omni-7B, the same model this pack's
  captioners already use, so a reference reaches it as the asset itself rather
  than as a sentence somebody wrote about it: the picture, the clip, or the
  sound. It is also the only one of the three trained on **Ref2AV**, the
  full-reference task, which answers with six fields instead of three.

  One growing socket takes an IMAGE, a VIDEO or an AUDIO, so there is no wrong
  socket to plug into: what a reference is called follows from what it is, and
  pictures are numbered among pictures, sounds among sounds. The strip below
  shows what is connected, in what order, and what each will be called - and
  that order is the ordering: drag the second picture to the front and it
  becomes `<Picture 1>`. There is deliberately no relabelling here, unlike the
  Universal Writer's strip: the socket settles what a reference is, and a
  *subject* is something this adapter produces in `subject_definitions`, not
  something the request supplies.

  `duration` is snapped before it is written into the turn. MiniMax-H3 generates
  on a 17n+5 frame grid at 24 fps, so most lengths do not exist: ask for 10
  seconds and it is 243 frames, 10.13 s, and that is the number the alignment
  line quotes back. The widget stays what you meant.

- **The Omni adapter as GGUF**, converted from LightX2V's safetensors with
  llama.cpp's `convert_lora_to_gguf.py` and published at
  [pytraveler/MiniMax-H3-Prompt-Rewriter-LoRA-Omni-GGUF](https://huggingface.co/pytraveler/MiniMax-H3-Prompt-Rewriter-LoRA-Omni-GGUF)
  in `F16` (0.65 GB) and `Q8_0` (0.34 GB, same rewrite behaviour). Which means
  the Omni rewriter runs on the llama.cpp route with nothing installed, at a 6.2
  GB download rather than the 22.4 GB the safetensors base costs.

- **`models_omni` and `adapters_omni` in `models.json`**, holding the
  Qwen2.5-Omni-7B bases in both shapes the adapter is published for. Two kinds
  of near-miss are marked in the list rather than hidden: a Qwen2.5-Omni-**3B**
  is `(wrong size for the adapter)`, and a **Qwen2.5-VL-7B** - the same
  architecture string, the same 28 blocks, the same width, so the adapter *would*
  attach - is `(vision only, not an Omni build)`, told apart by its projector
  having no audio encoder.

- **A third tab on the Universal Rewriter, and Ref2VA with it.** Same prompt,
  same two frames, third adapter, one click. `model_omni` and `quantization_omni`
  belong to the tab; everything above them is shared, as before.

  The tab also brings the fifth task, and two sockets to feed it:
  `reference_video` and `reference_audio`, read by `Ref2VA` and by nothing else -
  the other two adapters have no ear, and the four frame tasks take pictures
  alone, so a sound connected to `FL2VA` is refused by name rather than quietly
  dropped. On `Ref2VA` everything connected is a reference in socket order:
  `first_frame`, `last_frame`, the clip, the sound.

  Its four extra outputs are appended **after** the three every task fills rather
  than interleaved with them, because ComfyUI addresses an output link by its
  slot index: putting `subject_definitions` in the middle would have moved
  `overall_soundscape` in every workflow already built on this node. The same
  trap as widget positions, one layer down.

  Four references and no strip, where the Prompt Rewriter Omni node takes twelve
  and lets you drag them: order is the whole labelling rule, and with four
  sockets the order is the order of the sockets.

### Fixed

- **A section deleted from the model list stays deleted.** Removing entries one
  at a time already stuck -- `seed_offered` records every name the packaged list
  has ever put in front of you, so anything you take out is not put back. But
  removing a whole section did not: the merge read an absent section as "this
  installation predates it" and copied the packaged one in wholesale, every
  start, forever. Which made a section the one edit the file would not keep,
  in the one file whose whole point is that it is yours to edit.

  The two situations are told apart by the same record the entries use. An
  installation that predates a section has never been offered its entries and
  gets all of them; somebody who deleted the section has been offered every one
  and gets none. Found while checking that `models_omni` and `adapters_omni`
  reach an existing user file - they do, and this was underneath.

- **A reference frame no longer arrives at the vision tower full size.** Qwen
  spends a token per 28x28 block, so a 1616x1616 picture - which is what a
  ComfyUI workflow hands over without thinking about it - is 3249 tokens. Two of
  them overflowed an 8k context before a word of the prompt was counted, and
  `FL2AV` died at `decode: failed to find a memory slot for batch of size 1316`
  with both pictures already encoded. `I2AV` with one picture survived, which is
  what made it look like a broken task rather than a budget.

  The size is not the only thing wrong with that. LightX2V's own inference
  scripts cap a picture on the processor - 301056 pixels for the Omni adapter,
  1024x1024 for the 8B - so a full-size frame is also a shape neither model saw
  in training. Both nodes now scale to their adapter's own ceiling, and a frame
  taken from a clip is capped harder still, at 100352 pixels, for the reason a
  clip is many pictures.

  The context is then sized to what the turn actually costs, measured off the
  written files rather than guessed, so a `Ref2AV` with eight references widens
  it instead of failing.

- **The Omni safetensors base is no longer refused as the wrong model.** The
  check that reads `config.json` looked one level in, at `text_config`.
  Qwen2.5-Omni keeps its language model two levels down, under
  `thinker_config.text_config`, because the checkpoint holds a talker and a
  vocoder as well - so the top level has no `hidden_size` at all and the base the
  adapter was trained on was reported as `not Qwen2.5-Omni-7B`. It now walks
  down.

- **And it now loads.** `AutoModelForImageTextToText` has no entry for
  `qwen2_5_omni`, only for the thinker inside it, which is the half the adapter
  was cut for and the only half that writes anything - so even past the check
  above the load would have failed with "unrecognized configuration class". The
  loader descends the same nested configs and takes the class from Transformers'
  own mapping.

- **A full KV cache no longer reports itself as an unreadable projector.** `find
  a memory slot` was not among the strings the failure hint recognised, so it
  fell through to the note about projector formats and sent the reader off to
  change models when the fix was one number.

## 0.16.6 - 2026-08-25

### Added

- **Each reference can be asked its own question.** Under every square on the
  strip there is now a narrow band in the same colour: dark while the reference
  is asked its role's usual question, lit once it is asked something else. Click
  it to write that question, right-click to take it back, hover to read it. It
  is per reference rather than per node because one node describes a picture, a
  clip and a sound at once, and a single box would have had to ask all three the
  same thing.

  **Two modes, and the band says which.** `+ instr` adds the line to the role's
  question; `= instr`, on a solid band, asks it *instead*. Both are needed and
  neither can be the only one: "never mention the window" is a rule, and asked
  on its own it leaves nothing wanting a description - the model answers the
  rule, with "No". "Always answer 'blah blah blah'" is a whole question, and
  leaving the role's question in front of it makes a small model settle the
  contradiction by describing anyway. A replacement drops the length preset too,
  since whoever writes the question owns the shape of its answer.

  The text rides in a hidden JSON widget, so it travels with the workflow and
  through the API like every other setting. A bare string there is read as an
  addition, which is the safe half for anything hand-written.

  Requested by [@808charlie](https://github.com/808charlie) in
  [#8](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/8).

- **`system_prompt` on the writers**, which is what aims them at something other
  than MiniMax-H3. The assembled guide is replaced wholesale by what you write
  there, and the guide is then not even fetched - so a system prompt written for
  LTX, Krea or Wan turns these into writers for those, offline, with no document
  downloaded to be ignored. The shortest way in is the
  `MiniMax-H3 Guide Prompt (any LLM)` node, which hands you the stock prompt on
  an output: take it, edit it, connect it back.

  The task message is never replaced - it carries the prompt, the aspect ratio
  and the duration, which any guide needs. And the answer is still split into
  the H3 sections, so a guide that replies with a paragraph fills
  `rewritten_prompt` and leaves the section outputs empty.

  Requested by [@808charlie](https://github.com/808charlie) in
  [#8](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/8).

### Fixed

- **A captioner's reasoning no longer ends up in the reference block.** The CLIP
  captioner has always cut the `<think>` block out of an answer; the GGUF one
  never did, so an empty `<think> </think>` opened every caption and a thinking
  model wrote its whole deliberation into `reference_assets` - from where it
  travelled on into the writer's prompt. Both paths cut it now.

  The cut alone is not enough, and cannot be: the writers render the chat
  template themselves and pass `enable_thinking=False`, while a caption cannot,
  because `llama-mtmd-cli` applies the template itself - that is what puts the
  media tokens in the right place - and publishes no switch for the thought
  channel. Reasoning is therefore still charged against `--predict`, which is
  how a thinking model produces a page of deliberation and half a sentence of
  caption. So every caption question now ends with a line asking for the
  description alone, which is the only instrument this path has.

  Reported by [@808charlie](https://github.com/808charlie) in
  [#8](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/8).

### Changed

- **Multi Reference Caption draws the same strip as the Universal Writer.** Its
  switches were drawn straight onto the canvas, which the Nodes 2.0 renderer
  does not draw at all; the squares are HTML, which both renderers do. So they
  are one mechanism now, and the node that had checkboxes has coloured squares
  instead: click one to silence its reference, read the label to see what it
  will be called and in what order. Dragging is not among them - this node
  writes the block in the guide's own order and the group an asset is plugged
  into decides its label.

- **New widgets go at the end of a node, always.** ComfyUI restores a saved
  node's widget values by position, so a widget added anywhere else hands every
  widget below it its neighbour's value: a workflow saved before the upgrade
  came back with `max_frames` holding what `context_size` had. Nothing shipped
  in that state, but it is worth writing down, because the obvious place to put
  a new setting is next to the one it belongs with.

## 0.16.5 - 2026-08-24

### Fixed

- **A captioner no longer reserves the whole context the model was trained on.**
  `--ctx-size 0` reads as "let llama.cpp decide" and means "the context this
  model was trained for", and the packaged captioners hid the difference:
  Qwen2.5-Omni asks for 32k and fits anywhere. Qwen3-VL asks for 262144 tokens,
  and its cache is 36 layers of 8 KV heads at 128 dimensions, K and V, in f16 -
  144 KiB a token, so 36 GiB of KV cache allocated before a single pixel has
  been read. On a 32 GB card the run died at `failed to allocate buffer for kv
  cache`, having never looked at the picture, and llama.cpp's own auto-fit could
  not rescue it because the node pins `--n-gpu-layers`.

  0 now means "what this run needs, and never more than the card can hold". The
  context length and the shape of the cache are read from the GGUF header the
  model scan already parses, and sized against the number of references and the
  memory of the device the run is bound for. A number typed into `context_size`
  is still honoured exactly as typed, and a header too thin to size against
  falls back to letting llama.cpp decide, as before.

  Reported by [@808charlie](https://github.com/808charlie) in
  [#7](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/7).

### Changed

- **A failed caption says which way it failed.** The note about projector
  formats was printed on every non-zero exit from `llama-mtmd-cli`, so an
  out-of-memory came back dressed as a model mtmd cannot read - and sent the
  reader to study the model while the child had already said `cudaMalloc
  failed`. An allocation that did not fit and a context too small for the frames
  now each get their own answer, naming the widget that moves them, and the
  projector note is left for the exits that are actually about the projector.

- **The captioner scan stops narrating.** A model sharing a folder with an
  mmproj it could not be paired with printed a line naming every projector in
  that folder, at INFO. A flat `models/LLM` holding a dozen unrelated quants and
  five projectors therefore announced twelve models by five names each - four
  times over, once for every node that offers a captioner dropdown, every time
  ComfyUI asked for the node definitions. One line per folder now, at DEBUG.

  Reported by [@808charlie](https://github.com/808charlie) in
  [#7](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/7).

## 0.16.4 - 2026-08-24

### Changed

- **An installed `llama-cpp-python` no longer looks like something that should
  have spared a caption run its download.** It cannot: a reference asset goes
  through `llama-mtmd-cli`, a program, and the wheel is a set of shared
  libraries loaded by ctypes with no executables in it at all - a CUDA one
  compiled from source included, since that build produces `libllama.so` and its
  neighbours and no CLI targets. So a machine with a perfectly good wheel still
  fetches the release archive to caption an image, and the only account of it
  was 32 MB going past.

  The captioner now says so before the download rather than after, in the log,
  and again in the refusal when there is no download to be had. `gguf_runtime`
  is a writer setting; the caption nodes have no wheel path at all.

- **`llama_backend = cuda` on Linux says what a build of your own is, and what
  is not one.** The refusal already said that upstream publishes no Linux CUDA
  archive and that a build you compiled is run as it is. What it left out is
  that `llama-cpp-python` is not such a build, whatever it was compiled with -
  the reasonable next thought for anyone who has just built the wheel with
  `-DGGML_CUDA=on` and expected the caption nodes to follow. It now names the
  two cmake targets that produce the missing programs, and `llama_bin.txt`
  beside `MINIMAX_H3_LLAMA_BIN` and `PATH`. On a caption run it carries the
  search report too, and that report names `llama-mtmd-cli` rather than the
  completion binary nobody was looking for.

- **A runtime download that cannot reach GitHub prints the way to do it by
  hand.** The asset URLs, the folder to unpack them into, and the one thing that
  goes wrong quietly when a file manager does the unpacking: the shared
  libraries are symlinks and have to stay symlinks. A stack of identical
  connection errors is not advice on a machine that is deliberately offline.

  Reported by [@808charlie](https://github.com/808charlie) in
  [#7](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/7).

## 0.16.3 - 2026-08-22

### Changed

- **A GGUF that will not load now says why.** llama-cpp-python raises one
  message for every load failure - `Failed to load model from file:` and the
  path - and llama.cpp's own explanation goes to the C-level stderr this backend
  suppresses, so the commonest failure of all arrived with no reason attached:
  a model whose architecture is newer than the llama.cpp compiled into the
  installed wheel. Qwen3-VL needs a build from 2025-10-30 onwards and Qwen3.5
  one from 2026-02-10, while llama-cpp-python 0.3.16 carries llama.cpp from
  2025-08-14 - so plain Qwen3 loads there and every newer family fails
  identically, which reads as the node being broken.

  The refusal now names the architecture, read out of the file's own header, and
  says whether this build has a loader for it, read out of the architecture
  table compiled into the library. It has to be read that way: the C API
  publishes neither that table nor the build it came from, and the package
  version answers nothing either, since forks number themselves and any version
  can be built against any llama.cpp. A stripped or packed library, where the
  search would prove nothing, falls back to the general message rather than
  accusing the wrong thing.

  Reported by [@808charlie](https://github.com/808charlie) in
  [#4](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/4).

## 0.16.2 - 2026-08-22

### Fixed

- **The llama.cpp runtime unpacks on Linux and macOS.** The guard around tar
  extraction refused every symlink outright, and the official Linux and macOS
  archives ship their shared libraries as SONAME symlinks -
  `libllama.so.0 -> libllama.so.0.0.10310`, ten of them in each Linux build and
  eighteen in the macOS one - so the very first download died on
  `refusing archive member outside the target: 'llama-b10310/libllama.so.0'`
  and no machine outside Windows ever got a runtime at all. Windows was never
  affected: its archives are zip, and that branch has a check of its own.

  Those links are not decoration. `ldd llama-completion` resolves
  `libllama.so.0`, `libggml.so.0` and `libggml-base.so.0` - the links
  themselves - so keeping the files and dropping the links would have unpacked
  a runtime the loader still refuses to start.

  A link is now refused only when its target really does leave the destination,
  which is the zip-slip risk the guard is there for. The two kinds are resolved
  from the places `tarfile` resolves them from: a symlink's target relative to
  the link's own directory, a hardlink's relative to the extraction root. One
  base for both would count the link's own depth twice and wave through
  `build/bin/x -> ../../secret`, two levels above the destination, as though it
  were `secret` inside it. An absolute target is refused outright.

  Reported and fixed by [@ViolinKaine](https://github.com/ViolinKaine) in
  [#3](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/pull/3),
  against release b10310 on Linux.

## 0.16.1 - 2026-08-22

### Added

- **A path in a file, for a server whose environment is not yours to set.** One
  line in `ComfyUI/user/minimax_h3_rewriter/llama_bin.txt` — the folder your
  llama.cpp was built in, or the binary itself — and the node runs that build.
  It is read after `MINIMAX_H3_LLAMA_BIN` and before everything else.

  This is what `MINIMAX_H3_LLAMA_BIN` cannot do on a server. An export reaches a
  server started from that same shell and nothing else: a systemd unit, a
  container entrypoint or a launcher script hands the process an environment of
  its own and never reads your `~/.bashrc`, so the variable is simply absent
  where it matters — and so is anything you added to `PATH` the same way. The
  file is read by the node itself, and does not care who started ComfyUI.

### Changed

- **When no llama.cpp is found anywhere, the refusal prints what this process
  actually had.** The variable and whether it is set here, the file and whether
  it exists, the unpacked runtime folder, and `PATH` with its entry count — plus,
  on Linux, the one command that shows the running server's real environment.
  "Put it on PATH" is useless advice to someone who did exactly that in a shell
  the server never saw, so the message reports the search rather than repeating
  the instruction.

## 0.16.0 - 2026-08-21

### Added

- **An llama.cpp the machine already has is run as it is, and nothing is
  downloaded.** Before fetching the official binaries the node now looks in three
  places, in order: the path in `MINIMAX_H3_LLAMA_BIN` — the executable itself or
  the folder holding it — then its own `runtime/` folder, then `PATH`.

  This is what a build you compiled yourself was missing. `llama_backend` names
  an archive to fetch from upstream, and upstream publishes no CUDA archive for
  Linux at all, so `llama_backend = cuda` there was a dead end whatever the
  machine had on it — a CUDA llama.cpp sitting on `PATH` included, because
  nothing ever looked at `PATH`. Now it is found; once it is, `llama_backend`
  stops mattering, since it chooses a download rather than what an existing
  binary was compiled against; and `device = cuda:0` does what it says.

  The caption nodes take `llama-mtmd-cli` from the same place, because every
  build puts it beside the completion binary. A build carrying one and not the
  other — a distribution package, usually — sends the node back to the archive
  for that one job instead of refusing it.

  A variable pointing at nothing raises rather than falling through to a
  download: naming a build is an instruction, and a typo should not cost half a
  gigabyte of archive.

### Changed

- The `llama_backend` tooltip and both READMEs say where the runtime is looked
  for, and the refusal for `llama_backend = cuda` on Linux now ends with what to
  do about it rather than only with what upstream does not publish.

## 0.15.0 - 2026-08-21

### Added

- **"MiniMax-H3 Universal Rewriter" - both prompt-rewriter LoRAs in one node,
  with a tab choosing which one runs.** The two existing rewriter nodes are
  unchanged and still registered.

  What the tab owns is `model` and `quantization`, one pair per adapter, and
  nothing else. The prompt, the task, the aspect ratio, the duration, the seed
  and both frame inputs are shared, because they mean the same thing to both -
  so trying the other adapter is one click rather than a second node kept in
  step by hand. The widget the other tab uses is hidden rather than reset, and
  survives a save and load, so it is still set to whatever you last chose.

  The task switch is shared too, and the 27B tab does not touch it: it shows
  T2VA lit with the three frame tasks greyed out, and clicking does nothing, so
  the value the 8B tab had is still there when you switch back. Run the 27B tab
  with frames connected and the node says on itself that it is not reading them,
  and where to put them instead.

  Two IMAGE inputs, `first_frame` and `last_frame`, each with a checkbox on its
  own row, and a switched-off row counts as unplugged.

  There is no captioner on the 27B tab, and that was tested rather than assumed.
  A description folded into the prompt does reach the adapter and survives its
  trained shape - but the picture is absorbed into the scene rather than pinned
  to 0.00 seconds, which is what the LoRA's own page says: T2VA finished, FL2VA
  not. A widget for it would have promised the frame task the 27B cannot do.

- The two frame rows' checkboxes, the tab strip, the task switch and the
  aspect-ratio picker are drawn by the same code the Universal Writer uses,
  which moved into `web/js/mmx_controls.js` rather than being copied.

### Changed

- **The Universal Writer's task switch greys out every task the strip cannot
  supply, not only Ref2VA.** It counts the squares badged `pic`, which is the
  count the node already refuses on: nothing connected lights `T2VA` alone, one
  picture lights `I2VA` and `L2VA`, two light `FL2VA`, and three grey all of
  them - three is as impossible for `I2VA` as none is. The greyed button carries
  the sentence the run would have raised, so the fix reads the same before and
  after. Badges are counted rather than sockets, so turning a picture into a
  subject lights the task it was blocking.

- Each rewriter's engine plumbing is now a function rather than a method, and
  the node calls it. Which format the base model is in, which adapter goes with
  it, which of the three engines runs: one copy, called from two nodes.

### Fixed

- A widget hidden by this pack's own scripts is now hidden in **both** node
  renderers. The classic canvas reads `widget.hidden` and the Nodes 2.0 renderer
  reads `options.hidden`, and only the first was being set - so the checkbox map
  on Multi Reference Caption was drawn as a text field under *Modern Node
  Design*, which is exactly the widget the checkboxes exist to replace.

## 0.14.1 - 2026-08-21

### Added

- **The 8B rewriter runs the safetensors build as well as the GGUF one.** The
  adapter is published as `adapter_model.safetensors` on
  `lightx2v/MiniMax-H3-Prompt-Rewriter-LoRA-8B`, trained on the official
  `Qwen/Qwen3-VL-8B-Instruct` folder, and until now the node could only reach
  the GGUF conversion of both. Now the base model list offers either shape and
  the node picks the engine from it.

  What the route buys is residency. A GGUF base with frames runs through
  `llama-mtmd-cli`, a fresh process each time, so `keep_model_loaded` could only
  ever work for T2VA; safetensors loads in ComfyUI's own process through
  Transformers and PEFT and stays there for every task. What it costs is the
  download: 17.5 GB of base and 2.8 GB of adapter against 4.7 + 0.7 + 0.7.

- **`quantization` on the 8B rewriter**, the same widget the 27B has and for the
  same reason: `nf4` needs about 8 GB of VRAM, `int8` about 13, `bfloat16` about
  20. Ignored for a GGUF base, which carries its own.

- **The "Open model list" button on two nodes that were missing it** - the 8B
  rewriter and Multi Reference Caption. Both pick their model from `models.json`
  like every other node, so both had every reason to offer the button and no
  reason not to.

### Changed

- **The base-model check knows which adapter is about to be applied.** It
  compared four numbers from `config.json` against constants that always
  described Qwen3.6-27B, so it could only ever answer for the 27B; the four now
  travel together as a `Shape` and the caller says which one it means. A
  Qwen3-VL-4B is refused for the 8B adapter by name and number -
  `hidden_size is 2560, the adapter needs 4096` - rather than after the
  download. Nothing changes for the 27B, which passes its own shape.

- The transformers engine splits generation into a step that prepares inputs and
  a step that runs them, so the multimodal path could be added without a second
  copy of the sampling, streaming and interrupt handling. A checkpoint's
  processor is loaded and cached beside its model, and a text-only checkpoint
  simply has none.

- **The adapter sections reach your `models.json` at last.** `adapters` and
  `adapters_8b` are dicts, and the merge that keeps a live list current is set
  algebra over named entries in a *list*, so it had never walked them: no
  adapter entry has ever been written into anybody's copy. Reading still worked,
  because an unconfigured entry falls back to the packaged value, but there was
  no line to point at a conversion of your own - which is the whole reason the
  file is yours to edit. They are now merged one format at a time and recorded
  in `seed_offered` under the section name, so a format published later arrives
  and one you delete on purpose stays deleted.

- A chat template found on the tokenizer rather than on the processor is used
  rather than refused. Qwen3-VL-4B is one such checkpoint, and its tokenizer's
  template writes the same image placeholders.

## 0.14.0 - 2026-08-21

### Added

- **MiniMax-H3 Universal Writer** - one node for a whole shot: the references,
  the order they are in, and the rewrite. It covers what Multi Reference Caption
  and both writer nodes cover, for all five tasks at once. Those three are
  unchanged and stay in the menu, so nothing already built stops working.

  The reason to fold them together is order. `Picture 1` and `Picture 2` are not
  interchangeable in FL2VA - one opens the video and the other closes it - and
  until now the only thing deciding which was which was the order the caption
  node happened to write them in, which came in turn from which slot each was
  plugged into. Real, load-bearing, and nowhere on screen.

  One socket takes an image, a clip or a sound, and slots grow as they fill. The
  strip under the inputs is where a reference gets its label and its number: drag
  a square to move it, click its label to say what an image is for (`pic`,
  `subj`, `vid`), click its number to switch it off without unplugging it. So one
  socket still produces the four labels Ref2VA allows, and the distinction Multi
  Reference Caption makes with four groups of inputs is made here on the square.

  Verified in ComfyUI 0.30 on every task. FL2VA and I2VA with two images; Ref2VA
  with an image, a second image relabelled a subject, and an audio clip on the
  same growing socket, which came back as `Subject 1`, `Video 1` and `Audio 1` in
  strip order; T2VA with references connected and correctly ignored without
  loading a captioner at all. Reordering the strip reorders the block.
  Relabelling a square changes both the instruction the captioner is given and
  the label the answer is written under. A task the strip does not match is
  refused before anything is downloaded or loaded, and so is Ref2VA with every
  reference switched off. A workflow saved and reloaded came back with every
  widget value in place.

- **The reference strip, the task switch and the aspect-ratio picker are drawn
  controls**, in HTML through `addDOMWidget` rather than on the canvas. That is
  the one widget mechanism ComfyUI renders in both the classic canvas and the
  Nodes 2.0 renderer, and it needs no Vue: the frontend is a Vue application but
  does not export Vue, and its own registry of Vue widget types is a closed list.

  Each control takes over an ordinary widget the node declares and keeps that
  widget's name and its place in the node. A workflow stores widget values by
  position, so a control sitting *beside* the widget it replaces rather than in
  place of it would shift every value after it; and a browser that never loads
  the script falls back to a text field and two dropdowns, with the node still
  running.

  They are kept off the right-side Parameters panel with `hideInPanel`, the flag
  ComfyUI's own Load3D and text-preview widgets use. That panel picks a component
  with `getComponent(widget.type) || WidgetLegacy` and has no branch for a DOM
  widget, so all it can draw is an empty labelled row - and it could not do better
  anyway, since showing one HTML element in the panel would mean taking it off the
  node.

- **`duration` is a slider on the new node**, in tenths of a second. Its upper
  end is the node's own `max_duration` property - right-click, Properties Panel -
  and 30 seconds until changed. A widget's range is fixed when the node is
  declared and one number cannot suit every graph, so the server accepts up to
  ten minutes while the slider spans whatever the graph actually uses. The other
  nodes keep their whole-second `duration` exactly as it was.

### Changed

- `guide_prompt` accepts a fractional duration. The task line is written as `10s`
  and `7.5s` rather than `10.0s`, so a whole number of seconds still reads like
  one. Every existing node passes whole seconds and is unaffected.

- The checkboxes drawn on input rows are shared code. `web/js/slot_switches.js`
  now holds the drawing, the hit test and the column arithmetic that
  `multi_caption_switch.js` used to carry alone, and both nodes configure it with
  their own idea of which slots take a checkbox and where the state is kept.
  No behaviour change on Multi Reference Caption.

  Worth knowing while that code is on the move, and true before this release as
  well: those checkboxes are canvas drawing, and ComfyUI's experimental "Modern
  Node Design (Nodes 2.0)" returns from `LGraphCanvas.drawNode` before any
  per-node callback runs. On that setting they are neither drawn nor clickable,
  on either node. The new node's squares reach the same state, which is one
  reason each of them carries the on/off toggle as well.

- An empty caption is reported rather than passed on quietly. The label still
  goes into the block, because the strip promised that number to that square and
  closing the gap would make it lie - but a bare `Subject 1:` tells the writer an
  asset exists without saying what it is, so the node now names the slot on
  screen and in the log. Seen on a thinking-model text encoder through the `clip`
  route, where the answer is a reasoning block that never closes.

## 0.13.0 - 2026-08-19

### Added

- **MiniMax-H3 Prompt Rewriter 8B (sees frames)** - a second rewriter node, for
  LightX2V's new adapter on Qwen3-VL-8B-Instruct. It is multimodal, so where the
  27B has to be told in words what a reference frame contains, this one is shown
  the frame and writes the alignment line from what it sees. Four tasks -
  T2VA, I2VA, FL2VA, L2VA - against the 27B node's one, on ~6.1 GB of download
  and ~9 GB of VRAM.

  Two engines, picked by the task. T2VA has no pictures in it and takes the
  ordinary text path, so no projector is loaded and `keep_model_loaded` works.
  The other three carry frames and go through `llama-mtmd-cli`, which is a fresh
  process per run and therefore cannot keep anything resident; the node says so
  in the log rather than ignoring the switch.

  Verified on all four tasks against Qwen3-VL-8B-Instruct Q4_K_M with the F16
  adapter. T2VA opens straight on the three fields; the other three open with
  the alignment sentence, verbatim in the trained wording. With `use_lora` off
  the same model still fills the three fields - the contract is in the system
  prompt, not only in the LoRA - but stops writing `[Shot 2]` cut markers and
  comes back about a third as long, which is the adapter's visible work.

- **`adapter` is a dropdown.** It lists both LoRAs at both published precisions,
  plus every `.gguf` adapter already in your ComfyUI model folders, labelled with
  its architecture so `qwen35` and `qwen3vl` are told apart. Picking a
  quantisation used to mean hand-editing `models.json`, which is a power-user
  path rather than an interface. The first entry is the old default string,
  character for character, and means "whichever build matches the base model you
  picked" - so saved workflows keep their choice and pick up the right adapter on
  either node.

  What is lost with it: the field can no longer be typed into, so a converted
  LoRA is pointed at by putting the file in `models/LLM` rather than by writing a
  path. A path that a saved workflow already carries still resolves.

- **`models_8b` and `adapters_8b` in the model list**, holding the 8B base models
  (Q4_K_M and Q8_0, each with its projector) and the 8B adapter. Lists of their
  own because an entry from either family would fail to load in the other's node.
  Both are merged into an existing `models.json` on update, and the previous copy
  is kept as `.bak` as always.

### Fixed

- **A folder holding several models and one projector paired all of them with
  it.** `models/LLM` with a dozen unrelated GGUFs in it and a single `mmproj`
  satisfied "only one projector, so it must be the right one", and the captioner
  list offered every model in the folder paired with that projector - a 27B text
  model handed a projector built for an 8B, which loads and then writes gibberish
  rather than failing. The shortcut now applies only when there is exactly one
  model in the folder too; otherwise the names have to match, as they already did
  when there was more than one projector.

- **The Q8_0 build of the 27B adapter was invisible to anyone who installed
  before it existed.** `adapters` is a dictionary, and the merge that keeps model
  lists current is set algebra over named entries in a *list*, so it never
  reached it. The packaged alternatives are now folded into a live list that
  points at the same repository and names none of its own - which includes a list
  written before the publisher's account was renamed, since the old id is
  recognised as the same publication.

### Changed

- The packaged list names `pytraveler/...` for the converted GGUF adapters, the
  account having been renamed from `ivanfromm`. Hugging Face redirects the old
  id, so nothing has to be edited and existing lists keep working.

- `llama-cli` is now called with `-st`. It is the fallback binary, used only when
  `llama-completion` is missing, and on Qwen3-VL it enters chat mode despite
  `-no-cnv` and then waits for a second turn - so the node hangs rather than
  fails. On `llama-completion`, which is what actually runs, it changes nothing:
  byte-identical output on Qwen2.5-Omni-3B and on Qwen3-VL-8B.

## 0.12.1 - 2026-08-17

### Fixed

- **The LoRA was silently not applied on llama-cpp-python builds that have moved
  to the newer adapter API.** The backend passed the adapter as
  `Llama(lora_path=...)`, which is how upstream has always spelled it. Builds
  that replaced it with a registry - `load_lora(name, path)` at load time, then
  `active_loras=[{"name": ..., "scale": ...}]` per call - no longer have that
  parameter, and `Llama.__init__` takes a `**kwargs` it never reads, so the
  argument was accepted and thrown away rather than rejected. Nothing raised,
  the log still announced the adapter, and the node answered from the plain base
  model: `use_lora` on and off produced byte-identical text, with cut points in
  the base model's `00:00-00:05` ranges instead of the trained `00:08.500`.

  Which API a build offers is now decided by reading the signature, because the
  way this fails is silence and there is no exception to catch. The `TypeError`
  guard it replaces could never have fired - the `**kwargs` is in every build,
  upstream's included, and there it simply did not matter. A build with neither
  API now refuses and points at `gguf_runtime: llama.cpp`, whose `--lora` was
  never affected, instead of quietly running an unadapted model.

  Registration is read back with `list_loras()` rather than assumed.
  `Llama.eval` looks adapters up by name and skips a miss with a warning it
  prints only when `verbose`, which this backend turns off, so an unchecked
  `load_lora` would have rebuilt exactly the same silence one layer down. A
  successful registration now writes one `INFO` line naming the adapter and the
  count of loaded ones.

  Reported, diagnosed down to the line and verified by
  [@ioritree](https://github.com/ioritree) in
  [#2](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI/issues/2),
  against JamePeng's CUDA fork at 0.3.47.

- **Access violation on unload, once the adapter really is attached.** That same
  registry is walked by `LlamaModel.close` *after* it has freed the base model,
  so `llama_adapter_lora_free` runs against memory that is already gone and the
  ComfyUI worker thread dies with `access violation reading 0x...` on every
  unload. The adapters are now released while the model they point into is still
  alive, which hands `close` an empty registry and the bad branch is never
  entered. Nothing is freed twice - the adapter's own `free` guards on its
  pointer - and builds without the newer API do not have the method at all, so
  they are untouched.

## 0.12.0 - 2026-08-16

### Added

- **A `clip` input on both caption nodes: describe with a model ComfyUI already
  has loaded.** The GGUF route runs `llama-mtmd-cli`, one process per asset, so a
  shot with five references reads the weights off disk five times. Connect a
  multimodal text encoder from `CLIPLoader` instead and the same work happens
  inside ComfyUI, on a model its own allocator is holding: read once, reused for
  every asset, and reused again on the next run. Measured on Gemma-4 12B: three
  assets - an image, a clip and its soundtrack - in 24 s, with one
  `Requested to load` in the log covering all of them.

  This settles the question of running `llama-mtmd-cli` in its chat mode to avoid
  reloading. That would have meant driving an interactive process over stdin and
  scraping its prompt out of stdout, against a runtime whose own rule is that a
  child's stdin is closed. The encoder route gets the same saving with a
  documented API and no subprocess at all, so the chat-mode idea is dropped.

  Nothing is replaced. `model` stays exactly as it was and is simply not
  consulted while `clip` is connected; leave the input empty and both nodes
  behave as before, down to the wording of their errors.

- **Encoder capability is checked before anything runs**, the same courtesy the
  GGUF route pays with its projector header. What is looked for is the audio
  *projector* rather than the audio *encoder*, and the difference is not
  cosmetic: Gemma-4 E2B and E4B carry a real audio encoder, while the 12B is the
  encoder-free "unified" build that projects audio frames straight into the
  language model and has no encoder to find. Probing for one would have reported
  a model deaf while it was listening perfectly well. Gemma-4 31B, which
  genuinely cannot hear, is refused; so is Qwen3-VL.

- **Reasoning is cut off the caption.** Asking a model not to think is not the
  same as it not thinking: Gemma-4's decoder rewrites its thought channel into
  `<think>`/`</think>`, and an fp8 E4B fills that channel with a page of analysis
  even though the prompt primes it closed. A caption is one line of a reference
  block, so everything up to the closing tag is dropped, and an unclosed block -
  what a truncated answer leaves - goes with it.

  Two related findings about Gemma-4 E2B/E4B, both reproduced with ComfyUI's own
  `Generate Text` node on the same checkpoint and therefore not this pack's to
  fix: it reasons out loud as above, and audio never reaches it - the caption
  comes back saying no clip was provided. The node warns in the log when it sees
  that shape of encoder rather than refusing, since another checkpoint may
  behave. Gemma-4 12B takes audio correctly, which is what the measurement above
  was made on.

### Changed

- **`media` decodes a VIDEO into an IMAGE batch as well as into PNGs.** Both
  sinks share the sampling, the seek strategy and `max_frames`, so a clip
  described through either route is described from exactly the same frames. The
  frames reach the encoder as `image=` rather than `video=` on purpose:
  Qwen3-VL's tokenizer has no video argument and would have ignored them in
  silence, and Gemma-4's video path re-subsamples to 1 fps, which would have
  quietly overruled `max_frames`.

## 0.11.0 - 2026-08-15

### Added

- **A third output on `Guide Prompt (any LLM)`: both prompts in one string.**
  Almost every LLM node takes a single prompt, so wiring this one up has always
  meant a string-concatenate node in the middle. The pairing that prompted this
  is ComfyUI's own `Generate Text`, new in 0.30: it runs a language model inside
  ComfyUI's process, off a checkpoint loaded by `CLIPLoader`, which makes
  `CLIPLoader` plus `Guide Prompt` plus `Generate Text` the shortest route to
  this pack's output with nothing downloaded at all - if a Qwen3-VL or Gemma-4
  text encoder is already on disk for an image model.

  `Generate Text` needs three settings to cooperate, and the README now names
  them: `max_length` well above its default of 512, which is an output budget
  that six Ref2VA sections do not fit into; `thinking` off; and
  `use_default_template` left alone.

- **`format` on the same node, `plain` or `chatml`.** `plain` joins the two
  prompts with a blank line and lets the LLM node apply the model's own chat
  template, which puts the guide inside the user turn - correct everywhere, and
  the default. `chatml` writes the turns out here instead: Qwen's tokenizer skips
  its own template as soon as the text starts with `<|im_start|>`, so the guide
  arrives as a real system message. That same branch skips Qwen's thinking
  suppression, so the empty think block is written along with it, for the reason
  the GGUF route renders templates with `enable_thinking=False`. It is
  Qwen-shaped by construction and says so.

  The new output is appended and the new widget is optional, so a saved workflow
  keeps every value and every wire it had.

## 0.10.0 - 2026-08-15

### Added

- **`MiniMax-H3 Multi Reference Caption`, a whole shot's references in one
  node.** A chain of caption nodes is exact but it grows: five references are
  five nodes, five wires and five chances to leave the wrong role on one of
  them. This node has no `role` widget at all - the group an asset is plugged
  into is its label. That is the guide's own vocabulary made structural: Ref2VA
  defines exactly four reference labels and forbids inventing more, so
  `subjects`, `pictures`, `videos` and `audios` cover the format completely, and
  describing an image as audio stops being possible rather than merely
  discouraged. Slots grow as they are filled, one spare always waiting, which is
  `io.Autogrow` from ComfyUI's v3 node API.

  The block comes out in the guide's order - subjects, pictures, videos, audio -
  rather than in wiring order, and each label is still numbered within its own
  category, continuing from whatever arrives on `previous`, so the node sits in
  a chain with single caption nodes on either side. `model`, `length`, `seed`,
  `max_frames`, `context_size` and `bypass` are shared by every asset in it.
  `description` and `instruction` are not carried over: text written by hand
  belongs to one asset at a time, and the single node still has them.

- **A checkbox on each reference slot, on the slot's own row.** A caption costs
  a model load and seconds to minutes, which makes "everything except this one"
  the ordinary thing to want, and pulling the wire out to get it throws away the
  wiring that was the point. A dropdown of names would have been the cheap
  answer and the wrong one: the whole value is being able to hit the switch
  belonging to the input you are looking at. ComfyUI will not lay a widget out
  there - the frontend sorts every plain socket above every widget, whatever
  order the schema asks for - so the box is drawn onto the node at the row's own
  height and the click is picked up from the canvas. The state itself is an
  ordinary hidden widget holding JSON, which is what makes it survive a save and
  reach the backend through the API like any other value; only switched-off
  slots are written down, so an untouched node stays empty in the saved
  workflow. A frontend that never runs the script leaves the JSON field visible
  and everything still works.

- **A video slot takes a `VIDEO` or an `IMAGE` batch.** Video loaders disagree
  about which they hand out - VideoHelperSuite's `Load Video (Upload)` gives
  frames, not a `VIDEO` - and both are the same reference, so the slot accepts
  either and the run sorts out which one arrived. Frames are sampled evenly up
  to `max_frames` in both cases, so the cost of a clip stays independent of its
  length.

### Changed

- **The pack no longer registers all or nothing.** The new node needs a recent
  ComfyUI for its growing inputs, so it is registered on its own and an install
  too old for the v3 node API loses that one node instead of every node in the
  pack to a single failed import.

## 0.9.5 - 2026-08-14

### Added

- **`bypass`, on the four nodes that run a model.** The LoRA rewriter, both
  guided writers and the reference caption node each grew a switch that skips
  the model outright: nothing is downloaded, nothing is loaded, no VRAM is
  touched. The writers hand `prompt` straight to `rewritten_prompt`, which is
  the cheap way to hold a written prompt against the raw one without unwiring
  anything; the caption node passes `previous` through unchanged, which drops a
  single asset from the chain while leaving the chain wired. Numbering survives
  it, because every node numbers what it receives, so the assets after the
  bypassed one close the gap. The section outputs come back empty.

  ComfyUI's own bypass, Ctrl+B, cannot do this here: it forwards a connected
  link and nothing else, and every input these nodes write from is a widget. Hit
  Ctrl+B on the rewriter and there is no link to forward, so the nodes
  downstream are handed nothing at all. On the caption node it half works - the
  `previous` link is forwarded - and then fails on the first node of a chain,
  which has no `previous` to forward. The switch is the last widget on each
  node, so a workflow saved before this release keeps every value it had.

- **A badge above the node title, and a violet node while bypassed.** Collapsed,
  a node draws its title bar and nothing else, which is exactly the state in
  which the switch is out of reach and someone wants to fold a workflow up and
  turn one heavy step off. LiteGraph draws badges above the title whatever the
  node's state, and its hit test walks the badges carrying a click handler
  before it gives up, so the badge is clickable with the node collapsed and no
  canvas handler had to be patched to get there. The colour is what reads at the
  zoom where a whole workflow is on screen; it is swapped underneath the node's
  own colour getter rather than written to the node, which is how ComfyUI's
  native bypass does it too, so it never reaches the saved workflow and a node
  coloured by hand keeps the colour it was given. A frontend too old for badges
  loses the badge and keeps the switch, which is where the feature lives.

## 0.9.4 - 2026-08-10

### Added

- **`trust_remote_code`, off.** A Transformers checkpoint can carry its own
  modelling code, named by `auto_map` in its `config.json`, and loading such a
  model imports and runs that Python with your user's rights. Nothing in the
  shipped list does this - every `transformers` entry is a Qwen3.6-27B variant,
  and the GGUF entries never reach Transformers at all - so the switch changes
  nothing for the models the node offers. It exists for a model you added to
  `models.json` yourself: the node stops and says so instead of running the
  code, and turning the switch on is you saying which model you trust.

### Changed

- **`adapter` refuses a network path.** Every other model is picked from a
  dropdown, so a saved workflow carries the *name* of an entry and never a path;
  `adapter` is a text field because pointing it at a `.gguf` LoRA you converted
  yourself is a thing people do, which also means a workflow you downloaded gets
  to fill it in. `\\host\share\...` and `//host/share/...` are rejected before
  anything reads them, because merely looking at one is an authentication
  attempt against whatever host is named. A share of your own is reachable by
  drive letter as usual, and a path in `models.json` is not restricted at all.
- **The adapter that was applied is logged**, every run, at warning level when
  it is not the configured one. A swapped LoRA is otherwise invisible: the node
  still runs and still fills every field, it just writes something else.

## 0.9.3 - 2026-08-09

### Added

- **An entry in `models.json` can point at a file you already have.** `repo` may
  be a folder on this machine instead of a Hugging Face id, or the whole path
  may go in `file` with `repo` left out - both forms work, in all three
  sections, and the file is read where it lies with nothing downloaded and
  nothing copied. A path that does not exist is named and refused rather than
  downloaded around.

### Fixed

- **A broken `models.json` was the quietest failure in the pack.** The parse
  threw, the packaged defaults were served instead, and the dropdown looked
  ordinary - an edit that never took was indistinguishable from an edit that did
  nothing. The first entry of every model dropdown now carries the parse error
  with its line and column; picking it and hitting Run repeats the message and
  names the file to fix. The rest of the list is still there and ComfyUI still
  runs.

## 0.9.2 - 2026-08-08

### Fixed

- **An audio track from a video loader was rejected.** ComfyUI's own AUDIO is a
  plain `dict`, but nothing enforces that and the common loaders do not oblige:
  VideoHelperSuite hands over a `LazyAudioMap`, a `Mapping` that runs ffmpeg the
  first time a key is read, and `isinstance(audio, dict)` says no to it. The two
  keys are asked for instead of the container's type - and reading them is what
  makes a lazy input decode, so it has to happen there rather than in a
  membership test.
- **A VIDEO could hang the run for good.** `llama-mtmd-cli --video` feeds the
  file to `ffprobe` through *stdin*, and when the MP4 carries its `moov` atom at
  the front - which is what "faststart" means, and what ComfyUI, phones and most
  of the web produce - ffprobe has what it needs after a few kilobytes and exits
  without reading the rest. llama.cpp is still writing the remaining megabytes
  into that pipe and blocks there for good: no output, no error, no end. The
  same clip with `moov` at the end runs in six seconds. Frames are now decoded
  in-process instead - by seeking straight to each one on long clips, and to the
  frame rather than to its keyframe, so eight samples over a 250-frame GOP do
  not collapse onto four.
- **`max_frames` now means something for a VIDEO**, which is what makes the cost
  of describing a clip independent of its length: two seconds at 25 fps is 56
  images through the vision tower, and thirty seconds is 750.

### Added

- Screenshots of the T2VA writer, the Ref2VA writer, the Reference Caption chain
  and the options node in both READMEs, with the measured timings beside them.

## 0.9.1 - 2026-08-08

### Added

- **`device` - `auto`, `cpu`, or one `cuda:N` per GPU ComfyUI can see**, in one
  spelling across all three backends (`--device CUDA1` for the llama.cpp
  binaries, `main_gpu` for llama-cpp-python, `device_map` for Transformers). The
  important part is not the placement: **on another card ComfyUI's own models
  are no longer evicted first.** Every backend unloaded them unconditionally,
  which is right when both want the same VRAM and pure waste when they do not -
  it cost a full reload of the diffusion model after every rewrite. Pick a
  second card and `keep_model_loaded` becomes worth switching on. A device the
  machine does not have is refused, not quietly demoted.

### Fixed

- **Listing your GGUF models cost 31 seconds for ten files.** Building the
  dropdown needs six values from the first few kilobytes of each file, but
  `gguf.GGUFReader` materialises the whole header the moment it opens one -
  including `tokenizer.ggml.tokens`, a quarter of a million strings - and the
  bill arrived the first time ComfyUI answered `/object_info`. The header is now
  walked directly and skipped past: the same six values in **0.4 s**. A
  half-downloaded file is still refused, by checking its tensor offsets against
  its size rather than by failing to map them.

## 0.8.1 - 2026-08-08

### Changed

- **Models added to the pack after you installed are merged into your list.**
  Your copy is still never overwritten, but "we will not touch your list"
  quietly became "you will never see anything new", with nothing anywhere to say
  the node knew about more. The rule is set algebra, not a version check: beside
  the lists your file records `seed_offered`, every name the packaged list has
  ever put in front of this installation, and an update adds only the names that
  are in the pack, not in your file, and not already offered. An entry you
  deleted stays deleted, one you renamed is not duplicated, a genuinely new one
  arrives. One exception, once: a file written before this existed has no record
  of what it was offered, so on the first update everything missing comes back,
  and the previous file is kept beside it as `models.json.bak`. A file the node
  cannot parse is left exactly as it is.

## 0.8.0 - 2026-08-08

### Added

- **MiniMax-H3 Reference Caption.** The writer nodes read text, not pixels; this
  is where the text comes from. Connect an image, an audio clip or a video and a
  small multimodal model describes it into one labelled line of
  `reference_assets` - 3 s for a frame, 2 s for an audio clip, 5 s for a video on
  a 3.4 GB Qwen2.5-Omni-3B. It runs through the same llama.cpp binaries as
  everything else, so a machine that has run one rewrite downloads no runtime at
  all.
- **Chaining by wiring**: `reference_assets` into the next node's `previous`.
  Each label is numbered within its own category, which is the guide's own rule,
  so four assets come out as `Picture 1`, `Picture 2`, `Video 1`, `Audio 1` -
  not 1 through 4.
- **`role` picks both the label and the question asked.** The `Audio` question is
  the one that matters: `<Audio N>` is usually a *timbre* reference and a
  transcript throws away exactly the part that is needed, so the instruction says
  "do not transcribe" outright and asks for voice, delivery, instrumentation and
  ambience instead.
- **A `captioners` list in `models.json`**, with `mmproj` beside `file` - a
  multimodal model is two files from the same conversion. Only pairs that have
  actually been run are listed: llama.cpp's `mtmd` has to understand the
  projector format, and Gemma 4's aborts the process outright while
  `llama-completion` runs the same model as text with no trouble.

## 0.7.0 - 2026-08-08

### Added

- **The writer nodes - T2VA/I2VA/FL2VA/L2VA and Ref2VA.** The same output fields
  without the LoRA and without the 27B: MiniMax's own prompt-writing guide goes
  into the system prompt and any instruction-following GGUF writes to it. The
  smallest working setup drops from ~10 GB and ~13 GB of VRAM to **2.6 GB and
  ~5 GB**, and the four tasks the LoRA cannot do come with it. Ref2VA writes six
  sections instead of three, subject definitions and retention analysis included.
- **MiniMax-H3 Guide Prompt**, which hands the same system prompt to any LLM you
  already have, for people who would rather run the model themselves.
- **The guides are fetched from MiniMax's repository rather than bundled**, so an
  update to the guide is an update to the output without a release here.

## 0.6.2 - 2026-08-08

### Added

- **The base model's shape is checked before anything is downloaded.**
  Qwen3.5-9B carries the same `general.architecture = qwen35` in its header, so
  it looks like a match and the model list showed it - but it has 32 blocks of
  width 4096 where the adapter needs 64 of 5120, and llama.cpp refuses to attach
  the LoRA. The node reads those two header numbers first and says so. A 9B
  producing a plausible-looking rewrite is running **without** the adapter: the
  format is coming from the system prompt, not from the LoRA.
- **`gguf_runtime` - `auto`, `llama-cpp-python`, `llama.cpp`** - separating *what
  runs the model* from `llama_backend`, which picks *which official build to
  fetch*. Forcing the wheel now fails with a clear message when it is absent
  rather than quietly using something else, and forcing the binaries is the way
  out when the installed wheel is broken. Only the wheel can honour
  `keep_model_loaded`; the binaries hand the model back to the operating system
  when the subprocess exits.

## 0.6.0 - 2026-08-07

First public release, shared without a tag.

- The rewriter node: a short prompt in any language in, and H3's three fields -
  `integrated_multimodal_description`, `overall_soundscape`,
  `non_diegetic_music` - out, entirely locally.
- The LightX2V Prompt Rewriter LoRA on Qwen3.6-27B, in `nf4`, `int8` or
  `bfloat16`, or on a GGUF quant through llama.cpp with the binaries fetched on
  first use.
- Weights, adapter and runtime downloaded on demand into ComfyUI's own model
  folders, with progress on the node.
- A `models.json` of your own, copied on first use and never overwritten by an
  update.
