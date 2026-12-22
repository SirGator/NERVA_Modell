#!/bin/sh
# Debian Live init-bottom hook for an isolated, unattended visual experiment.
set -eu
dest=${rootmnt:?}
mkdir -p "$dest/etc/X11/xorg.conf.d" "$dest/etc/xdg/autostart"
cat >"$dest/etc/X11/xorg.conf.d/90-nerva-idle.conf" <<'XORG'
Section "ServerFlags"
    Option "BlankTime" "0"
    Option "StandbyTime" "0"
    Option "SuspendTime" "0"
    Option "OffTime" "0"
EndSection
XORG
cat >"$dest/etc/xdg/autostart/light-locker.desktop" <<'LOCKER'
[Desktop Entry]
Type=Application
Name=Light Locker
Hidden=true
LOCKER
cat >"$dest/etc/xdg/autostart/xfce4-power-manager.desktop" <<'POWER'
[Desktop Entry]
Type=Application
Name=Xfce Power Manager
Hidden=true
POWER
