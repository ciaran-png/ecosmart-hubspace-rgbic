# tools/

Small scripts used for the findings in `../docs/`. They need Python 3.11+ and `aioafero` (cloud tools) or
`pyserial` (serial tools). Nothing here stores a password: `afero_session.py login` asks for it once and keeps
only a session token in `~/.config/afero/session.json` (mode 600); `forget` deletes it.

| Script | Use |
|---|---|
| `afero_dump.py` | Sign in, save how the cloud describes your devices, and record the live push channel while you change things in the Hubspace app. Read-only unless started with `--control` |
| `afero_decode.py` | Offline decoder for a capture: raw attribute numbers and bytes, with the per-segment slot parsed |
| `afero_session.py` | `login` / `forget` a saved session for the other scripts |
| `afero_cmd.py` | Send one allow-listed light command through a running `afero_dump.py --control` |
| `flag_probe.py` | The experiment that tied Trail and Remix to `sequenceFlags` (doc 03) |
| `live_test.py` | End-to-end check of the library patch on a real strip; restores every value it touches |
| `uart_listen.py` | Listen-only serial capture through a USB serial adapter (the boot text in doc 01) |
| `uart_scan.py` | Listen-only baud scan of an unknown serial line |
| `uart_stim.py` | Nudges brightness from the cloud so the two chips talk while you listen |
| `uart_detect.py` | Listen-only: says the moment a probed spot starts carrying serial data |
| `uart_live_meter.py` | Listen-only on-screen meter (once a second: quiet, touch noise or LIVE) for probing by hand; can save every byte |
| `color_probe.py` | Sets solid red, green, blue and one odd colour through the cloud, then restores; used to pin the pixel record layout |
| `link_decode.py` | Decodes a capture of the radio-to-LED-chip link into per-segment colours (doc 01 section 9) |

A capture folder holds private data (home coordinates, network name, radio addresses, device ids). Keep it out
of anything you share. See `../docs/02-CLOUD-ATTRIBUTES.md` section 5.
