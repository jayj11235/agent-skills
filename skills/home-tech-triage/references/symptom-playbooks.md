# Everyday Symptom Playbooks

## 1. "Connected, No Internet"
1. **Check another device on the same Wi-Fi.**
   - If *all* devices fail: reboot the modem first (unplug 30 seconds, wait for lights to stabilize), then reboot the router.
   - If *only one* device fails: forget and rejoin the Wi-Fi network, or disable any active VPN/private relay temporarily.
2. **Check DNS vs. IP:** If direct IP checks succeed (`1.1.1.1`) but domain lookups fail (`example.com`), switch DNS on the device or router to `1.1.1.1` / `8.8.8.8`.

## 2. Slow Wi-Fi in One Room
1. Compare speed right next to the router vs. the problem room.
   - Slow next to router too → ISP line, modem, or router issue (test wired Ethernet if possible).
   - Fast next to router, slow in one room → signal attenuation (walls, appliances, distance). Prefer 2.4 GHz for range or reposition the router higher and away from cabinets/microwaves.

## 3. Printer Shows "Offline"
1. Confirm the printer and computer are on the **same Wi-Fi network** (not Guest Wi-Fi).
2. Power-cycle the printer and print its network status page to check its IP address.
3. On macOS/Windows, avoid deleting and reinstalling drivers first — check for a paused print queue or a changed DHCP IP address.

## 4. Computer Suddenly Very Slow
1. Check **free disk space** first — SSDs with under 10–15% free space slow down dramatically and break OS updates.
2. Check **uptime / pending restart** — many "mysterious" glitches clear after a true Restart (not Sleep or Shutdown with Fast Startup).
3. Inspect high-CPU/memory apps (Activity Monitor on macOS, Task Manager on Windows) before touching startup settings.
