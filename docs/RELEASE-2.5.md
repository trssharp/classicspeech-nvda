# ClassicSpeech 2.5

## What's new

### Name desktop controls

- Assign **Label focused control** or **Label navigator object** in NVDA's Input Gestures dialog. Give a control a name without changing its role or action. ClassicSpeech saves the name only if it can identify the control again.
- In the editor, read **Control information**, then press Tab to edit the name. Clear the name and press Alt+G for a suggestion. Save a blank name to remove an override.
- In **General Settings**, use **Custom Labels** to search, edit, export or import labels. You can also turn on temporary labels separately for focus and object review. Suggestions use accessible text, not screenshots. A short description can help identify an icon-only button.
- More WPF buttons inside groups and toolbars support saved names. For applications without product names, moving the application can break the match. Optional positional matching is best for fixed layouts: if buttons exchange actions, the label can follow the wrong action.

### Save a presentation and hear voice changes

- Open **Presentation Presets** from the ClassicSpeech menu to save, load or share a set of speech settings. Presets include verbosity, tokens, timing, key labels and selected announcements, not voices or sound schemes. Select **Load** to apply a preset. Enter on the list accepts the dialog instead.
- In **Voice Profiles**, hear the selected category as you edit it. A category without overrides follows your current NVDA voice. Changing only the rate leaves other settings inherited. Existing saved profiles keep their settings. Closing the dialog restores your original voice.
- Automatic voice changes pause in the NVDA menu and settings dialogs that suspend configuration profiles. Explicit previews still work.

### Speech and keyboard changes

- NVDA+E reports a focused push or split button first, including Cancel. Otherwise it checks for the dialog default. This does not change what Enter does.
- To hear the window state on the first press of NVDA+T, enable **Include window state when reporting the title** in Misc. Spelling and copying still use only the title.
- The Token Editor keeps renames intact when splitting mixed-case words. Positive and negative states such as checked and not checked have independent names and mute settings. Position announcements such as 1 of 20 follow Number Processing.
- Recognized English Windows notifications omit repetitive introductory and closing words. Speech history keeps the original text.
- Alt+A activates Apply where available. Enter and numpad Enter on the General or Web category lists and the main Voice Profiles list work like OK. Confirmed profile, token and key label resets take effect immediately for that category, even if you later cancel.

### Updates

- Without an explicit saved choice, stable builds check for stable updates and development builds check for development updates. Saved channel choices are preserved. To return from a development build, choose **stable** under **Update from** in Advanced, accept the setting and run **Check for Updates** manually.

## Installation

Download **ClassicSpeech-2.5.nvda-addon** and its matching **.sha256** file. Verify the checksum, open the add-on and follow NVDA's installation prompts. The manifest specifies NVDA 2025.1 as the minimum and 2026.3.3 as last tested.

If you use development builds, export your custom labels before going back to an older build. Older versions may open libraries with newer label types read-only.
