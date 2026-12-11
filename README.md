# GrokBot

Talk to your Grok Bots from a Pebble 2 Duo. Dictation goes to the Grok Bot plugin, the reply opens on the watch, and Up and Down move between bots.

GrokBot is a flint watch app based on [Bucky](https://github.com/blacklava2002/Bucky) by Blacklava2002. It is not on the Pebble app store. Sideload the `.pbw` from the releases.

## Features

- Select starts dictation. The words go to the selected Grok Bot, and the reply scrolls on the watch.
- Up and Down cycle bots. A long Select opens the list. A long Select on a row opens that bot's history.
- Each bot is drawn from an [open-bot-avatar](https://github.com/DominikScholz/open-bot-avatar) silhouette. While you wait, the sprite wiggles. At rest it bobs and blinks for a few seconds, then stops. Motion stays off under 20% battery unless the watch is charging.
- Favorites, hidden bots, and which bot opens first are in the phone settings.
- Timers, alarms, weather, messages, and the other Bucky commands still work.

![Idle bob](docs/grokbot-idle.gif)

![Bot list](docs/grokbot-bots.png)

![History](docs/grokbot-history.png)

## Install

You need the Pebble mobile app, a Pebble 2 Duo (flint), and the Grok Bot plugin from Core Devices, signed in.

1. Download `grokbot.pbw` from the [releases](https://github.com/chilledtonic/grokbot-pebble/releases).
2. Open the file in the Pebble app. On Android, tap it. On iPhone, open it from Files, Mail, or AirDrop.
3. It installs on the connected watch. The same app id updates an older sideload in place.

Do not uninstall Grok Bot to install this app. They are different packages. Leave the store plugin installed.

## Requirements

The watch app does not talk to Grok itself. It calls the Grok Bot plugin that Core Devices ships in the Pebble app.

Shapes, colours, a transcript of both sides, unread counts, and replies longer than the plugin's text need fields that the store plugin does not publish yet. Those fields are proposed upstream in [coredevices/pebble-apps](https://github.com/coredevices/pebble-apps) from `chilledtonic:grok-bot-avatar-fields` (pull request pending). History of both sides, unread, and full-length replies need further plugin support that is not upstream yet.

Without those fields the app keeps working:

- A bot with no shape is drawn as a blob.
- History is the plugin's text, split into bot lines, with no timestamps.
- There is no unread dot.
- A normal reply still opens. Nothing in that path should crash.

## Limits

A reply that arrives after you leave the app is checked once. Sending schedules a wakeup about 45 seconds later. That launch asks the phone, buzzes, and opens the reply if a new one is there. The plugin does not run in the background, so there is no continuous watch. The check does nothing when the Pebble app is not connected, when timers already hold every wakeup, or when the reply shows up at some other time. A send that times out is not sent again, because it may already have arrived.

## Credits and licenses

GrokBot's own code is MIT, Copyright 2026 Alex Spezowka / Lagomor.ph Labs.

Bucky is MIT, Copyright 2026 Blacklava2002. The alarm manager and some icons are from Bobby, Apache 2.0, Copyright 2025 Google LLC. The silhouettes are derived from open-bot-avatar, MIT, Copyright 2026 Dominik Scholz. See [NOTICE](NOTICE) and [LICENSE](LICENSE).
