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

- **Works:** loaded into SRAM over WiFi, the HDMI output shows the "Apple //e" banner
  (ROM, video and the 16 bit SDRAM work).
- **Blocker: FPGA-Companion v2.2.8 crashes with this core.** The core reports core ID 0 and
  carries its OSD menu as XML (`src/misc/apple2_xml.hex`, served by `sysctrl.v`). Papilio's
  Companion v2.2.8 cannot read a menu from the core: with core ID 0 and no `/config.xml` on the SD
  card, `menu_init()` uses the legacy menu, `core_get_forms()`/`core_get_variables()` return NULL,
  and `menu.forms[...]`/`menu.vars[i]` dereference NULL, so the ESP32 panics about 7 s after
  every boot (`reset_reason=4 (PANIC)`), before its recovery server answers.
  Also `core_map_key()` returns 0 for unknown cores, so the keyboard would be dead too.
- MiSTle's FPGA-Companion (e.g. `fe86adb`) has what is missing: `sys_get_config()`
  (`SPI_SYS_READ_CFG`, gzip via `puff.c`) with a fallback in `main.c`, raw HID key codes, and
  no legacy-menu crash.
- **Recovery:** power-cycle the board (the FPGA reloads its flash core). Loading this core to
  SRAM only; nothing was written to flash.

## Next steps (options)

1. Port MiSTle's "menu XML from the core" + raw keyboard path into Papilio FPGA-Companion,
   and guard `menu_init()` against NULL forms (fixes this crash for any unknown core).
2. Quicker test without firmware changes: an Apple II `config.xml` on the SD card root
   (Companion v2.2.8 reads `/config.xml` for core ID 0; not yet checked that its XML parser accepts
   `src/misc/apple2.xml`); the keyboard still needs a Companion change.
