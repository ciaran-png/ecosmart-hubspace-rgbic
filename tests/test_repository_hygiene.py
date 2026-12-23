"""The audit settings of this repository catch a leak that is built at run time.

test_privacy_audit.py tests the shared checks with neutral settings. This file
tests the settings of this repository: the Hubspace patterns, the advertisement
rule and the exemptions. It also checks that the example secrets file matches
the ESPHome config.

Runs under pytest and under "python -m unittest". Text that the audit rejects
is put together at run time, so this file stays clean.
"""

import contextlib
import importlib.util
import io
import pathlib
import re
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIT_PATH = ROOT / "scripts" / "audit_no_secrets.py"
CLEAN_DOCUMENT = ROOT / "docs" / "04-LOCAL-CONTROL-PATHS.md"
PATCH_NAME = "library/color-sequence-v2.patch"

EXIT_CLEAN = 0
EXIT_FINDINGS = 1

# Made at run time: six bytes that are in no placeholder range, and identifiers
# built from them.
OTHER_BYTES = [f"{value:02x}" for value in range(0x5A, 0x60)]
OTHER_ADDRESS = "".join(OTHER_BYTES)
OTHER_DEVICE_ID = "0a1b" + OTHER_ADDRESS
UUID_GROUPS = ["1b2c3d4e", "5f60", "4a7b", "8c9d", OTHER_ADDRESS]
OTHER_UUID = "-".join(UUID_GROUPS)
SETUP_GROUPS = ["0A1B", "2C3D", "4E5F", "6A7B", "8C9D", "0E1F"]
SETUP_CODE = "-".join(SETUP_GROUPS)
MADE_UP_DEVICE_ID = "0123456789abcdef"

SPEC = importlib.util.spec_from_file_location("audit_no_secrets", AUDIT_PATH)
assert SPEC is not None
assert SPEC.loader is not None
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def spaced(digits: str, separator: str = " ") -> str:
    """Return bare hex digits as separate bytes."""
    pairs = [digits[index : index + 2] for index in range(0, len(digits), 2)]
    return separator.join(pairs)


def advertisement(address: str) -> str:
    """Return the boot-time advertisement of doc 04 with the given address in it."""
    return "ff" + "d202" + "03" + "0a1b" + address + "01000000"


