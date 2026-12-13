import os
import yaml
from datetime import datetime
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException


def load_devices(path="devices.yaml"):
    with open(path, "r") as file:
        data = yaml.safe_load(file)
    return data["devices"]


def connect(device):
    params = {key: value for key, value in device.items() if key != "name"}
    try:
        return ConnectHandler(**params)
    except NetmikoTimeoutException:
        print(f"[{device['name']}] Connection timed out")
    except NetmikoAuthenticationException:
        print(f"[{device['name']}] Authentication failed")
    except Exception as error:
        print(f"[{device['name']}] Connection error: {error}")
    return None


def apply_change(conn, commands, verify_command):
    conn.send_config_set(commands)
    conn.save_config()
    output = conn.send_command(verify_command)
    return output if output.strip() else "(no matching entries - removed)"


def create_loopback(conn, number, ip, mask):
    commands = [
        f"interface Loopback{number}",
        f"ip address {ip} {mask}",
        "no shutdown",
    ]
    return apply_change(conn, commands, "show ip interface brief")


def create_static_route(conn, network, mask, next_hop):
    commands = [f"ip route {network} {mask} {next_hop}"]
    return apply_change(conn, commands, "show running-config | include ip route")


def create_user(conn, username, password):
    commands = [f"username {username} privilege 15 secret {password}"]
    return apply_change(conn, commands, "show running-config | include username")


def show_interfaces(conn):
    return conn.send_command("show ip interface brief")


def show_routes(conn):
    return conn.send_command("show ip route")


def backup_config(conn, name):
    config = conn.send_command("show running-config")
    os.makedirs("backups", exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join("backups", f"{name}_{stamp}.txt")
    with open(path, "w") as file:
        file.write(config)
    return path


def update_description(conn, interface, description):
    commands = [f"interface {interface}", f"description {description}"]
    return apply_change(conn, commands, f"show interfaces {interface} | include Description")


def update_ip(conn, interface, ip, mask):
    commands = [f"interface {interface}", f"ip address {ip} {mask}"]
    return apply_change(conn, commands, "show ip interface brief")


def update_state(conn, interface, enable):
    action = "no shutdown" if enable else "shutdown"
    commands = [f"interface {interface}", action]
    return apply_change(conn, commands, f"show ip interface brief {interface}")


def delete_loopback(conn, number):
    commands = [f"no interface Loopback{number}"]
    return apply_change(conn, commands, "show ip interface brief")


def delete_static_route(conn, network, mask, next_hop):
    commands = [f"no ip route {network} {mask} {next_hop}"]
    return apply_change(conn, commands, "show running-config | include ip route")


def delete_user(conn, username):
    conn.config_mode()
    output = conn.send_command_timing(f"no username {username}")
    if "confirm" in output.lower():
        conn.send_command_timing("\n")
    conn.exit_config_mode()
    conn.save_config()
    return conn.send_command("show running-config | include username")