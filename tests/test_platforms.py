import sys
import unittest
from unittest.mock import Mock, patch

from PySide6.QtNetwork import QHostAddress, QNetworkAddressEntry, QNetworkInterface

from printerpenguin import discovery


class AdapterTests(unittest.TestCase):
    def test_windows_networks_without_external_tools(self):
        flags = QNetworkInterface.InterfaceFlag
        active = flags.IsUp | flags.IsRunning

        def adapter(name, state, *addresses):
            device = Mock()
            device.humanReadableName.return_value = name
            device.flags.return_value = state
            entries = []
            for address in addresses:
                entry = QNetworkAddressEntry()
                entry.setIp(QHostAddress(address))
                entry.setPrefixLength(24)
                entries.append(entry)
            device.addressEntries.return_value = entries
            return device

        devices = [
            adapter("Inactive", flags.IsUp, "10.0.1.10"),
            adapter("Loopback", active | flags.IsLoopBack, "10.0.1.5"),
            adapter("Auto", active, "169.254.1.1"),
            adapter("Wi-Fi", active, "fe80::a", "192.168.10.5"),
            adapter("External", active, "203.0.113.1"),
        ]
        with patch.object(sys, "platform", "win32"), \
                patch.object(QNetworkInterface, "allInterfaces", return_value=devices), \
                patch.object(discovery.subprocess, "check_output") as run:
            found = discovery.interfaces()
        run.assert_not_called()
        self.assertEqual([n.device for n in found], ["Wi-Fi", "Auto"])
        self.assertEqual(str(found[0].scope()), "192.168.10.0/24")
