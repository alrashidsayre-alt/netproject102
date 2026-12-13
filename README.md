# Networking 2: Automated Network (CRUD)

A Python tool that performs Create, Read, Update and Delete operations on Cisco
devices over SSH, using Netmiko. The devices run in EVE-NG (Community Edition)
inside Oracle VM VirtualBox. Device details live in `devices.yaml`, so nothing
is hard-coded in the Python source.

## Project files

| File | Purpose |
|---|---|
| `main.py` | Interactive CLI menu, device selection, delete confirmations |
| `crud_operations.py` | Connection handling and all Create / Read / Update / Delete functions |
| `devices.yaml` | Device inventory (name, device_type, host, username, password) |
| `requirements.txt` | Python packages that were used (see the Paramiko note below) |
| `backups/` | Timestamped running-config backups written by the Read > Backup option |

## Lab topology

All devices connect through Gi0/0 to the EVE-NG management cloud (Cloud0) on
the VirtualBox Host-Only network `192.168.56.0/24`.

| Device | Platform | Management interface | IP address |
|---|---|---|---|
| R1 | Cisco IOSv | GigabitEthernet0/0 | 192.168.56.11 |
| R2 | Cisco IOSv | GigabitEthernet0/0 | 192.168.56.12 |
| SW1 | Cisco IOSv-L2 | Vlan1 | 192.168.56.13 |

EVE-NG itself is reachable at `192.168.56.102`.

## Device preparation (done once, manually)

Each device needs a hostname, domain name, enable secret, a privilege-15 local
user, an RSA key, and SSH version 2 on the VTY lines:

```
hostname R1
ip domain-name lab.local
enable secret cisco123
username admin privilege 15 secret secret
interface GigabitEthernet0/0
 ip address 192.168.56.11 255.255.255.0
 no shutdown
crypto key generate rsa modulus 2048
ip ssh version 2
line vty 0 4
 transport input ssh
 login local
```

On SW1 the management address is on `interface vlan 1`. SW1 also needs
`ip routing` in global configuration for static routes to work.

Save with `write memory` on each device.

## Setup

1. In EVE-NG, open the `NetAuto_CRUD` lab and start R1, R2 and SW1 (one at a time).
2. Check that the devices answer: `ping 192.168.56.11`, `.12` and `.13`.
3. Create the environment and install the packages (Windows PowerShell):

```
python -m venv netauto-env
Set-ExecutionPolicy -Scope Process Bypass
.\netauto-env\Scripts\Activate.ps1
pip install netmiko pyyaml
pip install paramiko==3.4.0
```

**Paramiko note:** IOSv 15.8 only offers older SHA-1 key exchange algorithms.
Recent Paramiko releases no longer enable them, so the connection fails with
"Incompatible ssh peer (no acceptable kex algorithm)". Paramiko 3.4.0 works. pip
may print a warning that Netmiko prefers a newer Paramiko; this can be ignored.

## Running

```
python main.py
```

Menu overview:

| Menu | Options |
|---|---|
| 1. Create | Loopback interface with IP; static route; local admin user |
| 2. Read | Interface status; routing table; running-config backup |
| 3. Update | Interface description; interface IP and mask; interface up/down |
| 4. Delete | Loopback interface; static route; local user |

After choosing an action you enter its values, then pick the target devices
(for example `1,2`, or `A` for all). Every Create, Update and Delete saves the
configuration and then runs a show command to confirm the result. Delete
actions ask you to type `YES` first.

## Safe demo values

Use Loopback interfaces for the demo, for example:

- Loopback number `10`, IP `10.10.10.1`, mask `255.255.255.0`
- Static route `192.168.100.0 255.255.255.0 192.168.56.1`
- User `testuser` / `test123`

Do not change or shut down the management interfaces (Gi0/0 on R1 and R2,
Vlan1 on SW1). They carry the SSH session. The tool also refuses to delete the
account it is logged in with.

## Error handling

`connect()` catches `NetmikoTimeoutException` and `NetmikoAuthenticationException`
and prints a short message. A device that fails is skipped and the run continues
with the remaining devices.

## Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `no acceptable kex algorithm` | Paramiko too new for IOSv | `pip install paramiko==3.4.0` |
| Connection timed out | Node not started or still booting | Start the node in EVE-NG and wait a minute or two |
| `Pattern not detected` on a delete | Device asked a `[confirm]` question | Already handled in `delete_user()` |
| Execution policy error when activating the venv | PowerShell blocks scripts | `Set-ExecutionPolicy -Scope Process Bypass` |