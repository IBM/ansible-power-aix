.. ...........................................................................
.. © Copyright IBM Corporation 2021                                          .
.. ...........................................................................

Releases
========

Version 2.4.1
-------------
Notes
  * Fixed all the EDA linting issues reported by Red hat automation hub.

Availability
  * `Automation Hub v2.4.1`_
  * `Galaxy v2.4.1`_
  * `GitHub v2.4.1`_

.. _Automation Hub v2.4.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.4.1:
   https://galaxy.ansible.com/download/ibm-power_aix-2.4.1.tar.gz

.. _GitHub v2.4.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.4.1.tar.gz


Version 2.4.0
-------------
Notes
  * nslookup: NEW MODULE to query Internet domain name servers for host name and address information on AIX systems.
  * dig: NEW MODULE to perform DNS lookups using the AIX dig utility.
  * tcpdump: NEW MODULE to capture and analyze network traffic on AIX systems using tcpdump.
  * ssh_config: NEW MODULE to manage the SSH client configuration (ssh_config) on AIX systems.
  * sshd_config: NEW MODULE to manage the SSH server configuration (sshd_config) on AIX systems.
  * ssh_keys: NEW MODULE to manage SSH keys on AIX systems.
  * service_account_password: NEW MODULE to manage passwords of service accounts on AIX systems.
  * failed_logins: NEW MODULE to report and manage failed login attempts on AIX systems.
  * aix_orphaned_account: NEW MODULE to detect orphaned user accounts on AIX systems.
  * aix_syslog_monitor: NEW EDA plugin which monitors syslog messages on AIX hosts and emits events.
  * aix_errpt_monitor: NEW EDA plugin which monitors the AIX error log (errpt) and emits events for new entries.
  * aix_audit_events: NEW EDA plugin which monitors AIX audit records and emits events.
  * aix_disk_watch: NEW EDA plugin which monitors disk state and utilization on AIX hosts and emits events.
  * aix_failed_login_watch: NEW EDA plugin which monitors failed login attempts on AIX hosts and emits events.
  * comprehensive_logs: NEW ROLE to collect a comprehensive set of diagnostic logs (entstat, errpt, fcstat, iostat, lparstat, netstat, ps, traceroute, vmstat) from AIX systems.
  * backup_verify: NEW ROLE to verify the integrity of AIX backup images.
  * NEW demo Playbooks: demo_nslookup.yml, demo_dig.yml, demo_tcpdump.yml, demo_ssh_config.yml, demo_sshd_config.yml, demo_ssh_keys.yml, demo_service_account_password.yml, demo_aix_orphaned_account.yml, demo_comprehensive_logs.yml, demo_backup_verify.yml
  * NEW demo EDA Playbooks: demo_aix_syslog_monitor.yml, demo_aix_errpt_monitor.yml, demo_aix_audit_events.yml, demo_aix_disk_watch.yml, demo_failed_logins.yml
  * live_kernel_update: Added support to populate and manage the lvupdate.data file for Live Update (LKU) operations. Fix for issue #735
  * nim_resource: Enhancement to add filesets into an existing lpp_source. Fix for issue #301
  * ipsec role: Enhancement to generate IPsec configuration.
  * audit: Enhancement to the audit module.
  * mpio: Added support for rmpath to remove paths.
  * flrtvc: The force option now only removes the fixes that prevent installing a newer one. Fix for issues #671 and #811
  * nim_upgradeios: Renamed from _nim_upgradeios; the old name is kept as a redirect.
  * nim_flrtvc: Fix for issue #792 (concurrent c_rsh calls failing with rc=-5 using nimsh, and TypeError with verbose report)
  * reboot: Fix for issue #776 (reboot hanging)
  * filesystem: Fix for issue #740 (chfs no longer run when options are already set to the requested values)
  * bootlist: Fix for issue #777 (idempotency)
  * alt_disk: Fixed phase validation for action install. Fix for issue #797
  * lvg: Fix for issue #768 (Failed to fetch volume group properties for placeholder LUN)
  * flrtvc: Prerequisites with a requisite type (e.g. PREREQ) or NONE level are now parsed. Fix for issue #805
  * flrtvc: efixes inside nested tar files (e.g. aix_vios_advisory2.tar) are now installed. Fix for issue #803
  * flrtvc: installp fixes found directly in the fix tar file are now installed.
  * flrtvc, nim_flrtvc: verbose is only used with save_report.
  * user: Attributes are now set in a single pass. Fix for issue #788
  * flrtvc: installp packages from TAR files are now installed and the URL parser handles ifix directories without a trailing slash. Fix for issues #771 and #695
  * power_aix_bootstrap: Fixed /tmp/.ansible.cpdir size issue in the dnf bootstrap. Fix for issue #751
  * netstat: Removed the count option check.
  * Security fixes reported by IBM OSPO (issue #778): cleartext storage of sensitive data in nim and vioshc, incomplete hostname regular expressions in flrtvc and nim_flrtvc, paramiko host key handling and stale shebangs in EDA plugins.
  * Fixed examples, README files and comments in demo playbooks and documentation.
  * Fixed CI/CD workflow failures and shellcheck/linting issues.

Availability
  * `Automation Hub v2.4.0`_
  * `Galaxy v2.4.0`_
  * `GitHub v2.4.0`_

.. _Automation Hub v2.4.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.4.0:
   https://galaxy.ansible.com/download/ibm-power_aix-2.4.0.tar.gz

.. _GitHub v2.4.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.4.0.tar.gz


Version 2.3.1
-------------
Notes
  * Updated the minimum required version of ansible to 2.16.
  * Fixed all the EDA linting issues reported by Red hat automation hub.
  * Updated Red hat README.md file to include support details and issues locations

Availability
  * `Automation Hub v2.3.1`_
  * `Galaxy v2.3.1`_
  * `GitHub v2.3.1`_

.. _Automation Hub v2.3.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.3.1:
   https://galaxy.ansible.com/download/ibm-power_aix-2.3.1.tar.gz

.. _GitHub v2.3.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.3.1.tar.gz


Version 2.3.0
-------------
Notes
  * flrt_monitor: NEW EDA plugin which monitors IBM Fix Level Recommendation Tool (FLRT) HIPER/Security CSV for new vulnerabilities and fixes.
  * aix_filesystem_watch: NEW EDA plugin which emits an event per host per filesystem per interval or only when crossing a threshold.
  * aix_file_watch: NEW EDA plugin watches file content modifications on AIX hosts over SSH and emit events.
  * errclear: NEW MODULE which enables Ansible to invoke AIX's errclear utility to delete error log entries based on various filtering criteria.
  * traceroute: NEW MODULE to trace the route that IP packets take to reach a destination host on AIX systems.
  * ipsec : NEW ROLE to setup IPsec tunnel.
  * New demo Rulebooks: demo_aix_file_watch, demo_aix_filesystem_watch, rulebook_dlrt_monitor_severity_based, rulebook_flrt_monitor_basic, rulebook_flrt_monitor_notification_only.
  * NEW demo Playbooks: demo_errclear.yml, demo_traceroute.yml, demo_setup_ipsec.yml
  * devices: Enhancement to implement 'defaults' values to ibm.power_aix.devices.
  * alt_disk: Added feature to also be able to handle phases.
  * audit: Enhancement to support auditpr command.
  * filesystem: Added support for -K and -M options. Issue #277.
  * filesystem: Fix for issue #750
  * mkfilt: Fix for issue #752
  * password_rules_policies: Documentation updates
  * nim: Documentation upates
  * EDA source plugin placeholder update according to community guidelines.
  * flirtvc: Added exception handling. Fix for issue #724
  * inetd role: Fix for issue #744
  * nim_alt_disk_migration: Fix for issue #728
  * power_aix_boostrap: Fix for issue #737
  * installp: Fix for issue #734
  * alt_disk: Fix for issue #397
  * devices: Fix for issue #621
  * alt_disk: Fix for issue #646
  * Linting failures - ~70 linting failures across various modules/roles/playbooks.

Availability
  * `Automation Hub v2.3.0`_
  * `Galaxy v2.3.0`_
  * `GitHub v2.3.0`_

.. _Automation Hub v2.3.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.3.0:
   https://galaxy.ansible.com/download/ibm-power_aix-2.3.0.tar.gz

.. _GitHub v2.3.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.3.0.tar.gz


Version 2.2.1
-------------
Notes
   * Updated shellcheck/lintings warnings reported by Red hat automation hub.
   * For latest feature inclusions, see notes for version 2.2.0 below.

Availability
  * `Automation Hub v2.2.1`_
  * `Galaxy v2.2.1`_
  * `GitHub v2.2.1`_

.. _Automation Hub v2.2.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.2.1:
   https://galaxy.ansible.com/download/ibm-power_aix-2.2.1.tar.gz

.. _GitHub v2.2.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.2.1.tar.gz

Version 2.2.0
-------------
Notes
  * llvupdate: NEW MODULE to perform the Live Library Update (LLU) operation for the specified processes without a downtime for workloads.
  * clvupdate: NEW module to clean up failed live update operations.
  * nimclient: NEW MODULE for allowing Network Installation Management (NIM) operations to be performed from a NIM client.
  * timezone_mgmt: NEW MODULE for managing timezone for AIX systems .
  * audit: NEW MODULE to run the audit command to Controls system auditing
  * fcstat: NEW MODULE to collect the log of physical or virtual Fibre Channel device driver.
  * iostat: NEW MODULE to invoke iostat utility with full flag support
  * lparstat: NEW MODULE to invoke AIX's lparstat utility with full flag support
  * netstat: NEW MODULE to collect Routing Table Information statistics
  * ps: NEW MODULE to collect the status of processes log
  * entstat: NEW MODULE to collect the Ethernet device driver statistics.
  * NEW demo playbooks: audit.yml, fcstat.yml, iostat.yml, lparstat.yml, netstat.yml, ps.yml , entstat.yml
  * New Playbooks - demo_llvupdate.yml, demo_nimclient.yml, demo_timezone_mgmt.yml, demo_clvupdate.yml
  * emgr: Added support for emgr_sec, emgr_sec_patch, also added system os level in output.
  * nim: Added support for explicit source type in case of bos_inst operation. Fixes #676
  * dnf_bootstrap: Fix for issue #677
  * nim_adm: Fix for #688
  * emgr: Fix for issue #698
  * Group: Fix for issue #670
  * reboot: Fix for issue #679 #676
  * filesystem: Fix for issue #672
  * Role linting failures - dnf_bootstrap, nim_adm, vioshc, nim_master_migration, LKU
  * alt_disk: Feature for Add wakeup and sleep action to alt_disk module #681

Technology-Preview
  * The following EDA components are provided as Technology Preview and are NOT intended for production use:
  *  - /plugins/event_source/aix_cpu_watch - watch over CPU utilization and emmit
     - event in case of surpassing a pre-defined threshold.
     - A demo rulebook is also shipped as /playbooks/eda/demo_aix_cpu_watch.yml
  * These components:
     - Have limited validation
     - Are subject to change
     - Do not carry full IBM support
     - May change or be removed in future releases
     - Provided as Technology Preview for early evaluation only
     - Not recommended for production use

Availability
  * `Automation Hub v2.2.0`_
  * `Galaxy v2.2.0`_
  * `GitHub v2.2.0`_

.. _Automation Hub v2.2.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.2.0:
   https://galaxy.ansible.com/download/ibm-power_aix-2.2.0.tar.gz

.. _GitHub v2.2.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.2.0.tar.gz

Version 2.1.1
-------------
Notes
   * Updated shellcheck warnings reported by Red hat automation hub.
   * For latest feature inclusions, see notes for version 2.1.0 below.


Availability
  * `Automation Hub v2.1.1`_
  * `Galaxy v2.1.1`_
  * `GitHub v2.1.1`_

.. _Automation Hub v2.1.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.1.1:
   https://galaxy.ansible.com/download/ibm-power_aix-2.1.1.tar.gz

.. _GitHub v2.1.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.1.1.tar.gz

Version 2.1.0
-------------
Notes
   * errpt: NEW MODULE to run the errpt command to report logged system errors
   * nmon: NEW MODULE to record system statistics.
   * pagingspace: NEW MODULE to manage paging space
   * vmstat: NEW MODULE to invoke AIX's vmstat utility with full flag support
   * password_hash: NEW MODULE to encrypt password with AIX encryption methods. Also, closes issue #548
   * hdcrypt_auth: NEW MODULE to manage authentication methods for logical volumes
   * NEW demo playbooks: vmstat.yml, pagingspace.yml, nmon, errpt, hdcrypt_auth
   * flrtvc.py: Fix for a race condition which reported emgr.txt not found. Fix for issue #579
   * flrtvc.py: Added support for proxy server
   * power_aix_bootstrap role: Added support for bootstraping using dnf local repo
   * snap: Added support for snapcore and snapsplit
   * emgr: Feature to accept list of files as list and not just as file, github issue #385
   * user: Fixed regression issue #637
   * LKU: Option to specify project name along with default project is included. Issue #634
   * nim_resource: Fix for issue #644
   * nim_suma: Fixes https://community.ibm.com/community/user/discussion/not-able-to-download-service-pack-through-ansible-automation-platform
   * alt_disk_install: Documentation update
   * Fix for issue #635
   * Includes fix for various linting issues reported by galaxy, automation hub for v 2.0.3


Availability
  * `Automation Hub v2.1.0`_
  * `Galaxy v2.1.0`_
  * `GitHub v2.1.0`_

.. _Automation Hub v2.1.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.1.0:
   https://galaxy.ansible.com/download/ibm-power_aix-2.1.0.tar.gz

.. _GitHub v2.1.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.1.0.tar.gz

Version 2.0.3
-------------
Notes
   * New module: sysdumpdev to manage system dump settings.
   * New demo playbook for sysdumpdev module.
   * Fixed defects for DNF boostrap role.
   * Enhancement in lvm_facts to include information from lslv command for logical volumes.
   * Fixed sorting issue in flrtvc module.
   * Updated NIM module to accept license.
   * Critical fixes in tunable module to include -K option for live update flag in AIX 7.3

Availability
  * `Automation Hub v2.0.3`_
  * `Galaxy v2.0.3`_
  * `GitHub v2.0.3`_

.. _Automation Hub v2.0.3:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.0.3:
   https://galaxy.ansible.com/download/ibm-power_aix-2.0.3.tar.gz

.. _GitHub v2.0.3:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.0.3.tar.gz

Version 2.0.2
-------------
Notes
   * Fixed linting issues reported by Red hat automation hub.

Availability
  * `Automation Hub v2.0.2`_
  * `Galaxy v2.0.2`_
  * `GitHub v2.0.2`_

.. _Automation Hub v2.0.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.0.2:
   https://galaxy.ansible.com/download/ibm-power_aix-2.0.2.tar.gz

.. _GitHub v2.0.2:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.0.2.tar.gz

Version 2.0.1
-------------
Notes
   * Fixed linting issues reported by Red hat automation hub.
   * Defect: https://github.com/IBM/ansible-power-aix/issues/578

Availability
  * `Automation Hub v2.0.1`_
  * `Galaxy v2.0.1`_
  * `GitHub v2.0.1`_

.. _Automation Hub v2.0.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.0.1:
   https://galaxy.ansible.com/download/ibm-power_aix-2.0.1.tar.gz

.. _GitHub v2.0.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.0.1.tar.gz

Version 2.0.0
-------------
Notes
   * New module: route (Manage routes on IBM AIX systems.)
   * New module: snap (snap command to gather diagnostic data)
   * New role: live_kernel_update
   * New playbook: demo_aix_lku_role, demo_route, demo_snap.
   * Enhancement in NIM ADM role to support concurrent migration.
   * Enhancement in tunables module to support -K flag
   * Removed modify state from user module.
   * Enhancement in NIM module to support new fileset installation.
   * Defects: https://github.com/IBM/ansible-power-aix/pull/580
   * Defects: https://github.com/IBM/ansible-power-aix/pull/582
   * Enhancement in group module to support -R flag for LDAP
   * Updated nim-flrtvc module in accordance with the flrtvc script
   * Defects: https://github.com/IBM/ansible-power-aix/issues/193
   * Fixed idempotency issue in NIM module for allocation and deallocation.


Availability
  * `Automation Hub v2.0.0`_
  * `Galaxy v2.0.0`_
  * `GitHub v2.0.0`_

.. _Automation Hub v2.0.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v2.0.0:
   https://galaxy.ansible.com/download/ibm-power_aix-2.0.0.tar.gz

.. _GitHub v2.0.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-2.0.0.tar.gz

Version 1.9.2
-------------
Notes
   * Minimum required ansible version is 2.15.0 now.


Availability
  * `Automation Hub v1.9.2`_
  * `Galaxy v1.9.2`_
  * `GitHub v1.9.2`_

.. _Automation Hub v1.9.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.9.2:
   https://galaxy.ansible.com/download/ibm-power_aix-1.9.2.tar.gz

.. _GitHub v1.9.2:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.9.2.tar.gz

Version 1.9.1
-------------
Notes
   * Fixed documentation issue reported by Red Hat Automation Hub


Availability
  * `Automation Hub v1.9.1`_
  * `Galaxy v1.9.1`_
  * `GitHub v1.9.1`_

.. _Automation Hub v1.9.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.9.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.9.1.tar.gz

.. _GitHub v1.9.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.9.1.tar.gz


Version 1.9.0
-------------
Notes
   * New module: lku. (Live Kernel Update, PowerVC support)
   * New module: password_rules_policies, allows the user to manage password rules and policies.
   * New module: hdcrypt_facts, useful for displaying encryption/decryption related information.
   * New module: hdcrypt_pks, which allows the user to add PKS authentication method and manage PKS keys.
   * New playbook: install_all_updates
   * New playbook: lvg
   * New playbook: chsec
   * New playbook: lku, hdcrypt_facts, hdcrypt_pks, password_rules_policies.
   * Updated demo playbook for backing up rootvg.
   * Enhancement: Local patch server can be used to download the fixes though FLRTVC module.
   * Enhancement: Empty attributes are now allowed in filesystem module.
   * Defect: Fixed parsing of emgr -l output for AIX 7.3.
   * Defect: Fixed indexing error for int data type in filesystem module.
   * Defect: Fixed linting issues for latest ansible-lint version.
   * Defect: Fixed pylint issues according to latest requirements.
   * Defect: Fixed incorrect check of inetd services.
   * Defect: Fixed idempotency issue in filesystem module.
   * Defect: Fixed idempotency issue in EMGR module.
   * Defect: Fixed FLRTVC module in accordance with the new version of the script.
   * Defect: Fixed boolean value error in chsec module.
   * Defect: Updated chsec module to show custom error messages.
   * Defect: Updated mkfilt module to show custom messages.
   * Defect: Updated MPIO module - erroneous cases are now dealt with.
   * Defect: Modified Mktun module to show proper messages.
   * Made minor documentation changes in most of the modules.


Availability
  * `Automation Hub v1.9.0`_
  * `Galaxy v1.9.0`_
  * `GitHub v1.9.0`_

.. _Automation Hub v1.9.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.9.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.9.0.tar.gz

.. _GitHub v1.9.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.9.0.tar.gz

Version 1.8.3
-------------
Notes
   * Fixed linting issue reported by Red Hat Automation Hub.


Availability
  * `Automation Hub v1.8.3`_
  * `Galaxy v1.8.3`_
  * `GitHub v1.8.3`_

.. _Automation Hub v1.8.3:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.8.3:
   https://galaxy.ansible.com/download/ibm-power_aix-1.8.3.tar.gz

.. _GitHub v1.8.3:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.8.3.tar.gz

Version 1.8.2
-------------
Notes
   * Enhancement to handle mirrored rootvg in case of alt_disk_copy.
   * Fixed LDAP check before running mkuser.
   * Enhancements in nim_adm role: check for CacheVG, eFix bundle, pre/post migration.
   * Expanded nimadm_options to include Pre-,Post-, and Phases_to_run and set_fact for them.
   * Add output from "lsrsrc IBM.MCP" to lpar_facts to make the controlling HMC details readily
     available from within a playbook.
   * Fixed idempotency issue for specific attributes in filesystem module.
   * New demo_getconf.py playbook.

Availability
  * `Automation Hub v1.8.2`_
  * `Galaxy v1.8.2`_
  * `GitHub v1.8.2`_

.. _Automation Hub v1.8.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.8.2:
   https://galaxy.ansible.com/download/ibm-power_aix-1.8.2.tar.gz

.. _GitHub v1.8.2:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.8.2.tar.gz

Version 1.8.1
-------------
Notes
   * Fixed documentation in install_all_updates

Availability
  * `Automation Hub v1.8.1`_
  * `Galaxy v1.8.1`_
  * `GitHub v1.8.1`_

.. _Automation Hub v1.8.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.8.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.8.1.tar.gz

.. _GitHub v1.8.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.8.1.tar.gz

Version 1.8.0
-------------
Notes
   * New module: install_all_upates
   * New Module: getconf to generate system configuration variable values as facts.
   * Enhancement: Mount module is updated to use mount command instead of df.
   * Enhancement: Enhanced parsing of nim_resource module stdout.
   * Enhancement: Updated emgr module to remove ifix.
   * Enhancement: Updated flrtvc module to list system specific fixes, AIX/VIOS.
   * Enhancement: Updated lvm_facts module to include PVs without VG or unvaried VG.
   * Enahncement: Updated documentations.
   * Defect: Fix nim module to update from lpp source.
   * Defect: Fix nim module fo unavail_targets.
   * Defect: alt_disk module is fixed for alt_rootvg_op operation, install action.
   * Defect: Group module is fixed for creating group with group id.
   * Defect: Fix filesystem module which used to set "options=rw" when creating filesystem.
   * Defect: Fix lvol module to allow renaming without specifying size.

Availability
  * `Automation Hub v1.8.0`_
  * `Galaxy v1.8.0`_
  * `GitHub v1.8.0`_

.. _Automation Hub v1.8.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.8.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.8.0.tar.gz

.. _GitHub v1.8.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.8.0.tar.gz

Version 1.7.2
-------------
Notes
   * Fixed ansible-lint issue for various playbooks.

Availability
  * `Automation Hub v1.7.2`_
  * `Galaxy v1.7.2`_
  * `GitHub v1.7.2`_

.. _Automation Hub v1.7.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.7.2:
   https://galaxy.ansible.com/download/ibm-power_aix-1.7.2.tar.gz

.. _GitHub v1.7.2:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.7.2.tar.gz

Version 1.7.1
-------------
Notes
   * Minimim ansible version is changed to 2.14.0
   * Fixed dnf bootstrap issue for python3 in AIX 7.1 and 7.2

Availability
  * `Automation Hub v1.7.1`_
  * `Galaxy v1.7.1`_
  * `GitHub v1.7.1`_

.. _Automation Hub v1.7.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.7.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.7.1.tar.gz

.. _GitHub v1.7.1:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.7.1.tar.gz

Version 1.7.0
-------------
Notes
   * New Role: NIM Master Migration.
   * New module: Physical and Logical volume encryption.
   * New demo playbook: NIM Master migration and PV/LV Encryption.
   * NIM module enhanced to register new client.
   * Included link to Power research program in the galaxy page.
   * Fix for parsing lspv, lsvg header to get LV attribute indexes.
   * Updated dnf bootstrap installer.
   * Fix for minimum space issue to setup dnf/python.
   * dnf setup is enhanced to support proxy servers.
   * Fixed ansible-lint issue in demo_yum_install_DB.yml.
   * Updated flrtvc link in nim_flrtvc module.
   * emgr module is fixed and idempotent now.
   * Fixed user module to support idempotency.
   * alt_disk module has now support for install operations.
   * Fixed utf-8 encoding issue in flrtvc module.
   * Fixed inittab module to modify entry and is idempotent now.
   * Fixed the logic of disk_size_policy in alt_disk module. 

Availability
  * `Automation Hub v1.7.0`_
  * `Galaxy v1.7.0`_
  * `GitHub v1.7.0`_

.. _Automation Hub v1.7.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.7.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.7.0.tar.gz

.. _GitHub v1.7.0:
   https://github.com/IBM/ansible-power-aix/raw/dev-collection/builds/ibm-power_aix-1.7.0.tar.gz

Version 1.6.4
-------------
Notes
   * Fixed documentation for release platform

Availability
  * `Automation Hub v1.6.4`_
  * `Galaxy v1.6.4`_
  * `Github v1.6.4`_

. _Automation Hub v1.6.4:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.6.4:
   https://galaxy.ansible.com/download/ibm-power_aix-1.6.4.tar.gz

.. _GitHub v1.6.4:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.6.4/ibm-power_aix-1.6.4.tar.gz

Version 1.6.3
-------------
Notes
   * Fixed pylint, shellcheck and shebang issues for a clean build.

Availability
  * `Automation Hub v1.6.3`_
  * `Galaxy v1.6.3`_
  * `Github v1.6.3`_

. _Automation Hub v1.6.3:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.6.3:
   https://galaxy.ansible.com/download/ibm-power_aix-1.6.3.tar.gz

.. _GitHub v1.6.3:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.6.3/ibm-power_aix-1.6.3.tar.gz

Version 1.6.2
-------------
Notes
   * Fix for mount module to handle umount state in case of existing NFS server directories.
   * User module is now able to create local user even if the user exists in active directory (LDAP)
   * demo_alt_disk playbook
   * Fix for emgr module in case of no efix data available
   * Fix for devices modules, handling runtime errors
   * Fixed nim_backup playbooks
   * Feature enhancement: Include alternate disk to update in nim module

Availability
  * `Automation Hub v1.6.2`_
  * `Galaxy v1.6.2`_
  * `GitHub v1.6.2`_

.. _Automation Hub v1.6.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.6.2:
   https://galaxy.ansible.com/download/ibm-power_aix-1.6.2.tar.gz

.. _GitHub v1.6.2:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.6.2/ibm-power_aix-1.6.2.tar.gz

Version 1.6.1
-------------
Notes
  * Fix pylint issues
  * Fix yamllint issue

Availability
  * `Automation Hub v1.6.1`_
  * `Galaxy v1.6.1`_
  * `GitHub v1.6.1`_

.. _Automation Hub v1.6.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.6.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.6.1.tar.gz

.. _GitHub v1.6.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.6.1/ibm-power_aix-1.6.1.tar.gz


Version 1.6.0
-------------
Notes
  * New module: Bosboot.
  * New Playbooks: mktun, mount,installp, user, mpio, mkfilt, 
  * New Playbooks: bosboot, group, tunables, filesystem, nim_suma, logical_volume
  * New Playbooks: tunfile_mgmt, mktcpip, inittab
  * Enhanced idempotency for devices module.
  * Enhancement in nim_alt_disk_migration:
  * - Target disk without PVID accepted
  * - Divide Used PVs by number of PVs to overcome multiple PVs in rootvg
  * - Allow install of AIX level lower than NIM master AIX level
  * - Reduce debug info after checking client OS level
  * - Add cache VG and Bundle to nimadm options
  * - Re-order nimadm flags and "quote" disk variable to allow multiple PVs in rootvg
  * - Correct {{ nim_client_v }} to {{ nim_client }}
  * Enhanced alt_disk module: allows to clean old_rootvg.
  * Improved parsing for emgr module output for ifix lists and details.
  * Fixed power_aix_bootstrap role dnf_installer.sh
  * Fixed power_aix_bootstrap role to support DNF installation for AIX-7.1 and above.
  * Yum is not supported anymore from ansible as a result of sunset of python 2.
  * Fixed power_aix_bootstrap role to show failure in case it is unable to install DNF.

Availability
  * `Automation Hub v1.6.0`_
  * `Galaxy v1.6.0`_
  * `GitHub v1.6.0`_

.. _Automation Hub v1.6.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.6.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.6.0.tar.gz

.. _GitHub v1.6.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.6.0/ibm-power_aix-1.6.0.tar.gz


Version 1.5.1
-------------
Notes
  * Various customer defects from public repository are fixed. 
  * Fixed broken download link for flrtvc module.
  * Added quorum to lvg module.
  * Fix for filesystem module which ignored attributes parameter for NFS filesystems.
  * Fix to be more strict on mount check.
  * Allow repository sources to be overridden for local mirrors, for yum.
  * Fix in suma module to prevent type comparison error in case the metadata file that is being searched does not specify an SP version.
  * Fix for idempotecy issue for installp module.
  * Updates to sanity tests.
  * Fixed python linting issue for various modules.

Availability
  * `Automation Hub v1.5.1`_
  * `Galaxy v1.5.1`_
  * `GitHub v1.5.1`_

.. _Automation Hub v1.5.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.5.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.5.1.tar.gz

.. _GitHub v1.5.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.5.1/ibm-power_aix-1.5.1.tar.gz


Version 1.5.0
-------------
Notes
  * New role, nim_alt_disk_migration, for automating AIX migration (upgrades) using nimadm ( Network Install Manager Alternate Disk Migration) utility.
  *  Information: https://github.com/IBM/ansible-power-aix/blob/dev-collection/roles/nim_alt_disk_migration/README.md
  * New module, nim_resource, to create, remove or display NIM resource objects such as lpp_source, spot, etc.
  * New enhanced nim module, with new option "show" to display NIM object information.
  * New module, tunables, for automating Kernel Tuning management of no, nfso, vmo, ioo, raso, and schedo.
  * New module, tunfile_mgnt, for automating Kernel Tuning using files with tuning parameter values: no, nfs, vmo, ioo, raso, and schedo.
  * Enhanced inventory for lpar_facts. Examples: facts for os level, inc_core_crypto, nxcrypto, processor type/implementation mode, and others.
  * Enhanced inventory for lpp_facts. Examples: facts for fixes (apar, SP, TL), version consistency (lppchk).
  * New module, chsec, for automating changes to attributes in the security stanza files.
  * Fix DNF bootstrap not to download the AIX Toolbox bundle if it exist in the controller.
  * Updates to sanity tests.

Availability
  * `Automation Hub v1.5.0`_
  * `Galaxy v1.5.0`_
  * `GitHub v1.5.0`_

.. _Automation Hub v1.5.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.5.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.5.0.tar.gz

.. _GitHub v1.5.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.5.0/ibm-power_aix-1.5.0.tar.gz


Version 1.4.1
-------------
Notes
  * Fix DNF bootstrap for AIX 7.3 in role power_aix_bootstrap role in supporting new AIX Linux toolbox changes.
  * Fix DNF bootstrap in role power_aix_bootstrap to run with Ansible Tower.
  * Fix devices module to support inet0 add/delete routes.
  * Fix installp module idempotency issue to show changes in case of at least one successful operation.
  * Fix flrtvc module messages if there are no interim fixes to install.
  * Fix flrtvc module to prevent failures after downloading compressed file fixes; there are no interim fixes to install.
  * Issue #184: Add missing file vioshc_dep_install.yml to the power_aix_vioshc role.
  * Fix user module idempotency issue by comparing current values to requested changes before executing any actions.


Availability
  * `Automation Hub v1.4.1`_
  * `Galaxy v1.4.1`_
  * `GitHub v1.4.1`_

.. _Automation Hub v1.4.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.4.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.4.1.tar.gz

.. _GitHub v1.4.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.4.1/ibm-power_aix-1.4.1.tar.gz


Version 1.4.0
-------------
Notes
  * Support for the new AIX 7.3 release.
  * Updates to multiple modules and roles to ensure python2/python3 compatibility.
  * Updates to the power_aix_bootstrap to install dnf on AIX 7.3.
  * Updates to the flrtc and nim_flrtvc modules to work with the new AIX toolsbox
    wget binary path: /opt/freeware/bin.
  * Multiple fixes to clean up ansible-lint and other sanity checks.
  * Fix issue #168. power_aix_bootstrap inventory_host variable problem.
  * Fix issue #157 for the mount.py module. Error while changing the state from mount to unmount while mounting/umounting for a NFSv4 filesytem.
  * Fix issue #151 for user.py. Fail to create/modify user if attribute "gecos" contains spaces.

Availability
  * `Automation Hub v1.4.0`_
  * `Galaxy v1.4.0`_
  * `GitHub v1.4.0`_

.. _Automation Hub v1.4.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.4.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.4.0.tar.gz

.. _GitHub v1.4.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.4.0/ibm-power_aix-1.4.0.tar.gz


Version 1.3.1
-------------
Notes
  * Fix issue #145: user module with non string attributes fails.
  * Fixes to pass sanity checks on Ansible minimum required version.

Availability
  * `Automation Hub v1.3.1`_
  * `Galaxy v1.3.1`_
  * `GitHub v1.3.1`_

.. _Automation Hub v1.3.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.3.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.3.1.tar.gz

.. _GitHub v1.3.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.3.1/ibm-power_aix-1.3.1.tar.gz


Version 1.3.0
-------------
Notes
  * Change Ansible support from 2.0 to 2.9.
  * smtctl: new module to enables/disable simultaneous MultiThreading mode.
  * backup: Fix idempotency issues. Add new force option to overwrite a backup. Better examples.
  * alt_disk: fix failure with no free disk available. issue #61.
  * devices: Fix idempotency issues. Other issues: #59, #98.
  * emgr: Fix idempotency issues.
  * filesystem: Fix idempotency issues. Other issues: #76. Other improvements.
  * lvg: Fix idempotency issues.
  * lvm_facts: Display volume groups that are deactivated or varied off.
  * lvol: Fix idempotency issues.Fix the wrong interpretation for attribute size (issue #72). Issue #100.
  *  - Add strip_size attribute.
  *  - Allow users to re-size (increase) logical volumes by using +<size><suffix>,
  *    where suffix can be B/M/K/G or a bigger size value.
  * nim: Add new attribute boot_client option to prevent nim from rebooting the client. Other fixes
  * user: Fix issue #110: modify attributes was not working.
  * flrtvc: Allows user to specify the protocol (ftp/http) to download fixes(issue #70).
  * mount: Fix proper checking for remote fs (issue #111)
  * group: Fix idempotency issues. (issue #69)
  * reboot: Fix issue #78
  * Readme: Requirement change to Ansible 2.9 or newer from Ansible 2.0

Availability
  * `Automation Hub v1.3.0`_
  * `Galaxy v1.3.0`_
  * `GitHub v1.3.0`_

.. _Automation Hub v1.3.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.3.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.3.0.tar.gz

.. _GitHub v1.3.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.3.0/ibm-power_aix-1.3.0.tar.gz


Version 1.2.1
-------------
Notes
  * Minor fixes for playbook demo_nim_viosupgrade.yml
  * Minor fixes for plugin reboot.py

Availability
  * `Automation Hub v1.2.1`_
  * `Galaxy v1.2.1`_
  * `GitHub v1.2.1`_

.. _Automation Hub v1.2.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.2.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.2.1.tar.gz

.. _GitHub v1.2.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.2.1/ibm-power_aix-1.2.1.tar.gz


Version 1.2.0
-------------
Notes
  * Refresh of patch management capability (Update recommended)
  * Fixes in nim_flrtvc and nim_backup modules for Python2 compatibility
  * Documenting RBAC authorizations per module
  * Quickstart documentation: user creation with RBAC authorization
  * use nim_exec() instead of calling c_rsh command directly in nim, nim_flrtvc, nim_suma
  * new playbook examples / improvements
  * aixpert: new module for AIXPert
  * alt_disk: new options for alt_disk_copy
  * backup: add restore and view operation for mksysb + playbook
  * bootlist: new module
  * inittab: new module
  * lpar_facts: new module
  * lvm_facts: new module
  * lvol: new module for logical volume management
  * mkfilt: new module
  * mktun: new module to manage IPsec manual tunnels
  * mpio: new module
  * nim: uniformize logging and message, add 'meta' and command returns
  * nim_backup: fix multithreading for simultaneous mksysb creation with NIM
  * nim_updateios: major fixes and improvements for cluster management
  * nim_updateios: fix cluster -list that returns 7 fields if not verbose not 21 fields
  * nim_vios_alt_disk: rework logging and result reporting
  * reboot: new module
  * suma: fix issue #40 (unpack return value calling suma_command())
  * user: improvement (issues #56 and #57 )

Availability
  * `Automation Hub v1.2.0`_
  * `Galaxy v1.2.0`_
  * `GitHub v1.2.0`_

.. _Automation Hub v1.2.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.2.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.2.0.tar.gz

.. _GitHub v1.2.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.2.0/ibm-power_aix-1.2.0.tar.gz

Version 1.1.2
-------------
Notes
  * Beta: preview of the lpar_facts module
  * Beta: preview of the lvm_facts module
  * Beta: preview of the bootlist module
  * mkfilt: use run_command with check_rc=True when appropriate
  * nim_upgradeios: module has been deprecated (use nim_viosupgrade)
  * nim_viosupgrade: fixes for altdisk and bosinst operations
  * new playbook to demo nim_viosupgrade
  * new roles for inetd and bootptab
  * documentation revisions for several modules

Availability
  * `Automation Hub v1.1.2`_
  * `Galaxy v1.1.2`_
  * `GitHub v1.1.2`_

.. _Automation Hub v1.1.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.1.2:
   https://galaxy.ansible.com/download/ibm-power_aix-1.1.2.tar.gz

.. _GitHub v1.1.2:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.1.2/ibm-power_aix-1.1.2.tar.gz

Version 1.1.1
-------------
Notes
  * Beta: preview of the lpp_facts module
  * nim_upgradeios: fixes
  * nim_viosupgrade: fixes/ cleanup
  * user: fix change_passwd_on_login
  * user: don't log parameters related to passwords
  * filesystem and other modules: use FQDN in examples

Availability
  * `Automation Hub v1.1.1`_
  * `Galaxy v1.1.1`_
  * `GitHub v1.1.1`_

.. _Automation Hub v1.1.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.1.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.1.1.tar.gz

.. _GitHub v1.1.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.1.1/ibm-power_aix-1.1.1.tar.gz

Version 1.1.0
-------------
Notes
  * Refresh of patch management capability (Update recommended)
  * new modules: inittab, mkfilt
  * aixpert: new module for AIXPert
  * lvol: new module for logical volume management
  * alt_disk: new options for alt_disk_copy
  * backup: add restore and view operation for mksysb + playbook
  * nim_backup: fix multithreading for simultaneous mksysb creation with NIM
  * nim_updateios: major fixes and improvements for cluster management
  * nim_updateios: fix cluster -list that returns 7 fields if not verbose not 21 fields
  * suma: fix issue #40 (unpack return value calling suma_command())

Availability
  * `Automation Hub v1.1.0`_
  * `Galaxy v1.1.0`_
  * `GitHub v1.1.0`_

.. _Automation Hub v1.1.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.1.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.1.0.tar.gz

.. _GitHub v1.1.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.1.0/ibm-power_aix-1.1.0.tar.gz

Version 1.0.2
-------------
Notes
  * Includes Ansible Roles for bootstrap (yum/python) and VIOS health checker (early release)
  * NIM backup module (early release)
  * Filesystem module (early release)
  * Minor fixes for NIM updateios
  * Minor fixes for mount module

Availability
  * `Automation Hub v1.0.2`_
  * `Galaxy v1.0.2`_
  * `GitHub v1.0.2`_

.. _Automation Hub v1.0.2:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.0.2:
   https://galaxy.ansible.com/download/ibm-power_aix-1.0.2.tar.gz

.. _GitHub v1.0.2:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.0.2/ibm-power_aix-1.0.2.tar.gz

Version 1.0.1
-------------
Notes
  * Improvements to FLRTVC patch reporting

Availability
  * `Automation Hub v1.0.1`_
  * `Galaxy v1.0.1`_
  * `GitHub v1.0.1`_

.. _Automation Hub v1.0.1:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.0.1:
   https://galaxy.ansible.com/download/ibm-power_aix-1.0.1.tar.gz

.. _GitHub v1.0.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.0.1/ibm-power_aix-1.0.1.tar.gz

Version 1.0.0
-------------
Notes
  * Official release of patch management capability
  * Update recommended

Availability
  * `Automation Hub v1.0.0`_
  * `Galaxy v1.0.0`_
  * `GitHub v1.0.0`_

.. _Automation Hub v1.0.0:
   https://cloud.redhat.com/ansible/automation-hub/ibm/power_aix

.. _Galaxy v1.0.0:
   https://galaxy.ansible.com/download/ibm-power_aix-1.0.0.tar.gz

.. _GitHub v1.0.0:
   https://github.com/IBM/ansible-power-aix/releases/download/v1.0.0/ibm-power_aix-1.0.0.tar.gz

Version 0.4.2
-------------
Notes
  * Minor bug fixes for flrtvc and nim modules

Availability
  * `Galaxy v0.4.2`_
  * `GitHub v0.4.2`_

.. _Galaxy v0.4.2:
   https://galaxy.ansible.com/download/ibm-power_aix-0.4.2.tar.gz

.. _GitHub v0.4.2:
   https://github.com/IBM/ansible-power-aix/releases/download/v0.4.2/ibm-power_aix-0.4.2.tar.gz

Version 0.4.1
-------------
Notes
  * Initial beta release of IBM Power Systems AIX collection, referred to as power_aix

Availability
  * `GitHub v0.4.1`_

.. _GitHub v0.4.1:
   https://github.com/IBM/ansible-power-aix/releases/download/v0.4.1/ibm-power_aix-0.4.1.tar.gz



