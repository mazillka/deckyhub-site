# Third-party notices

The DeckyHub website is licensed under GPL-3.0-or-later ([LICENSE.md](LICENSE.md)). That license covers the site's own code only: the components below keep their own licenses and copyright notices.

## Served by deckyhub.com

| Component | Use and terms |
| --- | --- |
| [jsQR](https://github.com/cozmo/jsQR) | Reads the pairing QR code with the camera in Remote Install. Loaded only when you scan, from [`docs/vendor/jsqr.js`](docs/vendor/jsqr.js). Apache-2.0: the full text is next to it in [`docs/vendor/jsqr.LICENSE`](docs/vendor/jsqr.LICENSE), and the site publishes both files. |

## Not served

`qrcode-generator`, `playwright` and `axe-core` in `package.json` are used by tests and checks only; nothing from them reaches the site.

When you add a library that the site serves, list it here in the same pull request.
