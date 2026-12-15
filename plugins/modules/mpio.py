#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2020- IBM, Inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function
ANSIBLE_METADATA = {'metadata_version': '1.1',
                    'status': ['preview'],
                    'supported_by': 'community'}

DOCUMENTATION = r'''
---
author:
- AIX Development Team (@pbfinley1911)
module: mpio
short_description: Returns information about MultiPath I/O capable devices and removes paths to them.
description:
- Returns information about MultiPath I/O capable devices.
- Unconfigures or deletes paths to a MultiPath I/O capable device by using the C(rmpath) command.
version_added: '1.1.0'
requirements:
- AIX >= 7.1 TL3
- Python >= 3.6
options:
  device:
    description:
    - Specifies the logical device name of the target device whose
      path information is to be returned.
    - With I(state=defined) or I(state=absent) it is the logical device name of the
      target device whose paths are to be removed (C(rmpath -l)). It is required.
    type: str
  parent:
    description:
    - Indicates the logical device name of the parent device whose
      paths are to be returned.
    - With I(state=defined) or I(state=absent) it qualifies the paths to be removed (C(rmpath -p)).
    type: str
  state:
    description:
    - C(query) returns information about the paths and does not change anything.
    - C(defined) unconfigures the matching paths. The path definitions are kept in the system.
      Paths that are not in the C(Defined) state are unconfigured.
    - C(absent) unconfigures, if necessary, and deletes the definitions of the matching paths (C(rmpath -d)).
    - Paths cannot be removed with this module when that would remove all paths to the device.
      The C(rmpath) command fails in that case and the module reports the failure. Use the M(ibm.power_aix.devices)
      module to unconfigure or remove the device itself.
    type: str
    choices: [ query, defined, absent ]
    default: query
    version_added: '2.4.0'
  connection:
    description:
    - Specifies the connection information that qualifies the paths to be removed (C(rmpath -w)).
    - Only valid with I(state=defined) or I(state=absent).
    type: str
    version_added: '2.4.0'
  path_id:
    description:
    - Specifies the path ID of the path to be removed (C(rmpath -i)).
    - Only valid with I(state=defined) or I(state=absent).
    type: int
    version_added: '2.4.0'
  force:
    description:
    - Forces the remove path operation to run on a locked device (C(rmpath -g)).
    - Only valid with I(state=defined) or I(state=absent).
    type: bool
    default: false
    version_added: '2.4.0'
notes:
- With I(state=defined) or I(state=absent) at least one of I(parent), I(connection) or I(path_id)
  must be specified together with I(device).
- The module supports check mode. With I(state=query) it is read-only and also runs in check mode.
'''

EXAMPLES = r'''
- name: Gather paths to all MultiPath I/O capable devices
  mpio:
  register: mpio_info
- name: Print the paths
  debug:
    var: mpio_info.mpio_facts.paths

- name: Unconfigure the path from scsi0 to hdisk1 at connection 5,0
  mpio:
    state: defined
    device: hdisk1
    parent: scsi0
    connection: "5,0"

- name: Unconfigure all paths from scsi0 to hdisk1
  mpio:
    state: defined
    device: hdisk1
    parent: scsi0

- name: Delete the path definition from scsi0 to hdisk1 at connection 5,0
  mpio:
    state: absent
    device: hdisk1
    parent: scsi0
    connection: "5,0"

- name: Delete the path with path ID 2 of hdisk1 on a locked device
  mpio:
    state: absent
    device: hdisk1
    path_id: 2
    force: true
'''

