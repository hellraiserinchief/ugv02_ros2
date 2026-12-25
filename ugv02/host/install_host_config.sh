#!/usr/bin/env bash
# Install the TX2 host configuration for the UGV02 rover (run on the TX2 host,
# not in the container):
#   * udev rules: /dev/ugv_esp32 and /dev/rplidar symlinks, ModemManager and
#     gpsd ignore, lidar motor stopped on plug-in (ugv02-lidar-motor)
#   * docker.service drop-in: wait for the /mnt/ssd mount before starting
#   * ugv02-oled.service: the TX2 status OLED (boot checklist, IP, power, alerts)
#   * ugv02-rover.service: starts the rover container at boot (enabled, not
#     started now; sudo systemctl start ugv02-rover to start it straight away)
#
#   sudo ./ugv02/host/install_host_config.sh
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "run with sudo: sudo $0" >&2
  exit 1
fi

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"

install -m 0755 "$HERE/../../src/ugv02_bringup/ugv02_bringup/lidar_motor.py" /usr/local/sbin/ugv02-lidar-motor
install -m 0644 "$HERE/99-ugv02-devices.rules" /etc/udev/rules.d/99-ugv02-devices.rules
udevadm control --reload-rules
# Re-run the rules for the two rover devices only (if plugged in).
udevadm trigger --action=add --subsystem-match=tty --property-match=ID_VENDOR_ID=1a86
# "change", not "add": refreshes the symlink and gpsd override without the
# plug-in RUN that stops the lidar motor.
udevadm trigger --action=change --subsystem-match=tty --property-match=ID_VENDOR_ID=10c4
echo "udev rules installed (rerun this script after changing lidar_motor.py)"

install -d /etc/systemd/system/docker.service.d
install -m 0644 "$HERE/docker-wait-for-ssd.conf" /etc/systemd/system/docker.service.d/wait-for-ssd.conf
systemctl daemon-reload
echo "docker drop-in installed (takes effect from the next boot; no restart needed)"

# Status OLED: a copy of the ROS-free display code, run by systemd with the
# host's Python 3.6. Rerun this script after changing src/ugv02_display.
rm -rf /usr/local/lib/ugv02/ugv02_display
install -d /usr/local/lib/ugv02/ugv02_display
install -m 0644 "$HERE"/../../src/ugv02_display/ugv02_display/*.py /usr/local/lib/ugv02/ugv02_display/
install -d /run/ugv02
install -m 0644 "$HERE/ugv02-oled.service" /etc/systemd/system/ugv02-oled.service
systemctl daemon-reload
systemctl enable ugv02-oled.service
systemctl restart ugv02-oled.service
echo "ugv02-oled installed and (re)started: journalctl -u ugv02-oled to see its log"

# Rover container at boot. Enabled only: starting it here would clash with a
# container you started by hand (both are named ugv02_ros2).
install -m 0644 "$HERE/ugv02-rover.service" /etc/systemd/system/ugv02-rover.service
systemctl daemon-reload
systemctl enable ugv02-rover.service
echo "ugv02-rover installed: starts at the next boot (sudo systemctl start ugv02-rover to start now)"

sleep 1
ls -l /dev/ugv_esp32 /dev/rplidar 2>/dev/null || echo "note: plug in the ESP32 / lidar to see the symlinks"
