# NanoApple2 on the Papilio Retrocade

Branch `retrocade` of Papilio-Retrocade/NanoApple2, forked from MiSTle-Dev/NanoApple2 `4977e04`
(release 1.5) on Dec 16 2026.

## Build

```
gw_sh ./build_retrocade.tcl      # Gowin 1.9.11.03 Education; output impl/pnr/nanoapple2_retrocade.{fs,bin}
```

The top `src/tang/retrocade/nanoapple2.vhd` is generated from the Tang Nano 20K top:

```
python scripts/port_retrocade_top.py src/tang/nano20k/nanoapple2.vhd src/tang/retrocade/nanoapple2.vhd
```

Re-run it after merging a newer upstream; every edit is anchored and fails loudly if upstream changed.

| Piece | Retrocade version | Source |
|---|---|---|
| Device | GW2A-LV18PG256C8/I7 (Tang Primer 20K core) | |
| SDRAM | `src/sdram.v` (16 bit, MiSTer style module), wired like the Primer 25K top | already in upstream |
| PLL | `src/gowin_rpll/gowin_rpll_retrocade.vhd`: TN20K settings, DEVICE GW2A-18C | |
| Pins | `src/tang/retrocade/nanoapple2.cst` | C64Nano Retrocade pins (`95ab772`), clk renamed clk_in, MSPI removed |
| MCU | ESP32-S3 FPGA-Companion on the PMOD SPI pins only | |
| Removed | buttons, LED row, DualShock ports, BL616 UART/SPI | idle internal signals |

Build 1 (`9666f77`): 47% logic, no negative slack, clk28 Fmax 73 MHz.

## Board status (Dec 16 2026)

**Working** with FPGA-Companion branch `feature/core-xml-menu` (Papilio-Retrocade/FPGA-Companion,
`9c1b346` + `fdc6c95`, firmware `v2.2.8-2-gfdc6c95`):

- HDMI picture, the core's own OSD menu ("Nano Apple IIe": System, Storage, Settings), read from
  the core's `apple2_xml.hex`.
- Disk II: `dos33master.nib` (from `dos33/`) in Disk 0 boots DOS 3.3; `CATALOG` lists the disk.
- Keyboard: raw HID key passthrough (tested with the network keyboard: Return, letters, digits).
- The C64 core still works on the same firmware (built-in menu, keyboard).
- **SPI flash:** written to the FPGA's flash over WiFi (`flash_device_ota`, fpga_target flash,
  907418 bytes); the FPGA reconfigured from flash, Companion read the menu, DOS 3.3 boots.

Companion v2.2.8 does **not** work with this core: it has no menu-from-core support, so with core
ID 0 `menu_init()` dereferenced NULL forms and the ESP32 panicked about 7 s after every boot; its
keymap also sent no keys to unknown cores, and its 512-byte copier-header check cut the first 512
bytes off every .nib image (232960 bytes = 35 tracks * 6656). All three are fixed on that branch.

Notes:
- The core loads `.nib` disk images only (see README); convert .dsk with dsk2nib.
- The network keyboard's ASCII table is C64-oriented (some symbols map to C64 key positions);
  letters, digits and Return are right for the Apple.
- USB keyboard works (Companion in USB Host mode), including after a reboot from flash.
- Not yet tested: Bluetooth keyboard, gamepads, mouse, HDD (.hdv), Mockingboard audio,
  writing to disks, a cold power-up from flash.

## Games on the SD card

```
python scripts/games_to_sd.py <board-ip> <folder with .dsk/.nib files>
```

Converts DOS-order `.dsk` to `.nib` (`scripts/dsk2nib.py`, a Python port of `disk2nib/dsk2nib.c`,
byte-identical on `dos33/dos33master.dsk`) and uploads each image to `/roms/` with
FPGA-Companion's `/rom-load?...&insert=0`. Then pick it in the OSD: Storage, Disk 0.
`.po` (ProDOS order) and `.woz` images are not supported.

Tested (Dec 16, core running from SPI flash): Oregon Trail Disk 1 boots and is playable, with the
network keyboard and with a USB keyboard (Companion in USB Host mode). After inserting a
new disk, use OSD > Cold Reset, or `PR#6` at a `]` prompt.

## Open items

- The first word typed after a boot landed about 20 columns right of the `]` prompt twice
  (the command still ran); later lines were fine. Not explained yet.
- The Nano 20K top's DualShock gamepad ports (`ds_*`, `ds2_*`) were removed in this port. The Retrocade
  could wire a DualShock to the PMOD instead; that needs free PMOD pins next to the ESP32 SPI link and
  a pin assignment in `nanoapple2.cst`. Not done yet (noted from the episode 4 review, Dec 16 2026).
