# CarScreenPro protocol table

`aa_protocol.json` lists the Android Auto message ids that the CarScreenPro app uses.
The app looks for a newer version once a day. Offline, it uses the last one it downloaded or the
one it shipped with.

- **Published at** <https://jica98.github.io/carscreenpro-protocol/aa_protocol.json>, with a signature next to it
- **Checks:** `check_table.py` runs on every change. A table that is broken, unsigned, or lacks an id that installed apps need is not published.
- **Signature:** ECDSA P-256 over the exact file, by the key in `public_key.pem`. The app refuses anything else.
- **Updates:** a daily job compares the date of the latest Android Auto release with the date the table was last checked, and opens an issue when it may be old.

This project is not affiliated with Google. Android Auto is a trademark of Google LLC.
