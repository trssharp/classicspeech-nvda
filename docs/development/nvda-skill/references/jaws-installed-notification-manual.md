# Installed JAWS notification manual

On Tim's machine the JAWS 2026 manual is C:/ProgramData/Freedom Scientific/JAWS/2026/Locale/enu/Help/JFW.chm (not Program Files). Extract read-only source to a temp folder using C:/Program Files/7-Zip/7z.exe x <chm> -o<temp> -y -bso0. hh.exe -decompile may exit zero without extracting files; verify output and use 7-Zip. Topic: customizing_jaws_for_windows/Notification_History/Notification_History.htm. Do not read user Notifications.json or change JAWS settings merely to inspect the manual.

Verified topic behaviors: history last 24 hours while JAWS running; Enter full text/app/time; layered latest-notification shortcut; separate toast mute lasts until toggle or JAWS restart and still retains history, does not cover UIA apps like Teams. Rules: Contains/Begins with/Ends with/Matches pattern; optional app restriction (clearing makes global); Mute/Shorten/Play Sound/Speak full; separate braille nothing/full flash/shortened flash; separate history exclusion; capture groups and Preview results; named rules with F2 rename/Delete; reordering Ctrl+Shift+Up/Down; FIRST MATCH WINS; per-rule enable/disable plus global Enable Rules switch. These are behavioral inspiration, not code to copy.

Doug Lee https://dlee.org/jam/ was directly accessible. Freedom Scientific web pages returned 403 in urllib; installed manual avoids depending on search snippets.
