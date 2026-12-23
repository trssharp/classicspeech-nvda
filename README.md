# ClassicSpeech

ClassicSpeech is an NVDA add-on for controlling what NVDA says and how it sounds. You can change spoken details, label desktop controls, review speech history, summarize web pages and assign voices or sounds to specific items.

**For everyday use**, download the [latest stable ClassicSpeech release](https://github.com/trssharp/classicspeech-nvda/releases/latest). This README describes `dev`, not the contents of that download. See the [rolling development changes](docs/DEVELOPMENT.md) for experimental features. A commit on `dev` does not automatically produce a public prerelease.

## Settings access

Press **NVDA+N**, then choose **Preferences → ClassicSpeech**:

- **General Settings**
- **Presentation Presets**
- **Web / Browse Mode Settings**
- **Voice Profiles**
- **Speech and Sound Schemes**
- **Check for Updates**
- **Reset All ClassicSpeech Settings**

These menu commands have no default gestures. To assign one, open **Preferences → Input Gestures** and filter by **ClassicSpeech**. You can also assign gestures for labeling controls, toggling schemes, switching to the next scheme and opening Help.

### Commands to try

- **NVDA+Shift+H** opens speech history. Use **Shift+F11** and **Shift+F12** to review previous and next entries, and **F12** to copy the current entry.
- **NVDA+Shift+U** reports selected element counts for the current Browse Mode page.
- **NVDA+E** reports an eligible focused push or split button first, even Cancel. Otherwise it looks for the dialog default. It cannot predict every application's Enter behavior.
- With **Include window state when reporting the title** enabled in **Misc**, the first **NVDA+T** also reports the window state when available. This option is off by default.

## User guide

The user guide explains every setting and command. Open it from NVDA's **Add-on Store**: on the **Installed add-ons** tab, select ClassicSpeech, press the Applications key or Shift+F10, and choose **Help**. You can also assign a gesture to **Opens the ClassicSpeech user guide** in Input Gestures. The guide's source is [English user guide source](doc/en/readme.html).

## What it does

### Custom Labels and Presentation Presets

Assign **Label focused control** or **Label navigator object**. Read **Control information**, then press Tab to edit **Custom name**. Save a blank name to remove an override. **General Settings → Custom Labels** lets you manage saved labels and separately enable temporary suggestions during focus or object review. Automatic names are not saved. See [Custom Labels and identification limits](docs/CUSTOM_LABELS.md).

[Presentation Presets](docs/PRESENTATION_PRESETS.md) capture selected settings such as verbosity, token order and key labels. Choose **Load** explicitly: Enter on the list acts like OK. Presets do not switch voices or schemes.

### Speech verbosity and formatting

ClassicSpeech can format selected NVDA object-speech details as semantic tokens, including name, role, value, state, position, description, hotkey, and tooltip. The **Spoken object details** checklist uses native NVDA checkbox announcements. Tooltip timing is intentionally unchanged because current speech routes cannot provide reliable full-token timing.

Position announcements are separate from the Position token and are set per verbosity profile:

| Profile | Default position behavior |
| --- | --- |
| Beginner | Announce on every move |
| Intermediate | Announce only the first item in a container |
| Advanced | Off |

The Intermediate profile leaves Description and Hotkey off by default. You can change these choices in **General Settings → Verbosity**.

**Read edit field contents when focused**, also in **General Settings → Verbosity**, is on for every profile by default. Moving to an edit field then speaks its current line, or "blank" when it is empty, as NVDA does natively. Clear it to hear only selected text, which was the behavior in 1.01.

### Voice Profiles

Current Voice Profile categories are:

- **Focus and navigation**
- **Review and object navigation**
- **Mouse**, for speech from NVDA's mouse tracking when you move a physical mouse or touchpad
- **Keyboard entry**
- **System and notifications** for explicitly scoped NVDA system-origin speech
- **Document and web formatting**, a voice for any item from NVDA's Document Formatting panel (font attributes, specific fonts and sizes, document information, pages and spacing, table information, headings and each heading level, links, lists, landmarks and other elements)

In the Voice Profiles dialog, you hear the selected category as you edit it. Document and web formatting uses explicit item previews instead. Closing the dialog restores the opening voice. See [how live audition works](docs/VOICE_PROFILE_LIVE_AUDITION.md).

A Voice Profile may select an exposed Voice or Variant and supported synthesizer settings. Untouched categories follow your NVDA voice. Automatic voice changes pause while NVDA suspends configuration profile triggers, such as in the NVDA menu.

**Export voice profiles** saves every synthesizer's profiles in one `.classicspeech-voices` file, and **Import voice profiles** reads one, replacing only the synthesizers and categories it contains.

A document and web formatting voice is used for the announcement and for the text itself, such as the bold words or the heading. An item may also use another installed synthesizer. NVDA loads that synthesizer each time the item is spoken, which adds a delay, so the active synthesizer is the fastest choice.

### Speech and Sound Schemes

You can replace selected NVDA sounds without changing NVDA’s own files. For roles, states, unlabeled graphics, window classes, document formatting and web elements, you can assign:

- a WAV sound, played in addition to the announcement or instead of it;
- a custom voice.

Items are grouped by category, and the dialog has a search box and a filter that shows only the items you changed. Each item's name in the tree says what is set. You can keep several named schemes and switch between them. Sounds and voices apply to focus changes, object navigation, the review cursor, say all, browse mode, and the physical mouse. An item without a sound or voice keeps NVDA's normal speech.

Each scheme, including Default, is its own folder under `ClassicSpeech\Schemes` in NVDA's user configuration folder (`%APPDATA%\nvda\ClassicSpeech\Schemes` for an installed NVDA). A scheme folder holds `scheme.json` and a `Sounds` folder with copies of the scheme's sounds, and **Open schemes folder** shows the folders in File Explorer. **Export scheme** saves a scheme with its sounds as one `.classicspeech-scheme` file, and **Import scheme** adds such a file as a new scheme. Schemes that earlier versions kept in NVDA's configuration move into folders automatically.

### Web / Browse Mode tools

Web / Browse Mode Settings provide ClassicSpeech's Web, Page Summary, Page Ready, heading-continuity, and supported Microsoft Edge notification options alongside the relevant native Browse Mode settings.

**Audio indication of focus and browse modes** is enabled by default and preserves NVDA's native audio indication. When you clear it, **Browse mode message** and **Focus mode message** become available:

- Their initial wording is NVDA's native text: `Browse mode` and `Focus mode`.
- Each message can be customized independently.
- Clearing a custom message restores the native wording for that mode.

### Conservative number processing

By default NVDA and your synthesizer read numbers. You can choose digits, pairs or full numbers for standalone whole numbers and recognized Position announcements such as `1 of 1900`. Separate options handle supported dates, currency, ordinals and phone numbers. Combined strings such as `5'5` stay literal.

## Safety boundaries

- ClassicSpeech does **not** automatically change NVDA's selected synthesizer. A formatting or scheme item that you set to another synthesizer loads it only for that item's speech, through NVDA's own configuration-profile mechanism, and then returns to your synthesizer.
- Voice Profiles are stored separately for each synthesizer.
- Reset all Voice Profile overrides clears every ClassicSpeech profile override for the active synthesizer, returning all categories to native NVDA Voice Settings.
- System routing is source-scoped. ClassicSpeech does not route every NVDA message through a System profile.
- Windows can place notifications in Notification Center without sending NVDA a live accessibility event. ClassicSpeech can only route notification speech that NVDA receives.
- ClassicSpeech does not mutate NVDA virtual buffers or replace native Browse Mode presentation.

## Installation and manual testing

The development manifest declares NVDA 2025.1 as the minimum and 2026.2 as last tested. Check the requirements of the release you choose. Open its `.nvda-addon` in File Explorer, accept NVDA's installation prompt and restart NVDA when prompted.

For experimental builds, use an official prerelease from [ClassicSpeech releases and prereleases](https://github.com/trssharp/classicspeech-nvda/releases), not an Actions artifact. With no saved choice, published dev builds check dev; stable, unknown, legacy and Scratchpad copies default to stable. To switch, choose the channel in **General Settings → Advanced**, accept it, then use **Check for Updates** and confirm. Automatic checks never switch channels or install updates. See [update channels](docs/UPDATE-CHANNELS.md).

For a manual development test, deploy only a verified source tree to the scratchpad using the process in the [development workflow](docs/DEVELOPMENT-WORKFLOW.md). Do not edit the scratchpad copy as the source of a change.

## Reporting a problem

For ordinary problems, use the [bug-report template](https://github.com/trssharp/classicspeech-nvda/issues/new?template=bug_report.md). Please include:

1. NVDA version and Windows version;
2. active synthesizer and voice/variant;
3. active ClassicSpeech verbosity profile and Voice Profile category, when relevant;
4. exact steps to reproduce;
5. expected versus actual speech;
6. a relevant NVDA log excerpt with personal data removed.

Do not include passwords, API keys, access tokens, private account data, or unredacted sensitive logs in an issue. See [support guidelines](SUPPORT.md) for support boundaries and [private vulnerability reporting instructions](SECURITY.md) for security reporting.

## Development and verification

The global plugin uses `_speech_core` and a separate Microsoft Edge app module. With the [development prerequisites](docs/DEVELOPMENT-WORKFLOW.md) in place, run `python scripts/verify.py` from the repository root to compile the source and run each harness in a separate process.

GitHub Actions verifies and packages pull requests, pushes to `main` and manual verification runs. A separate workflow verifies pushes to `dev`. Neither publishes releases or proves live NVDA speech behavior.

See the [development workflow](docs/DEVELOPMENT-WORKFLOW.md), [current status](docs/ROADMAP-STATUS.md), and [versioning guide](docs/VERSIONING.md).

## License

ClassicSpeech is licensed under the **GNU General Public License, version 2 or later** (`GPL-2.0-or-later`). See the [GPL license](LICENSE) and [attribution notice](NOTICE).