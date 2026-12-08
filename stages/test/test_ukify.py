from unittest.mock import patch

import pytest

STAGE_NAME = "org.osbuild.ukify"

OPTIONS = {
    "filename": "/EFI/Linux/test.efi",
    "linux": "input://kernel/usr/lib/modules/test/vmlinuz",
    "stub": "input://kernel/usr/lib/systemd/boot/efi/linuxaa64.efi.stub",
    "os_release": "input://os/usr/lib/os-release",
}


@pytest.mark.parametrize("overrides, error_paths", [
    ({}, []),
    ({"initrd": ["input://early/microcode", "input://initramfs/initrd.img"]}, []),
    ({"initrd": []}, [".options.initrd"]),
    ({"linux": "tree:///boot/vmlinuz"}, [".options.linux"]),
    ({"stub": "input://kernel/"}, [".options.stub"]),
    ({"os_release": "/usr/lib/os-release"}, [".options.os_release"]),
])
def test_ukify_schema(stage_schema, overrides, error_paths):
    result = stage_schema.validate({"type": STAGE_NAME, "options": {**OPTIONS, **overrides}})
    assert [error.id for error in result] == error_paths, result.as_dict()


@pytest.mark.parametrize("with_optional", [False, True])
def test_ukify_command(tmp_path, stage_module, with_optional):
    options = OPTIONS.copy()
    expected = [
        "ukify", "build", "--config=/dev/null",
        f"--linux={tmp_path}/kernel/usr/lib/modules/test/vmlinuz",
        f"--stub={tmp_path}/kernel/usr/lib/systemd/boot/efi/linuxaa64.efi.stub",
        f"--os-release=@{tmp_path}/os/usr/lib/os-release",
        f"--output={tmp_path}/tree/EFI/Linux/test.efi",
    ]
    if with_optional:
        options.update(
            initrd=["input://early/microcode", "input://initramfs/initrd.img"],
            cmdline="root=UUID=test console=ttyS0",
            uname="test",
        )
        expected.extend([
            f"--initrd={tmp_path}/early/microcode",
            f"--initrd={tmp_path}/initramfs/initrd.img",
            "--uname=test",
            "--cmdline=root=UUID=test console=ttyS0",
        ])
    args = {
        "tree": tmp_path / "tree",
        "inputs": {name: {"path": tmp_path / name} for name in ("initramfs", "kernel", "os", "early")},
        "options": options,
    }
    with patch.object(stage_module.subprocess, "run") as run:
        assert stage_module.main(args) == 0
    run.assert_called_once_with(expected, check=True)
