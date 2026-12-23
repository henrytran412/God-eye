#!/bin/bash
# js.sh '<cmd>': one SSH call over the board's stable IPv6 link address (stdin passes through)
S=${GODEYE_SCRATCH:?set GODEYE_SCRATCH to a scratch folder holding these helpers}
[ -s $S/ifidx ] || powershell.exe -NoProfile -Command "(Get-NetAdapter | Where-Object { \$_.InterfaceDescription -match 'Remote NDIS' }).ifIndex" | tr -d '\r\n ' > $S/ifidx
exec /c/Windows/System32/OpenSSH/ssh.exe -6 -o "HostName=fe80::1%%$(cat $S/ifidx)" -o HostKeyAlias=192.168.55.1 -o BatchMode=yes -o ConnectTimeout=6 jetson "$1"