RETURN = r'''
msg:
    description: The execution message.
    returned: always
    type: str
    sample: "Successfully retrieved mpio facts. Check mpio_facts for more details."
cmd:
    description:
    - The command executed. With I(state=defined) or I(state=absent) it is the C(rmpath) command,
      or the one that would run in check mode.
    returned: always
    type: str
    sample: /usr/bin/manage_disk_drivers -l
rc:
    description: The command return code.
    returned: always
    type: int
stdout:
    description: The standard output of the command.
    returned: always
    type: str
stderr:
    description: The standard error of the command.
    returned: In case of error
    type: str
    sample: 'lspath: 0514-546 Invalid parameter - ansibleNegativeTest.'
matched_paths:
    description:
    - The paths that match I(device), I(parent), I(connection) and I(path_id) before the removal.
    returned: When I(state=defined) or I(state=absent)
    type: list
    elements: dict
    version_added: '2.4.0'
    sample: [{"name": "hdisk1", "parent": "scsi0", "connection": "5,0", "path_id": 1, "path_status": "Available"}]
mpio_facts:
  description:
  - Facts about paths to MultiPath I/O capable devices. Empty when I(state=defined) or I(state=absent).
  returned: always
  type: complex
  contains:
    mpio:
      description:
      - Contains information about drivers and paths.
      type: dict
      elements: dict
      contains:
        drivers:
          description:
          - Maps driver name to driver supported and selected options.
          returned: always
          type: dict
          elements: dict
          contains:
            option:
              description:
              - Option currently selected.
              returned: always
              type: str
            options:
              description:
              - Supported driver options.
              returned: always
              type: list
              elements: str
          sample:
            "drivers": {
                "IBMFlash": {
                    "option": "NO_OVERRIDE",
                    "options": [
                        "NO_OVERRIDE",
                        "AIX_AAPCM",
                        "AIX_non_MPIO"
                    ]
                }
            }
        paths:
          description:
          - Maps device name to parent devices and connections.
          returned: always
          type: dict
          elements: dict
          sample:
            "paths": {
                "hdisk0": {
                    "fscsi1": {
                        "500507680b215660,0": {
                            "path_id": 0,
                            "path_status": "Available",
                            "status": "Enabled"
                        },
                        "500507680b215661,0": {
                            "path_id": 1,
                            "path_status": "Available",
                            "status": "Enabled"
                        }
                    }
                }
            }
'''


from ansible.module_utils.basic import AnsibleModule
__metaclass__ = type


results = None


def gather_facts(module):
    paths = {}
    drivers = {}

    lspath_path = module.get_bin_path('lspath', required=True)
    cmd = [lspath_path, '-F', 'name:parent:connection:path_id:path_status:status']
    if module.params['device']:
        cmd += ['-l', module.params['device']]
    if module.params['parent']:
        cmd += ['-p', module.params['parent']]

    rc, stdout, stderr = module.run_command(cmd)
    results['stdout'] = stdout
    results['cmd'] = ' '.join(cmd)

    if rc:
        results['stderr'] = stderr
        results['rc'] = 1
        results['msg'] = f"The following command failed: {' '.join(cmd)}."
        if "0514-546" in stderr:
            results['msg'] += " Invalid device provided."
        module.fail_json(**results)

    for line in stdout.splitlines():
        fields = line.split(':')
        if len(fields) != 6:
            continue
        name = fields[0]
        if name not in paths:
            paths[name] = {}
        parent = fields[1]
        if parent not in paths[name]:
            paths[name][parent] = {}
        connection = fields[2]
        if connection not in paths[name][parent]:
            paths[name][parent][connection] = dict(path_id=int(fields[3]),
                                                   path_status=fields[4])
            if fields[5] != 'N/A':
                paths[name][parent][connection]['status'] = fields[5]

    manage_disk_drivers_path = module.get_bin_path('manage_disk_drivers')
    if not manage_disk_drivers_path:
        return dict(paths=paths, drivers=drivers)

    cmd = [manage_disk_drivers_path, '-l']

    rc, stdout, stderr = module.run_command(cmd)
    results['stdout'] = stdout
    results['cmd'] = ' '.join(cmd)

    if rc:
        results['stderr'] = stderr
        results['rc'] = 1
        results['msg'] = f"The following command failed: {' '.join(cmd)}"
        module.fail_json(**results)

    for line in stdout.splitlines():
        fields = line.split()
        if len(fields) != 3:
            continue
        if fields[0] == 'Device':
            continue
        driver = dict(option=fields[1])
        options = fields[2].split(',')
        driver['options'] = options
        drivers[fields[0]] = driver

    return dict(paths=paths, drivers=drivers)


