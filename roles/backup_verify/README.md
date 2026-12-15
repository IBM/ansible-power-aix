# Ansible Role: backup_verify
The [IBM Power Systems AIX](../../README.md) collection provides an [Ansible role](https://docs.ansible.com/ansible/latest/user_guide/playbooks_reuse_roles.html), referred to as `backup_verify`, which verifies the integrity of `mksysb` and `savevg` backup images and writes a report that can be used for alerting.

The role is read-only. It does not create, modify, restore or remove any backup image. The `lsmksysb` and `listvgbackup` commands are run without `-r`, so they only list.

## What it checks

For each image listed in `backup_verify_images` the role runs the following checks and records every failure it finds. A failed check does not stop the remaining checks or the remaining images.

| Check | How | Applies to |
|---|---|---|
| Image exists | `stat` | files and devices |
| Image age | `stat` modification time compared with the time of the target node | regular files |
| Minimum size | `stat` | regular files |
| Image header is readable | `lsmksysb -l -f` (mksysb) or `listvgbackup -s -l -f` (savevg) | files and devices |
| Image content is readable | `lsmksysb -f` (mksysb) or `listvgbackup -s -f` (savevg), which list the files in the backup, output discarded | files and devices |
| Checksum | `csum -h <algorithm>` compared with the expected checksum | regular files, only when `checksum` is set for the image. A `checksum` set for a device is reported as a failure because it cannot be verified |

The content check reads the whole image and can take a long time on large images. It is only run when the header check succeeds and can be disabled with `backup_verify_deep_check: false`.

Restoring an image is not part of this role.

## Requirements

- AIX with the `lsmksysb`, `listvgbackup` and `csum` commands. These are part of the base operating system.
- A privileged user that can read the backup images, for example `become: true`.
- The Ansible controller must be able to write to `backup_verify_report_dir`, because the report is written there.

## Role Variables

Available variables are listed below, along with if they are required, type and default values:

    backup_verify_images (required, list, [])

Specifies the backup images to verify. Each entry is a dictionary with the following keys.

-- backup_verify_images keys

| Key | Required | Description |
|---|---|---|
| `name` | True | Label used in the report. |
| `type` | True | `mksysb` or `savevg`. |
| `location` | True | Full path of the image file or the device, for example `/backups/rootvg.mksysb` or `/dev/rmt0`. |
| `max_age_days` | False | Overrides `backup_verify_max_age_days` for this image. |
| `min_size_mb` | False | Overrides `backup_verify_min_size_mb` for this image. |
| `checksum` | False | Expected checksum recorded when the backup was created. An empty value skips the checksum check. |
| `checksum_algorithm` | False | Overrides `backup_verify_checksum_algorithm` for this image. |

The age and size checks apply to regular files only and are skipped for devices. A symbolic link to a regular file is followed.

    backup_verify_max_age_days (optional, int, 7)

Specifies the maximum accepted age of an image file in days. Must be 1 or greater.

    backup_verify_min_size_mb (optional, int, 1)

Specifies the minimum accepted size of an image file in MB. Must be 0 or greater.

    backup_verify_deep_check (optional, bool, true)

Specifies to read the complete image. When false only the image header is read.

    backup_verify_checksum_algorithm (optional, str, SHA1)

Specifies the algorithm used by `csum` when an image defines a `checksum`.

-- backup_verify_checksum_algorithm choices
- MD5
- SHA1

The value is not case sensitive, the role converts it to upper case because `csum` requires it. The comparison with the expected checksum is not case sensitive either. These are the algorithms documented for the `csum` command of AIX 7.2.

    backup_verify_report_dir (optional, path, /tmp/backup_verify_reports)

Specifies the directory on the Ansible controller where the report is written. The directory is created when it does not exist.

    backup_verify_fail_on_error (optional, bool, false)

Specifies to fail the play when at least one image failed verification. The report is always written before the play fails. With the default value the play succeeds and the report is used for alerting.

## Report

The report of each host is written on the controller as `<backup_verify_report_dir>/<inventory_hostname>.json`. It is also available during the play in the `backup_verify_report` fact. The images that failed are printed in the play output.

    {
        "host": "aixlpar1",
        "generated": "2026-11-28T09:30:00.000000+00:00",
        "overall_status": "FAILED",
        "total": 2,
        "passed": 1,
        "failed": 1,
        "images": [
            {
                "name": "rootvg_mksysb",
                "type": "mksysb",
                "location": "/backups/rootvg.mksysb",
                "status": "PASSED",
                "size_mb": 5120.3,
                "checksum": "",
                "failures": []
            },
            {
                "name": "datavg_savevg",
                "type": "savevg",
                "location": "/backups/datavg.savevg",
                "status": "FAILED",
                "size_mb": 812.0,
                "checksum": "9f86d081884c7d65...",
                "failures": [
                    "checksum mismatch: expected 2c26b46b68ffc68f..., found 9f86d081884c7d65..."
                ]
            }
        ]
    }

`size_mb` is empty for devices and for images that were not found. `checksum` is empty when no checksum was requested or could not be computed.

## Dependencies

None.

## Example Playbook

    - hosts: aix_hosts
      gather_facts: false
      become: true
      vars:
        backup_verify_images:
          - name: rootvg_mksysb
            type: mksysb
            location: /backups/rootvg.mksysb
          - name: datavg_savevg
            type: savevg
            location: /backups/datavg.savevg
            checksum: a94a8fe5ccb19ba61c4c0873d391e987982fbbd3
          - name: rootvg_tape
            type: mksysb
            location: /dev/rmt0
        backup_verify_max_age_days: 7
      roles:
        - ibm.power_aix.backup_verify

To use the result in an alerting pipeline, read the JSON files in the report directory, or set `backup_verify_fail_on_error: true` so the job fails when an image is not valid.

**NOTES**:
- A checksum can only be verified when the expected value was recorded at backup time, for example with `csum -h SHA1 <image>`. The role does not record checksums.
- The checks prove that an image is present, current and readable. They do not prove that it can be restored. Only a restore test proves that.
- The AIX commands and flags used by the checks are defined in `vars/main.yml` and can be adjusted there. They follow the AIX 7.2 documentation of `lsmksysb`, `listvgbackup` and `csum`.
- The content check relies on the return code of `lsmksysb` and `listvgbackup`. The AIX documentation does not list their exit values.

## Copyright
© Copyright IBM Corporation 2026
