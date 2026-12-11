# Ansible Role: comprehensive_logs
The [IBM Power Systems AIX](../../README.md) collection provides an
[Ansible role](https://docs.ansible.com/ansible/latest/user_guide/playbooks_reuse_roles.html),
referred to as `comprehensive_logs`, which collects AIX logs and statistics into one archive.

The role runs the statistics modules of the collection (`errpt`, `vmstat`, `iostat`, `lparstat`,
`netstat`, `ps`, `entstat`, `fcstat`, `traceroute`) on the AIX target, writes every report to a file,
packs all the files into one archive `<collection_name>.tar.gz` and copies it to the controller node.

Every module comes with a default set of reports, so the role collects useful logs with no variable set.
Every report can be replaced by your own choice of module options.

For guides and reference, see the [Docs Site](https://ibm.github.io/ansible-power-aix/roles.html).

## Requirements

- AIX 7.1 or later, with the `tar` and `gzip` commands.
- Root user, or a user allowed to run the selected commands.
- For the default netstat reports `-i`, `-r`, `-s`, `-m` and `-a`: the netstat module where `count`
  is only required together with `interval`. With an older netstat module these reports fail,
  the failure is listed in the summary and the other modules are still collected.

## How the role works

1. **Validate** the variables. Wrong types, misspelled options and refused options are stopped
   by `meta/argument_specs.yml`; the other checks are in `tasks/validate_inputs.yml`.
2. **Idempotency guard**: if the archive `<collection_name>.tar.gz` already exists on the target,
   the role stops here and reports `changed=0`.
3. **Prepare** the target: verify the free space and create one directory per selected module.
4. **Collect**: run every selected module once per report (or once per adapter or host) and write
   each output to a file. A module that fails is recorded, and the next module still runs.
5. **Package**: write `collection_summary.txt`, create the archive and copy it to the controller node.
6. **Optional reset** of the adapter statistics, only when every module succeeded.
7. **Report** the result. Fail at the end only if `comprehensive_logs_fail_on_module_error` is true.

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
            <td><b> comprehensive_logs_modules_to_collect </b></td>
            <td>  </td>
            <td> false </td>
            <td> errpt, vmstat, iostat, lparstat, netstat, ps, entstat, fcstat </td>
            <td> errpt, vmstat, iostat, lparstat, netstat, ps, entstat, fcstat, traceroute </td>
            <td>
                Specifies the modules used to collect the logs. Each module writes its reports into its own sub-directory of the collection. traceroute also needs <i>comprehensive_logs_traceroute_target_hosts</i>.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_target_output_dir </b></td>
            <td>  </td>
            <td> false </td>
            <td> /var/tmp/comprehensive_logs </td>
            <td>  </td>
            <td>
                Specifies the absolute path of the base directory on the AIX target where the collection directory and its archive are created.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_collection_name </b></td>
            <td>  </td>
            <td> false </td>
            <td> &lt;inventory_hostname&gt;_&lt;YYYYMMDD&gt; </td>
            <td>  </td>
            <td>
                Specifies the name of the collection directory and of the archive &lt;name&gt;.tar.gz. The archive is the idempotency key: when it already exists, nothing is collected again. Default is &lt;inventory_hostname&gt;_&lt;YYYYMMDD&gt;. Only letters, digits, &#x27;_&#x27;, &#x27;-&#x27; and &#x27;.&#x27; are allowed.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_force_collection </b></td>
            <td>  </td>
            <td> false </td>
            <td> false </td>
            <td> true, false </td>
            <td>
                Specifies to collect again even if the archive of this collection already exists. The old archive is replaced.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_min_free_space_mb </b></td>
            <td>  </td>
            <td> false </td>
            <td> 100 </td>
            <td>  </td>
            <td>
                Specifies the minimum free space in MB needed in <i>comprehensive_logs_target_output_dir</i>. The role fails before collecting when there is less.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_sample_interval_seconds </b></td>
            <td>  </td>
            <td> false </td>
            <td> 2 </td>
            <td>  </td>
            <td>
                Specifies the number of seconds between two samples, used by the default reports of vmstat, iostat and lparstat.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_sample_count </b></td>
            <td>  </td>
            <td> false </td>
            <td> 5 </td>
            <td>  </td>
            <td>
                Specifies the number of samples, used by the default reports of vmstat, iostat and lparstat.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_errpt_reports </b></td>
            <td> name, and the options of the module (see Report options) </td>
            <td> false </td>
            <td> errpt_summary, errpt_detailed </td>
            <td>  </td>
            <td>
                Specifies the reports of ibm.power_aix.errpt. Each item is one report file &lt;name&gt;.txt, with a name and the errpt options of that report.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_vmstat_reports </b></td>
            <td> name, and the options of the module (see Report options) </td>
            <td> false </td>
            <td> vmstat_interval, vmstat_vmm, vmstat_paging, vmstat_interrupts </td>
            <td>  </td>
            <td>
                Specifies the reports of ibm.power_aix.vmstat. Each item is one report file &lt;name&gt;.txt, with a name and the vmstat options of that report.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_iostat_reports </b></td>
            <td> name, and the options of the module (see Report options) </td>
            <td> false </td>
            <td> iostat_interval, iostat_disk_extended, iostat_adapter </td>
            <td>  </td>
            <td>
                Specifies the reports of ibm.power_aix.iostat. Each item is one report file &lt;name&gt;.txt (and &lt;name&gt;.xml when xml_output is true), with a name and the iostat options of that report. reset_io is not accepted.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_lparstat_reports </b></td>
            <td> name, and the options of the module (see Report options) </td>
            <td> false </td>
            <td> lparstat_config, lparstat_interval, lparstat_hypervisor, lparstat_memory </td>
            <td>  </td>
            <td>
                Specifies the reports of ibm.power_aix.lparstat. Each item is one report file &lt;name&gt;.txt (and &lt;name&gt;.xml when export_xml is true), with a name and the lparstat options of that report. reset_once and reset_each_interval are not accepted.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_netstat_reports </b></td>
            <td> name, and the options of the module (see Report options) </td>
            <td> false </td>
            <td> netstat_interfaces, netstat_routes, netstat_protocols, netstat_memory, netstat_sockets, netstat_packet_counts </td>
            <td>  </td>
            <td>
                Specifies the reports of ibm.power_aix.netstat. Each item is one report file &lt;name&gt;.txt (and &lt;name&gt;.ras when ras_artifacts is set), with a name and the netstat options of that report. clear_stats and interactive_mode are not accepted.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_ps_reports </b></td>
            <td> name, and the options of the module (see Report options) </td>
            <td> false </td>
            <td> ps_full, ps_long, ps_resources </td>
            <td>  </td>
            <td>
                Specifies the reports of ibm.power_aix.ps. Each item is one report file &lt;name&gt;.txt, with a name and the ps options of that report.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_entstat_options </b></td>
            <td> device_statistics </td>
            <td> false </td>
            <td> device_statistics: true </td>
            <td>  </td>
            <td>
                Specifies the options of ibm.power_aix.entstat used for every Ethernet adapter. reset_stats and debug_trace are not accepted.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_fcstat_options </b></td>
            <td> all_statistics, remove_delay, interval, count, protocol </td>
            <td> false </td>
            <td> all_statistics: true, remove_delay: true </td>
            <td>  </td>
            <td>
                Specifies the options of ibm.power_aix.fcstat used for every Fibre Channel adapter. interval, count and protocol need the unbuffer command on the target. reset_stats is not accepted.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_traceroute_options </b></td>
            <td> max_ttl, numeric, port, queries, bypass_routing, debug, source_address, tos, verbose, wait_time, packet_size </td>
            <td> false </td>
            <td> numeric: true, max_ttl: 30 </td>
            <td>  </td>
            <td>
                Specifies the options of ibm.power_aix.traceroute used for every host.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_ethernet_adapter_names </b></td>
            <td>  </td>
            <td> false </td>
            <td> [] </td>
            <td>  </td>
            <td>
                Specifies the Ethernet adapters to collect, for example [ent0, ent1]. An empty list means every Ethernet adapter in Available state.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_fc_adapter_names </b></td>
            <td>  </td>
            <td> false </td>
            <td> [] </td>
            <td>  </td>
            <td>
                Specifies the Fibre Channel adapters to collect, for example [fcs0, fcs1]. An empty list means every Fibre Channel adapter in Available state.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_traceroute_target_hosts </b></td>
            <td>  </td>
            <td> when traceroute is selected </td>
            <td> [] </td>
            <td>  </td>
            <td>
                Specifies the hosts to trace, by host name or IP address. Required when traceroute is in <i>comprehensive_logs_modules_to_collect</i>.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_fetch_to_controller </b></td>
            <td>  </td>
            <td> false </td>
            <td> true </td>
            <td> true, false </td>
            <td>
                Specifies to copy the archive from the target to the controller node.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_controller_dest_dir </b></td>
            <td>  </td>
            <td> false </td>
            <td> ~/comprehensive_logs </td>
            <td>  </td>
            <td>
                Specifies the directory on the controller node where the archives are copied, one sub- directory per host.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_keep_report_files_on_target </b></td>
            <td>  </td>
            <td> false </td>
            <td> false </td>
            <td> true, false </td>
            <td>
                Specifies to keep the collection directory (the report files) next to the archive on the target. When false, only the archive is kept.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_fail_on_module_error </b></td>
            <td>  </td>
            <td> false </td>
            <td> false </td>
            <td> true, false </td>
            <td>
                Specifies to fail the role at the end, after the archive is created and fetched, when one or more modules failed.
            </td>
        </tr>
        <tr>
            <td><b> comprehensive_logs_reset_adapter_stats_after_collection </b></td>
            <td>  </td>
            <td> false </td>
            <td> false </td>
            <td> true, false </td>
            <td>
                Specifies to reset the adapter statistics (entstat -r, fcstat -z) after the archive is saved. Runs only when every module was collected without error, and only once per collection.
            </td>
        </tr>
    </tbody>
</table>

## Report options

Each item of a `comprehensive_logs_<module>_reports` list is one report file `<module>/<name>.txt`.
It has a `name` and any of the options below, with the same name and value as in the module documentation.
An option you do not set keeps the module default.
Setting your own list replaces the default list, so copy the default reports you want to keep.

| Module | Options you can set in a report |
| --- | --- |
| errpt | detailed, short_detail, error_class, consolidate_duplicates, ascii_format, start_date, end_date, input_log, diag_log, include_errids, exclude_errids, include_labels, exclude_labels, sequence_number, machine, node, resource_names, error_types |
| vmstat | show_fork_stats, show_interrupts, show_paging_stats, io_view, with_fs_wait, timestamp, vmm_stats, hypervisor_stats, wide_output, large_page_stats, wpar_name, pagesize_stats, page_stats_only, scale_power, interval, count |
| iostat | adapter_report, block_io, no_tty_cpu, extended_drive, fs_utilization, fs_only, filesystems, long_list, path_utilization, reset_ext_stats, system_throughput, no_disk, show_timestamp, nonzero_stats, xml_output, scale_power, options_override, wpar_stats, drives, interval, count |
| lparstat | config_info, wpar_output, service_info, energy_tuning, micro_partition, utilization, security_mode, detailed_cpu_stats, memory_stats, io_memory_pools, page_coalescing, page_coalescing_wide, hypervisor_stat_long, hypervisor_stat_short, export_xml, spurr_based_metrics, spurr_based_metrics_wide, timestamp, interval, count |
| netstat | numeric_network_address, pcb_address, all_sockets_state, socket_options, routing_table, show_route_details, packet_counts, display_configured_interfaces, interface_name, protocol, memory_stats, mbuf_pool_stats, protocol_stats, concise_protocol_stats, domain_sockets, display_adapter_statistics, virtual_interface_and_multicast, cache_stats, ras_artifacts, ras_suppress_nonzero, address_family, interval, count |
| ps | all_processes, processes_on_terminals, exclude_session_leaders, exclude_kernel, full_list, long_list, kernel_processes, kernel_threads_processes, all_64bit, no_thread_stats, groups, process_groups, pids, descendants, ttys, users_in_current_env, all_users, alt_name_list, output_format, sysv_format, project, full_names, page_sizes_settings, tree_pid |

The role always sets these options itself, so they are not accepted in a report:
`recorded_output`, `concatenated_output`, `device_name`, `host`, and the XML or RAS output paths
(`xml_output_path` of iostat, `output_file` of lparstat, `ras_file` of netstat). The XML and RAS files
are written next to the report, as `<name>.xml` or `<name>.ras`, so they are part of the archive.

These options are not accepted, because they reset counters, change the device state or wait for keyboard input:
`reset_io` (iostat), `reset_once` and `reset_each_interval` (lparstat), `clear_stats` and `interactive_mode` (netstat),
`reset_stats` and `debug_trace` (entstat), `reset_stats` (fcstat).
To reset the adapter statistics after a collection, use `comprehensive_logs_reset_adapter_stats_after_collection`.

A misspelled option, a wrong type or a refused option stops the role before anything is written.
An invalid combination of options (for example `show_paging_stats` with `hypervisor_stats` in vmstat)
is reported by the module: only that report fails, the other reports are still collected and the
summary file names the failure.

## Output

On the target, with the default values:
```
/var/tmp/comprehensive_logs/
└── <inventory_hostname>_<YYYYMMDD>.tar.gz
    └── <inventory_hostname>_<YYYYMMDD>/
        ├── collection_summary.txt     (modules collected, failures, report files)
        ├── errpt/      errpt_summary.txt, errpt_detailed.txt
        ├── vmstat/     vmstat_interval.txt, vmstat_vmm.txt, vmstat_paging.txt, vmstat_interrupts.txt
        ├── iostat/     iostat_interval.txt, iostat_disk_extended.txt, iostat_adapter.txt
        ├── lparstat/   lparstat_config.txt, lparstat_interval.txt, lparstat_hypervisor.txt, lparstat_memory.txt
        ├── netstat/    netstat_interfaces.txt, netstat_routes.txt, ... netstat_packet_counts.txt
        ├── ps/         ps_full.txt, ps_long.txt, ps_resources.txt
        ├── entstat/    entstat_<adapter>.txt
        └── fcstat/     fcstat_<adapter>.txt
```
On the controller node: `~/comprehensive_logs/<inventory_hostname>/<collection_name>.tar.gz`

**NOTES**:
- ***Idempotency***: the archive is the idempotency key. A second run with the same collection name
  (by default, the same day) changes nothing and reports where the existing archive is.
  Set `comprehensive_logs_force_collection: true`, or use another collection name, to collect again.
- ***Failures***: a module that fails does not stop the collection. Its failure is recorded in
  `collection_summary.txt` and in the final message, and the archive is still created and fetched.
  Set `comprehensive_logs_fail_on_module_error: true` to fail the play at the end in that case.
- ***Reset of adapter statistics***: runs only after the archive is saved, only when every module
  succeeded, and only once per collection.
- ***errpt***: no file is written when the error log has no matching entries.
- ***Check mode***: the collection modules do not support check mode. In check mode the role validates
  the variables and reports what would be collected, nothing is written.
- ***Duration***: each default sampling report takes about interval x count seconds (10 seconds by default).

## For developers

### Files of the role

| File | What it does |
| --- | --- |
| `defaults/main.yml` | Every user option, with its default value and a comment. Lowest priority: user values replace them. |
| `vars/main.yml` | Internal constants (supported modules, file name pattern, permissions). Not user options. |
| `meta/main.yml` | Information about the role: author, license, platforms. |
| `meta/argument_specs.yml` | Every allowed option and its type. Ansible checks the user variables against it before the first task. |
| `tasks/main.yml` | The order of the steps. It runs no command itself, it calls the files below. |
| `tasks/validate_inputs.yml` | Checks that argument_specs cannot do (traceroute hosts, report names, ...). |
| `tasks/prepare_collection.yml` | Free space check and output directories. |
| `tasks/collect_<module>.yml` | One file per module: runs the module once per report, adapter or host. |
| `tasks/record_failure.yml` | Shared by all collect files: remembers which module failed and why. |
| `tasks/package_and_fetch.yml` | Summary file, archive, copy to the controller node. |
| `tasks/post_collection_actions.yml` | Optional reset of the adapter statistics, the only step that changes the target. |

### Ansible terms used in this role

| Term | Meaning in this role |
| --- | --- |
| `set_fact` | Creates a variable that the next tasks can use. |
| `register` | Saves the result of a task into a variable, for example the output of `df -m`. |
| `when` | Runs the task only if the condition is true. |
| `loop` / `loop_var` | Runs the task once per item of a list; `loop_var` gives a clear name to the current item. |
| `block` / `rescue` | Groups tasks; if one of them fails, the tasks under `rescue` run instead of stopping the play. |
| `import_tasks` / `include_tasks` | Runs the tasks of another file. `include_tasks` is used with a loop. |
| `default(omit)` | If the user did not set this option, do not pass it to the module, so the module default is used. |
| `changed_when: false` | The command only reads information, it never changes the target. |
| `creates` | Skips the command when the given file already exists (used for idempotency). |

### How to add a new module

1. Add the module name to `comprehensive_logs_supported_modules` in `vars/main.yml`
   and to the `choices` of `comprehensive_logs_modules_to_collect` in `meta/argument_specs.yml`.
2. Copy `tasks/collect_vmstat.yml` to `tasks/collect_<module>.yml` and list the options of the new module.
3. Add `comprehensive_logs_<module>_reports` with its default reports to `defaults/main.yml`,
   and declare it with its options in `meta/argument_specs.yml`.
4. Add the module to the report checks of `tasks/validate_inputs.yml` and to this README.

## Dependencies

None.

## Example Playbook

```
# Collect the default set of logs.
- name: Collect comprehensive AIX logs
  hosts: aix
  gather_facts: false
  remote_user: root
  collections:
    - ibm.power_aix
  tasks:
    - name: Collect the default logs
      ansible.builtin.import_role:
        name: ibm.power_aix.comprehensive_logs
```

```
# Collect your own choice of reports and trace a host.
- name: Collect a performance-focused set of AIX logs
  hosts: aix
  gather_facts: false
  remote_user: root
  collections:
    - ibm.power_aix
  tasks:
    - name: Collect vmstat, iostat and traceroute reports
      ansible.builtin.import_role:
        name: ibm.power_aix.comprehensive_logs
      vars:
        comprehensive_logs_collection_name: "{{ inventory_hostname }}_performance"
        comprehensive_logs_modules_to_collect:
          - vmstat
          - iostat
          - traceroute
        comprehensive_logs_vmstat_reports:
          - name: vmstat_io_wide
            io_view: true
            wide_output: true
            interval: 5
            count: 12
        comprehensive_logs_iostat_reports:
          - name: iostat_two_disks
            extended_drive: true
            drives:
              - hdisk0
              - hdisk1
            interval: 5
            count: 12
        comprehensive_logs_traceroute_target_hosts:
          - 9.9.9.9
```

```
# Collect the default logs of one Ethernet adapter, then reset the adapter statistics.
- name: Collect comprehensive AIX logs and reset the adapter statistics
  hosts: aix
  gather_facts: false
  remote_user: root
  collections:
    - ibm.power_aix
  tasks:
    - name: Collect the default logs and reset the adapter statistics
      ansible.builtin.import_role:
        name: ibm.power_aix.comprehensive_logs
      vars:
        comprehensive_logs_ethernet_adapter_names:
          - ent0
        comprehensive_logs_reset_adapter_stats_after_collection: true
```

```
# Collect again today, even though today's archive already exists, and fail the play if a module fails.
- name: Collect comprehensive AIX logs again
  hosts: aix
  gather_facts: false
  remote_user: root
  collections:
    - ibm.power_aix
  tasks:
    - name: Force a new collection
      ansible.builtin.import_role:
        name: ibm.power_aix.comprehensive_logs
      vars:
        comprehensive_logs_force_collection: true
        comprehensive_logs_fail_on_module_error: true
```

## Copyright
© Copyright IBM Corporation 2026
