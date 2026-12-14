#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
__metaclass__ = type


DOCUMENTATION = r'''
---
author:
- AIX Development Team (@pbfinley1911)
module: reboot
short_description: Reboot AIX machines.
description:
- Reboot a machine and validate by running a test command once the system comes back up.
- The reboot is started in the background with C(shutdown -Fr), so the task does not wait on the shutdown itself.
- A reboot is confirmed only when the boot time reported by C(who -b) changes, after which I(test_command) is run.
- If the boot time does not change within I(reboot_timeout), for example because C(/etc/rc.shutdown) or a subsystem
  stop hangs, the task fails with C(rebooted=false).
version_added: '1.1.0'
requirements:
- Python >= 3.6
- 'Privileged user with authorization: B(aix.system.boot.shutdown)'
- In ansible.cfg file, ensure that ssh_args are properly set, so that ssh connection does not end up in a hang.
  For example, ssh_args = -o ForwardAgent=yes -o ControlPersist=30m -o ServerAliveInterval=45 -o ServerAliveCountMax=10
options:
  pre_reboot_delay:
    description:
      - Seconds to wait on the Ansible controller before the reboot command is issued.
    type: int
    default: 0
  post_reboot_delay:
    description:
      - Seconds to wait after the reboot command is issued, before validation starts.
      - This wait is not counted in I(reboot_timeout).
    type: int
    default: 0
  reboot_timeout:
    description:
      - Maximum seconds to wait, after I(post_reboot_delay), for the machine to shut down, boot again
        (detected by a change in the C(who -b) boot time) and respond to I(test_command).
      - To put a limit on the whole task, including any hang of a single command, also set the task
        level C(timeout) keyword.
    type: int
    default: 300
  test_command:
    description:
      - Command to run on the rebooted host to validate system running status.
    type: str
    default: whoami
'''

EXAMPLES = r'''
- name: "Reboot a machine"
  ibm.power_aix.reboot:
    pre_reboot_delay: 20
    post_reboot_delay: 20
    reboot_timeout: 300

- name: "Reboot a machine, with a limit on the whole task"
  ibm.power_aix.reboot:
    post_reboot_delay: 60
    reboot_timeout: 900
    test_command: "uptime"
  timeout: 1200
'''

RETURN = r'''
msg:
    description: The execution message.
    returned: always
    type: str
    sample: 'System has been rebooted SUCCESSFULLY'
rebooted:
    description: Whether the machine went down for the reboot.
    returned: always
    type: bool
    sample: true
elapsed:
    description: Time taken by the task.
    returned: always
    type: str
    sample: '412 sec'
'''
