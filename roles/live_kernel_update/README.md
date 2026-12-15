# Ansible Role: live_kernel_update
The [IBM Power Systems AIX](../../README.md) collection provides an 
[Ansible role](https://docs.ansible.com/ansible/latest/user_guide/playbooks_reuse_roles.html), 
referred to as `live_kernel_update`, which assists in automating live kernel update 
on AIX systems running version 7.2 or higher, managed by HMC or PowerVC.

For guides and reference, see the [Docs Site](https://ibm.github.io/ansible-power-aix/roles.html).

## Requirements

Minimum AIX version supported is 7.2.

## Role Variables


Available variables are listed below, along with default values:

<table>
    <thead>
        <tr>
            <th colspan="6"> Role Variables </th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td><b> Variable </b></td>
            <td><b> Options </b></td>
            <td><b> Required </b></td>
            <td><b> Default </b></td>
            <td><b> Choices </b></td>
            <td><b> Comments </b></td>
        </tr>
        <tr>
            <td><b> live_kernel_update_hmc_name </b></td>
            <td>  </td>
            <td> false </td>
            <td> empty string </td>
            <td>  </td>
            <td> 
                Specifies HMC hostname in case the operation is
                not running in preview mode.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_hmc_password </b></td>
            <td>  </td>
            <td> false </td>
            <td> empty string </td>
            <td>  </td>
            <td>
                Specifies the HMC password for authentication purpose.
                For security purposes, it is highly recommended to store this
                sensitive information in an encrypted secret vault file.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_managed_by </b></td>
            <td>  </td>
            <td> false </td>
            <td> hmc </td>
            <td> hmc, powervc </td>
            <td>
                Management type of the LPAR. <code>hmc</code> authenticates with
                the HMC and runs <code>geninstall -k</code>. <code>powervc</code>
                runs the <code>ibm.power_aix.lku</code> module.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_pvc_name </b></td>
            <td>  </td>
            <td> false </td>
            <td> empty string </td>
            <td>  </td>
            <td>
                PowerVC host name. Required with <code>powervc</code> when not
                running in preview mode.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_pvc_user </b></td>
            <td>  </td>
            <td> false </td>
            <td> empty string </td>
            <td>  </td>
            <td>
                PowerVC user. Required with <code>powervc</code> when not
                running in preview mode.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_pvc_password </b></td>
            <td>  </td>
            <td> false </td>
            <td> empty string </td>
            <td>  </td>
            <td>
                PowerVC password. Required with <code>powervc</code> when not
                running in preview mode. Store it in an encrypted vault file.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_pvc_project </b></td>
            <td>  </td>
            <td> false </td>
            <td> empty string </td>
            <td>  </td>
            <td>
                PowerVC project. If not specified the default project is used.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_preview_mode </b></td>
            <td>  </td>
            <td> false </td>
            <td> true </td>
            <td>  </td>
            <td> 
                If true, the LKU operation will only run in preview mode
                and no fixes will be applied. It is highly recommended that
                user should first run this operation in preview mode.
            </td>
        </tr>
        <tr>
            <td> <b> live_kernel_update_directory </b> </td>
            <td> </td>
            <td> false </td>
            <td> empty string </td>
            <td> </td>
            <td> 
                Specifies the source directory of the fixes.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_file_name  </b></td>
            <td>  </td>
            <td> false </td>
            <td> all </td>
            <td>  </td>
            <td> 
                Specifies the space separated name of the fixes in the provided
                directory. If not specified, all the fix sources would be applied.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_lvupdate_data </b></td>
            <td>  </td>
            <td> false </td>
            <td> {} </td>
            <td>  </td>
            <td>
                Dictionary describing the content of lvupdate.data, keyed by
                stanza (general, disks, hmc, pvc, trace, llvupdate). Each stanza
                is a dictionary of attributes. When set, the role validates the
                content and writes the file before running LKU. When empty, the
                file is not modified and must already exist. See the
                lvupdate.data section below.
            </td>
        </tr>
        <tr>
            <td><b> live_kernel_update_lvupdate_data_path </b></td>
            <td>  </td>
            <td> false </td>
            <td> /var/adm/ras/liveupdate/lvupdate.data </td>
            <td>  </td>
            <td>
                Location of the lvupdate.data file to create and check.
            </td>
        </tr>
    </tbody>
</table>

**NOTES**:
- AIX version should should be 7.2 or higher.
- With `live_kernel_update_managed_by: powervc` the role runs the `ibm.power_aix.lku` module and the `ibm.power_aix` collection must be available.
- /var/adm/ras/liveupdate/lvupdate.data must exist before LKU runs. Either create it beforehand or describe it with
  `live_kernel_update_lvupdate_data` and the role writes it.
- An existing lvupdate.data is backed up before it is replaced.
- Refer [LKU documentation](https://www.ibm.com/docs/sr/aix/7.2?topic=updates-live-update) for additional information
related to live kernel update using HMC.

## lvupdate.data

`live_kernel_update_lvupdate_data` maps to the stanzas described in
[Configuring resources for Live Update](https://www.ibm.com/docs/en/aix/7.3.0?topic=planning-configuring-resources-live-update).
Only stanzas and attributes that are set are written. Lists become comma separated values and booleans become `yes`/`no`.
Unknown stanzas or attributes, invalid yes/no values, mixing `pvc` with `hmc`/`disks`, and `force_migration` without `destination` fail validation.

| Stanza | Attributes | Used for |
|---|---|---|
| `general` | `kext_check`, `cpu_reduction`, `ipsec_auto_migrate`, `disable_wallmsg`, `audit_stream_check`, `disable_ras_artex`, `do_disk_open`, `ai_estimator`, `mcr_fork_tunable` (all yes/no), `led_timeout` (seconds) | All LPARs |
| `disks` | `nhdisk`, `mhdisk`, `alt_nhdisk`, `tohdisk`, `tshdisk` (disk name or list) | HMC managed LPAR |
| `hmc` | `lpar_id`, `alt_lpar_id`, `management_console`, `user`, `clone_from_hmc_profile` (yes/no), `apply_hmc_proc_compat` (yes/no) | HMC managed LPAR |
| `pvc` | `management_console`, `user`, `project`, `storage_template_override`, `destination`, `force_migration`, `pvc_disable_storage_model_check`, `pvc_disable_moveadapter`, `pvc_rootvg_clone`, `pvc_lpar_dynamic_resize`, `pvc_proc_compat` (all yes/no), `pvc_poll_timeout` (seconds), `pvc_compute_template` | PowerVC managed LPAR |
| `trace` | `trc_option` | Tracing the Live Update commands |
| `llvupdate` | `llu` (yes/no), `retries`, `timeout` | Live library update |

Add the `trace` stanza only to trace the Live Update commands. Add the `llvupdate` stanza only to run a live library update.

## Dependencies

None.

## Example Playbook

```
- name: Perfrom a LKU operation in preview mode
    hosts: aix
    gather_facts: no
    tasks:
      - include_role:
          name: live_kernel_update
        vars:
          live_kernel_update_directory: /tmp/source
          live_kernel_update_file_name: IZ12345.140806.epkg.Z
```

```
- name: Perform actual LKU operation
  hosts: aix
  gather_facts: no
  tasks:
    - include_role:
        name: live_kernel_update
      vars:
        live_kernel_update_hmc_name: test1.hmc.hostname
        live_kernel_update_hmc_password: password123
        live_kernel_update_directory: /tmp/source
        live_kernel_update_file_name: IZ12345.140806.epkg.Z
        live_kernel_update_preview_mode: false
```

```
- name: Create lvupdate.data and run LKU in preview mode on an HMC managed LPAR
  hosts: aix
  gather_facts: no
  tasks:
    - include_role:
        name: live_kernel_update
      vars:
        live_kernel_update_directory: /tmp/source
        live_kernel_update_file_name: IZ12345.140806.epkg.Z
        live_kernel_update_lvupdate_data:
          general:
            kext_check: true
          disks:
            nhdisk: [hdisk1]
            mhdisk: [hdisk2]
          hmc:
            lpar_id: 10
            management_console: test1.hmc.hostname
            user: hscroot
```

```
- name: Perform actual LKU operation on a PowerVC managed LPAR
  hosts: aix
  gather_facts: no
  tasks:
    - include_role:
        name: live_kernel_update
      vars:
        live_kernel_update_managed_by: powervc
        live_kernel_update_pvc_name: powervc.hostname
        live_kernel_update_pvc_user: powervcuser
        live_kernel_update_pvc_password: password123
        live_kernel_update_directory: /tmp/source
        live_kernel_update_file_name: IZ12345.140806.epkg.Z
        live_kernel_update_preview_mode: false
        live_kernel_update_lvupdate_data:
          pvc:
            management_console: powervc.hostname
            user: powervcuser
            destination: ANY
```

## Copyright
© Copyright IBM Corporation 2022
