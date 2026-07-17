"""Known TP-Link RE-series local web UI operations.

The IDs in this file were mapped from the RE315/RE300 local web UI. They are
kept as data instead of being embedded throughout the application so new models
can be added by editing one place.
"""

HTTP_CLIENT = {
    "00000": "FULL",
    "00001": "LOCK",
    "00002": "TIMEOUT",
    "00003": "PASSWORD_ERROR",
    "00004": "NORMAL",
    "00005": "INVALID",
    "00006": "PASSWORD_ILLEGAL_OR_UNAUTH",
}

FW_STATUS = {
    "0": "default",
    "1": "downloading",
    "2": "download_success",
    "3": "verify_success",
    "4": "checking",
    "5": "check_update_success",
    "11": "preparing",
    "20000": "download_failed",
    "20001": "verify_failed",
    "20002": "no_internet",
    "20003": "check_update_failed",
    "20004": "alloc_failed",
    "20005": "upgrading",
    "20006": "upgrade_failed",
    "20007": "upgrade_success",
}

FW_FINAL_STATUSES = {"5", "20000", "20001", "20002", "20003", "20004", "20006", "20007"}

MENU_READS = {
    "device-info": {"code": 2, "payload": "0|1,0,0", "desc": "model, firmware, hardware, product identifiers"},
    "system-base": {"code": 2, "payload": "1|1,0,0", "desc": "operation mode, device MACs, auth/key settings"},
    "capabilities": {"code": 2, "payload": "85|1,0,0", "desc": "supported modes/features"},
    "region-list": {"code": 2, "payload": "89|1,0,0", "desc": "country/region list"},
    "time-current": {"code": 2, "payload": "29|1,0,0", "desc": "current device time"},
    "time-settings": {"code": 2, "payload": "28|1,0,0", "desc": "timezone/NTP settings"},
    "dst": {"code": 2, "payload": "111|1,0,0", "desc": "daylight-saving settings"},
    "lan": {"code": 2, "payload": "4|1,0,0#1|1,0,0", "desc": "LAN IP, mask, gateway, DNS plus base system block"},
    "dhcp": {"code": 2, "payload": "8|1,0,0", "desc": "DHCP server settings"},
    "clients": {"code": 2, "payload": "13|1,0,0", "desc": "connected station/client table"},
    "wireless-2g": {"code": 2, "payload": "32|1,0,0", "desc": "2.4 GHz host/root wireless state"},
    "wireless-5g": {"code": 2, "payload": "32|2,0,0", "desc": "5 GHz host/root wireless state"},
    "wireless-security-2g": {"code": 2, "payload": "33|1,1,0", "desc": "2.4 GHz extended wireless/security state"},
    "wireless-security-5g": {"code": 2, "payload": "33|2,1,0", "desc": "5 GHz extended wireless/security state"},
    "wireless-all": {"code": 2, "payload": "32|1,0,0#32|2,0,0#33|1,1,0#33|2,1,0", "desc": "all wireless blocks"},
    "access-control": {"code": 2, "payload": "31|1,0,0#59|1,0,0#60|1,0,0", "desc": "access-control mode plus blacklist/whitelist tables"},
    "led": {"code": 2, "payload": "112|1,0,0#113|1,0,0", "desc": "LED on/off and LED night-mode schedule"},
    "wifi-coverage": {"code": 2, "payload": "32|1,0,0#32|2,0,0", "desc": "Wi-Fi power/coverage fields"},
    "power-schedule": {"code": 2, "payload": "115|1,0,0#29|1,0,0", "desc": "power schedule plus current time"},
    "high-speed": {"code": 2, "payload": "122|1,0,0", "desc": "high-speed mode/link state"},
    "cloud": {"code": 2, "payload": "68|1,0,0", "desc": "TP-Link cloud binding/login status"},
    "cloud-basic": {"code": 2, "payload": "65|1,0,0", "desc": "cloud/device legality block used before online firmware checks"},
    "online-upgrade": {"code": 2, "payload": "66|1,0,0", "desc": "online firmware check/download status block"},
    "firmware": {"code": 2, "payload": "0|1,0,0#65|1,0,0#66|1,0,0#120|1,0,0", "desc": "firmware/device info, cloud legality, online-upgrade state, auto-update"},
    "reboot-schedule": {"code": 2, "payload": "114|1,0,0", "desc": "scheduled reboot settings"},
    "admin": {"code": 2, "payload": "6|1,0,0", "desc": "local management/admin access settings"},
    "syslog": {"code": 2, "payload": "2|1,0,0#3|1,0,0", "desc": "system log entries and log config"},
    "usage-stats": {"code": 2, "payload": "126|1,0,0", "desc": "user-experience/usage-statistics settings"},
    "language": {"code": 2, "payload": "50|1,0,0", "desc": "language settings/list"},
}