def find_paths(module):
    """Returns the paths that match device, parent, connection and path_id."""
    lspath_path = module.get_bin_path('lspath', required=True)
    cmd = [lspath_path, '-F', 'name:parent:connection:path_id:path_status:status',
           '-l', module.params['device']]
    if module.params['parent']:
        cmd += ['-p', module.params['parent']]

    rc, stdout, stderr = module.run_command(cmd)
    results['stdout'] = stdout
    results['cmd'] = ' '.join(cmd)

    if rc:
        results['stderr'] = stderr
        results['rc'] = 1
        results['msg'] = f"The following command failed: {' '.join(cmd)}."
        if "0514-546" in stderr:
            results['msg'] += " Invalid device provided."
        module.fail_json(**results)

    matched = []
    for line in stdout.splitlines():
        fields = line.split(':')
        if len(fields) != 6:
            continue
        if module.params['connection'] and fields[2] != module.params['connection']:
            continue
        if module.params['path_id'] is not None and int(fields[3]) != module.params['path_id']:
            continue
        matched.append(dict(name=fields[0], parent=fields[1], connection=fields[2],
                            path_id=int(fields[3]), path_status=fields[4]))
    return matched


def remove_paths(module):
    state = module.params['state']

    if not module.params['device']:
        results['rc'] = 1
        results['msg'] = f"The device option is required when state is {state}."
        module.fail_json(**results)
    if not (module.params['parent'] or module.params['connection'] or module.params['path_id'] is not None):
        results['rc'] = 1
        results['msg'] = ("At least one of parent, connection or path_id is required together with device. "
                          "All paths to a device cannot be removed with this module.")
        module.fail_json(**results)

    matched = find_paths(module)
    results['matched_paths'] = matched

    if state == 'absent':
        pending = matched
    else:
        if not matched:
            results['rc'] = 1
            results['msg'] = "No path matches the specified device, parent, connection and path_id."
            module.fail_json(**results)
        pending = [path for path in matched if path['path_status'] != 'Defined']

    if not pending:
        results['msg'] = ("No matching path exists, nothing to remove." if state == 'absent'
                          else "All matching paths are already in the Defined state.")
        return

    rmpath_path = module.get_bin_path('rmpath', required=True)
    cmd = [rmpath_path]
    if state == 'absent':
        cmd.append('-d')
    if module.params['force']:
        cmd.append('-g')
    cmd += ['-l', module.params['device']]
    if module.params['parent']:
        cmd += ['-p', module.params['parent']]
    if module.params['connection']:
        cmd += ['-w', module.params['connection']]
    if module.params['path_id'] is not None:
        cmd += ['-i', str(module.params['path_id'])]
    results['cmd'] = ' '.join(cmd)

    if module.check_mode:
        results['changed'] = True
        results['msg'] = f"The following command would be run: {results['cmd']}"
        return

    rc, stdout, stderr = module.run_command(cmd)
    results['stdout'] = stdout
    results['stderr'] = stderr
    output = stdout + stderr

    if rc:
        results['rc'] = rc
        results['msg'] = f"The following command failed: {results['cmd']}."
        module.fail_json(**results)

    # rmpath may process only some of the paths, for example paths that are doing I/O
    if 'some paths' in output or 'no paths processed' in output:
        results['changed'] = 'some paths' in output
        results['rc'] = 1
        results['msg'] = f"Not all paths were processed by {results['cmd']}: {output.strip()}"
        module.fail_json(**results)

    results['changed'] = True
    results['msg'] = "Successfully " + ("deleted" if state == 'absent' else "unconfigured") + " the path(s)."


def main():
    global results
    module = AnsibleModule(
        argument_spec=dict(
            device=dict(type='str'),
            parent=dict(type='str'),
            state=dict(type='str', default='query', choices=['query', 'defined', 'absent']),
            connection=dict(type='str'),
            path_id=dict(type='int'),
            force=dict(type='bool', default=False)
        ),
        supports_check_mode=True
    )

    results = dict(
        changed=False,
        rc=0,
        msg='',
        cmd='',
        stdout='',
        stderr='',
        mpio_facts={},
    )

    if module.params['state'] != 'query':
        remove_paths(module)
        module.exit_json(**results)

    if module.params['connection'] or module.params['path_id'] is not None or module.params['force']:
        results['rc'] = 1
        results['msg'] = "The connection, path_id and force options are only valid when state is defined or absent."
        module.fail_json(**results)

    results['mpio_facts'] = gather_facts(module)
    results['msg'] = "Successfully retrieved mpio facts. Check mpio_facts for more details."
    results['ansible_facts'] = results['mpio_facts']
    module.exit_json(**results)


if __name__ == '__main__':
    main()
