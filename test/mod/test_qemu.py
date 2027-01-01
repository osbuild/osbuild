#
# Tests for the `osbuild.qemu` module
#

from pathlib import Path

import pytest

from osbuild import qemu
from osbuild.testutil import mock_command


def test_export_emulator(tmp_path):
    """The program that really runs is copied, with a rule for the architecture of the tree"""
    # Without a real chroot the "emulator" is bash itself
    with mock_command("chroot", 'shift; exec "$@"'):
        qemu.export_emulator("/", tmp_path)

    bash = Path("/usr/bin/bash").read_bytes()
    assert (tmp_path / "emulator").read_bytes() == bash
    assert (tmp_path / "binfmt").read_text() == \
        f":emulator:M:18:\\x{bash[18]:02x}\\x{bash[19]:02x}::/run/osbuildvm/emulator/emulator:F"


def test_export_emulator_missing(tmp_path):
    """There is a clear error if the programs in the tree can't run"""
    with pytest.raises(RuntimeError, match="is an emulator registered"):
        qemu.export_emulator(str(tmp_path), tmp_path)
