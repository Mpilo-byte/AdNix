# AdNix: Open-Source Ad and Tracker Blocker

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/Code-MIT-blue?style=flat-square" alt="Code license: MIT"></a>
  <a href="extension/rules/LICENSE.md"><img src="https://img.shields.io/badge/Block%20lists-CC%20BY--SA%203.0-blue?style=flat-square" alt="Block list license: CC BY-SA 3.0"></a>
  <a href="extension/manifest.json"><img src="https://img.shields.io/badge/Version-0.1.0-blue?style=flat-square" alt="Version 0.1.0"></a>
  <img src="https://img.shields.io/badge/Manifest-V3-blue?style=flat-square" alt="Manifest V3">
  <a href="#browser-support"><img src="https://img.shields.io/badge/Tested%20on-Chromium%20browsers-brightgreen?style=flat-square" alt="Tested on Microsoft Edge"></a>
  <a href="#development-progress"><img src="https://img.shields.io/badge/Status-Beta-orange?style=flat-square" alt="Status: beta"></a>
</p>

<p align="center">
  <img src="extension/icons/adnix-128.png" alt="AdNix logo" width="128" height=128>
</p>

AdNix is a browser extension that blocks ads and trackers and hides ad elements on web pages.

## Features

* Block ad requests using about 56,000 filters from EasyList
* Block tracker requests using about 57,000 filters from EasyPrivacy
* Hide common ad elements with 20 CSS selectors
* Turn blocking on and off from the popup
* Allow ads on individual sites
* Count blocked requests on the current page and in total
* Keep your data local: no analytics, and nothing is sent anywhere
* Plain JavaScript with no build step
* Open source (see [License](#license))

## Browser support

| Browser | Status |
| --- | --- |
| Microsoft Edge | Tested and working |
| Google Chrome, Brave, Opera | Tested and working |
| Mozilla Firefox | Not supported (earlier builds were tested on it, but support was removed) |
| Safari and mobile browsers | Not supported |

## Installation (Microsoft Edge)

AdNix isn't in any browser store yet, so you load it manually.

1. Download the code. On GitHub, click **Code** > **Download ZIP** and extract it, or run:

   ```
   git clone https://github.com/Mpilo-byte/AdNix.git
   ```

2. Open `edge://extensions`.
3. Turn on **Developer mode**.
4. Click **Load unpacked** and select the `extension` folder (the one containing `manifest.json`).
5. Open the Extensions menu in the toolbar and show AdNix in the toolbar.

Keep the folder where it is, because Edge loads the extension from it. To update, get the new code (for a clone, run `git pull`), then click **Reload** on `edge://extensions`.

## Usage

Click the AdNix icon to open the popup.

* **On/Off switch:** turns blocking on or off on all sites.
* **Allow ads on this site / Block ads on this site:** adds the current site to your allowlist, or removes it. Allowing a site also allows its trackers.
* **Counters:** show requests blocked on this page and in total. Hidden page elements aren't counted.

The current tab reloads after you change a setting. On browser pages such as `edge://extensions`, the popup shows "Not available on this page."

### Check that it's working

1. Open `https://example.com`.
2. Press `F12` (or `Ctrl+Shift+I`) and select **Console**.
3. Run `fetch("https://g.doubleclick.net/test")`.

The request should fail with `ERR_BLOCKED_BY_CLIENT`.

## Current limitations

* YouTube video ads are not handled.
* The block lists are bundled and don't update automatically.
* Only a small set of ad elements is hidden, so some ads or empty spaces can remain.
* The blocked counters only work when the extension is loaded unpacked.

## Development progress

| Phase | What it covers | Status |
| --- | --- | --- |
| 1. Foundation | Manifest V3 extension and background service worker | Done |
| 2. Network blocking | Ad and tracker rulesets using `declarativeNetRequest` | Done |
| 3. Cosmetic filtering | Hiding ad elements on pages | Done |
| 4. Popup UI | On/off switch, per-site allowlist and blocked counters | Done |
| 5. Blocklist management | Managing and updating the block lists | Done |
| 6. Testing and packaging | Wider testing and preparing a release | Done |

## Enhancements/Bugs

Please use the [GitHub issue tracker](https://github.com/Mpilo-byte/AdNix/issues) to report problems or suggest new features.

## Contributing

Contributions to AdNix are welcome! Whether it's bug reports, improvement suggestions, or code submissions, your input makes AdNix better.

Before contributing, please read our [_Contribution Guidelines_](CONTRIBUTING.md) to understand how to get involved.

## License

AdNix's code is released under the [MIT License](LICENSE).

The rule files in `extension/rules/` are adapted from [EasyList and EasyPrivacy](https://easylist.to/) and are used under [CC BY-SA 3.0](extension/rules/LICENSE.md), not MIT.
