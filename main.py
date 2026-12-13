import warnings
warnings.filterwarnings("ignore")

import sys
import yaml
from crud_operations import (
    load_devices,
    connect,
    create_loopback,
    create_static_route,
    create_user,
    show_interfaces,
    show_routes,
    backup_config,
    update_description,
    update_ip,
    update_state,
    delete_loopback,
    delete_static_route,
    delete_user,
)


def handle_backup(conn, device):
    print(f"Saved: {backup_config(conn, device['name'])}")


def handle_state(conn, device, interface, state):
    enable = state.strip().lower() == "up"
    print(update_state(conn, interface, enable))


def handle_delete_user(conn, device, username):
    if username == device["username"]:
        print("Refusing to delete the account used for this session")
        return
    print(delete_user(conn, username))


MENU = {
    "1": ("Create", [
        ("Create Loopback interface",
         [("number", "Loopback number: "), ("ip", "IP address: "), ("mask", "Subnet mask: ")],
         lambda conn, device, number, ip, mask: print(create_loopback(conn, number, ip, mask)), False),
        ("Create static route",
         [("network", "Network: "), ("mask", "Mask: "), ("next_hop", "Next hop: ")],
         lambda conn, device, network, mask, next_hop: print(create_static_route(conn, network, mask, next_hop)), False),
        ("Create admin user",
         [("username", "Username: "), ("password", "Password: ")],
         lambda conn, device, username, password: print(create_user(conn, username, password)), False),
    ]),
    "2": ("Read", [
        ("Show interface status", [],
         lambda conn, device: print(show_interfaces(conn)), False),
        ("Show routing table", [],
         lambda conn, device: print(show_routes(conn)), False),
        ("Backup running-config", [], handle_backup, False),
    ]),
    "3": ("Update", [
        ("Change interface description",
         [("interface", "Interface (e.g. GigabitEthernet0/1): "), ("description", "New description: ")],
         lambda conn, device, interface, description: print(update_description(conn, interface, description)), False),
        ("Change interface IP",
         [("interface", "Interface: "), ("ip", "New IP address: "), ("mask", "Subnet mask: ")],
         lambda conn, device, interface, ip, mask: print(update_ip(conn, interface, ip, mask)), False),
        ("Set interface up/down",
         [("interface", "Interface: "), ("state", "State (up/down): ")],
         handle_state, False),
    ]),
    "4": ("Delete", [
        ("Delete Loopback interface",
         [("number", "Loopback number: ")],
         lambda conn, device, number: print(delete_loopback(conn, number)), True),
        ("Delete static route",
         [("network", "Network: "), ("mask", "Mask: "), ("next_hop", "Next hop: ")],
         lambda conn, device, network, mask, next_hop: print(delete_static_route(conn, network, mask, next_hop)), True),
        ("Delete user",
         [("username", "Username to remove: ")],
         handle_delete_user, True),
    ]),
}


def choose_devices(devices):
    print("\nTarget devices:")
    for index, device in enumerate(devices, 1):
        print(f"  {index}. {device['name']} ({device['host']})")
    print("  A. All devices")
    choice = input("Select (e.g. 1,2 or A): ").strip().lower()
    if choice == "a":
        return devices
    selected = []
    for part in choice.split(","):
        part = part.strip()
        if part.isdigit() and 1 <= int(part) <= len(devices):
            selected.append(devices[int(part) - 1])
    return selected


def run_on_devices(devices, handler, inputs):
    for device in devices:
        print(f"\n===== {device['name']} ({device['host']}) =====")
        conn = connect(device)
        if conn is None:
            continue
        try:
            handler(conn, device, **inputs)
        except Exception as error:
            print(f"Operation failed: {error}")
        finally:
            conn.disconnect()


def run_action(devices, action):
    label, fields, handler, destructive = action
    inputs = {key: input(prompt).strip() for key, prompt in fields}
    targets = choose_devices(devices)
    if not targets:
        print("No valid devices selected")
        return
    if destructive:
        names = ", ".join(device["name"] for device in targets)
        if input(f"{label} on {names}. Type YES to confirm: ").strip() != "YES":
            print("Cancelled")
            return
    run_on_devices(targets, handler, inputs)


def submenu(devices, key):
    title, actions = MENU[key]
    while True:
        print(f"\n--- {title} ---")
        for index, action in enumerate(actions, 1):
            print(f"  {index}. {action[0]}")
        print("  0. Back")
        choice = input("Choose: ").strip()
        if choice == "0":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(actions):
            run_action(devices, actions[int(choice) - 1])
        else:
            print("Invalid choice")


def main():
    try:
        devices = load_devices()
    except FileNotFoundError:
        print("devices.yaml not found")
        sys.exit(1)
    except (yaml.YAMLError, KeyError):
        print("devices.yaml is not formatted correctly")
        sys.exit(1)

    while True:
        print("\n=== Network Automation: CRUD ===")
        for key, (title, _) in MENU.items():
            print(f"  {key}. {title}")
        print("  0. Exit")
        choice = input("Choose: ").strip()
        if choice == "0":
            print("Goodbye")
            break
        if choice in MENU:
            submenu(devices, choice)
        else:
            print("Invalid choice")


if __name__ == "__main__":
    main()