MENU_OPS = {
    "main-device": {"code": 0, "payload": "main device -get", "desc": "plain device version summary"},
    "online-test": {"code": 0, "payload": "main onlineTest", "desc": "online/internet test status"},
    "firmware-check": {"code": 0, "payload": "main cloud -fw_checkFwVersion", "desc": "trigger TP-Link cloud firmware version check"},
    "emesh-status": {"code": 0, "payload": "wlan emesh get status", "desc": "EasyMesh status/type"},
    "emesh-enabled": {"code": 0, "payload": "wlan emesh get meshEnable", "desc": "EasyMesh enabled flag"},
    "wireless-mac-2g": {"code": 0, "payload": "wlan getWirelessMac 2g", "desc": "2.4 GHz wireless MAC"},
    "wireless-mac-5g": {"code": 0, "payload": "wlan getWirelessMac 5g", "desc": "5 GHz wireless MAC"},
    "wds-status-2g": {"code": 0, "payload": "wlan wdsstatus 2g", "desc": "2.4 GHz root-link status"},
    "wds-status-5g": {"code": 0, "payload": "wlan wdsstatus 5g", "desc": "5 GHz root-link status"},
    "root-rssi-2g": {"code": 0, "payload": "wlan getRootApRssi 2g", "desc": "2.4 GHz root AP RSSI/signal"},
    "root-rssi-5g": {"code": 0, "payload": "wlan getRootApRssi 5g", "desc": "5 GHz root AP RSSI/signal"},
    "channel-2g": {"code": 0, "payload": "wlan channel 2g", "desc": "2.4 GHz channel"},
    "channel-5g": {"code": 0, "payload": "wlan channel 5g", "desc": "5 GHz channel"},
    "lan-gateway-link": {"code": 0, "payload": "main lan -gwlinkstatus", "desc": "LAN gateway link status"},
    "high-speed-refresh": {"code": 0, "payload": "wlan highSpeed update_linkstatus", "desc": "refresh high-speed link state"},
}

GROUPS = {
    "devices": ["clients"],
    "status": ["device-info", "lan", "wireless-all", "high-speed", "clients"],
    "wifi": ["wireless-all"],
    "network": ["lan", "dhcp"],
    "time": ["time-current", "time-settings", "dst"],
    "system": ["device-info", "system-base", "capabilities", "firmware", "admin"],
    "firmware": ["firmware"],
    "access": ["access-control"],
    "led": ["led"],
    "power": ["power-schedule", "reboot-schedule"],
    "cloud": ["cloud"],
    "logs": ["syslog"],
    "usage": ["usage-stats"],
    "all": list(MENU_READS.keys()),
}

STATUS_OPS = [
    "online-test",
    "emesh-status",
    "emesh-enabled",
    "wireless-mac-2g",
    "wireless-mac-5g",
    "wds-status-2g",
    "wds-status-5g",
    "root-rssi-2g",
    "root-rssi-5g",
    "channel-2g",
    "channel-5g",
    "lan-gateway-link",
]