def run_cli(*arguments: str) -> tuple[int, str, str]:
    """Run the audit's command line in this process: (status, output, errors)."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        status = audit.main(list(arguments))
    return status, output.getvalue(), errors.getvalue()


def labels(issues: list[str]) -> str:
    """Return findings as one string, for readable assertion messages."""
    return "\n".join(issues) or "(no findings)"


# One leak of each kind this repository guards against: (finding, line).
LEAKS: list[tuple[str, str]] = [
    ("Hardware address (MAC)", "radio " + spaced(OTHER_ADDRESS, ":")),
    ("Hardware MAC address (12 bare hex)", "radio " + OTHER_ADDRESS),
    (
        "Hardware address inside an Afero advertisement",
        "advert " + spaced(advertisement(OTHER_ADDRESS)),
    ),
    (
        "Hardware address inside an Afero advertisement",
        "advert " + advertisement(OTHER_ADDRESS).upper(),
    ),
    ("Afero device id (16 bare hex)", '"device_id": "' + OTHER_DEVICE_ID + '"'),
    ("Hubspace setup code", "setup code " + SETUP_CODE),
    ("Hubspace setup code", "setup code " + SETUP_CODE.replace("-", " ")),
    (
        "geo-coordinates value",
        '"geo-coordinates": {"latitude": "40.' + '7128", "longitude": "-74.' + '0060"}',
    ),
    ("Latitude/longitude pair", "at 40." + "712800, -74." + "006000"),
    ("Device identifier (UUID)", "peripheral " + OTHER_UUID),
    ("Private LAN or CGNAT IPv4 address", "strip at 192." + "168.4.20"),
    ("Private LAN or CGNAT IPv4 address", "node 100." + "100.20.30"),
    ("Local mDNS or Tailscale hostname", "http://homeassistant" + ".local:8123"),
    ("Local user home path", "saved to /" + "Users/someone/afero-capture"),
    ("Home-relative path", "cd ~" + "/bench-notes"),
]


class LeakTest(unittest.TestCase):
    """A leak that is built at run time fails the audit of this repository."""

    def setUp(self) -> None:
        """Start from a copy of a document of this repository that is clean."""
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.tree = pathlib.Path(folder).resolve() / "tree"
        (self.tree / "docs").mkdir(parents=True)
        self.document = self.tree / "docs" / CLEAN_DOCUMENT.name
        self.clean_text = CLEAN_DOCUMENT.read_text(encoding="utf-8")
        self.document.write_text(self.clean_text, encoding="utf-8")

    def test_clean_copy_passes(self) -> None:
        """The copied document passes, so each failure below comes from the leak."""
        status, output, errors = run_cli("--root", str(self.tree))
        assert status == EXIT_CLEAN, errors
        assert output.startswith("AUDIT PASSED: 1 files"), output

    def test_each_kind_of_leak_fails_the_audit(self) -> None:
        """One leaked line in a document gives exit status 1 and names its line."""
        line_number = len(self.clean_text.splitlines()) + 1
        for label, line in LEAKS:
            with self.subTest(label=label, line=line[:10]):
                self.document.write_text(
                    self.clean_text + line + "\n", encoding="utf-8"
                )
                status, output, errors = run_cli("--root", str(self.tree))
                assert status == EXIT_FINDINGS, output
                wanted = f"docs/{CLEAN_DOCUMENT.name}:{line_number}: {label}"
                assert wanted in errors, errors

    def test_private_value_is_found_in_other_notations_and_not_printed(self) -> None:
        """An address from the values file is found bare and inside an advertisement."""
        values = self.tree.parent / "values.txt"
        values.write_text(spaced(OTHER_ADDRESS, ":").upper() + "\n", encoding="utf-8")
        arguments = ("--root", str(self.tree), "--private-values", str(values))
        for line in (OTHER_ADDRESS, spaced(advertisement(OTHER_ADDRESS))):
            with self.subTest(line=line[:6]):
                self.document.write_text(
                    self.clean_text + line + "\n", encoding="utf-8"
                )
                status, _, errors = run_cli(*arguments)
                assert status == EXIT_FINDINGS
                assert "matched one of your private values" in errors, errors
                shown = errors.lower().replace(":", "").replace(" ", "")
                assert OTHER_ADDRESS not in shown, errors

    def test_secrets_file_and_build_output_are_refused(self) -> None:
        """A real secrets file or an ESPHome build folder may not be in the tree."""
        esphome = self.tree / "esphome"
        (esphome / ".esphome" / "build").mkdir(parents=True)
        (esphome / ".esphome" / "build" / "main.cpp").write_text(
            "x\n", encoding="utf-8"
        )
        (esphome / "secrets.yaml").write_text("wifi_ssid: x\n", encoding="utf-8")
        (esphome / audit.SECRETS_EXAMPLE_NAME).write_text("a: b\n", encoding="utf-8")
        _, failures = audit.audit_tree(self.tree)
        assert sorted(failures) == [
            ".esphome/: forbidden folder (build output)",
            "esphome/secrets.yaml: forbidden file name containing 'secret'",
        ], labels(failures)


class SettingsTest(unittest.TestCase):
    """What this repository's settings accept."""

    def test_documented_values_pass(self) -> None:
        """The made-up device id, placeholders and the tools' own folders are fine."""
        lines = [
            '"device_id": "' + MADE_UP_DEVICE_ID + '"',
            "advert " + spaced(advertisement("aabbcc" + "001122")),
            "advert " + spaced("ffd20203" + MADE_UP_DEVICE_ID + "01000000"),
            "service " + next(iter(audit.ALLOWED_UUIDS)),
            "capture folder ~/afero-capture/20261208-101500/",
            "session token in ~/.config/afero/session.json",
            "~/afero-tools/bin/python ~/afero-tools/afero_dump.py --match strip",
            "working tree in ~/Projects/aioafero (branch feat/color-sequence-v2)",
            "AF 01 00 78 00 00 ff 00 00 00 00 and the reply AF 02 00 00 00 AD",
            "ESPHome 2026.10.0 on an ESP32, 115200 baud, 39 frames/s, 25 ms",
        ]
        for line in lines:
            with self.subTest(line=line[:24]):
                assert audit.scan_text(line) == [], labels(audit.scan_text(line))

    def test_uuid_exemption_covers_the_library_patch_only(self) -> None:
        """The anonymised dump may hold UUIDs; every other check still applies to it."""
        assert {PATCH_NAME} == audit.UUID_EXEMPT_FILES
        assert (ROOT / PATCH_NAME).is_file()
        line = OTHER_UUID + " at " + spaced(OTHER_ADDRESS, ":") + "\n"
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder).resolve()
            (root / "library").mkdir()
            (root / PATCH_NAME).write_text(line, encoding="utf-8")
            (root / "notes.md").write_text(line, encoding="utf-8")
            _, failures = audit.audit_tree(root)
        found = labels(failures)
        assert PATCH_NAME + ":1: Hardware address (MAC)" in found, found
        assert PATCH_NAME + ":1: Device identifier" not in found, found
        assert "notes.md:1: Device identifier (UUID)" in found, found

    def test_demo_media_is_checked(self) -> None:
        """The demo GIF and video are of the two extra media types the audit checks."""
        audited = {path.suffix.lower() for path in audit.iter_files(ROOT / "media")}
        assert audited == {".gif", ".mp4"}, audited
        assert audited == audit.EXTRA_MEDIA_SUFFIXES
        for path in audit.iter_files(ROOT / "media"):
            assert audit.audit_file(path, ROOT) == [], path.name


class EsphomeFilesTest(unittest.TestCase):
    """The example secrets file matches the ESPHome config."""

    CONFIG = ROOT / "esphome" / "ecosmart-rgbic-takeover.yaml"
    EXAMPLE = ROOT / "esphome" / audit.SECRETS_EXAMPLE_NAME

    def test_example_names_every_secret_of_the_config(self) -> None:
        """Each !secret of the config has a placeholder, and nothing else is listed."""
        config = self.CONFIG.read_text(encoding="utf-8")
        example = self.EXAMPLE.read_text(encoding="utf-8")
        wanted = set(re.findall(r"!secret\s+([A-Za-z0-9_]+)", config))
        listed = set(re.findall(r"^([A-Za-z0-9_]+):", example, flags=re.MULTILINE))
        assert wanted, "the config uses no !secret"
        assert listed == wanted

    def test_real_secrets_file_is_ignored_by_git(self) -> None:
        """secrets.yaml and the ESPHome build folder are in .gitignore."""
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        assert "*secret*" in ignored
        assert "!esphome/" + audit.SECRETS_EXAMPLE_NAME in ignored
        assert ".esphome/" in ignored


if __name__ == "__main__":
    unittest.main()
