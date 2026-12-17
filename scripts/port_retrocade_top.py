"""Derive the Papilio Retrocade top from upstream NanoApple2's Tang Nano 20K top.

usage: python scripts/port_retrocade_top.py src/tang/nano20k/nanoapple2.vhd src/tang/retrocade/nanoapple2.vhd

Same approach as Papilio-Retrocade/C64Nano src/scripts/port_retrocade_top.py:
every edit asserts that its anchor occurs exactly once, so a changed upstream
file fails loudly instead of being half-ported.

Retrocade differences from the Tang Nano 20K:
- GW2A-18C (Tang Primer 20K core board), not the GW2AR-18C with on-chip SDRAM
- external 16 bit SDRAM (MiSTer style module) driven by src/sdram.v, wired
  like the Primer 25K top (sdram.v already serves the 25K/60K/138K builds)
- the ESP32-S3 FPGA-Companion on the PMOD SPI pins is the only MCU (no BL616)
- no buttons, no LED row, no DualShock ports, no BL616 UART
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in t else "\n"
t = t.replace("\r\n", "\n")
t = "\n".join(l.rstrip(" \t") for l in t.split("\n"))  # anchors ignore trailing blanks


def sub(old, new, count=1):
    global t
    old = "\n".join(l.rstrip(" \t") for l in old.split("\n"))
    n = t.count(old)
    assert n == count, f"anchor found {n}x (want {count}): {old[:70]!r}"
    t = t.replace(old, new)


# 1. header
sub("--  Nano Apple IIe for Tang Nano 20k\n",
    "--  Nano Apple IIe for Papilio Retrocade (GW2A-18C + ESP32-S3 companion,\n"
    "--  external 16 bit SDRAM). Derived from the Tang Nano 20k top.\n")

# 2. entity ports
sub("""    key_reset   : in std_logic; -- S2 button
    key_user    : in std_logic; -- S1 button
    leds_n      : out std_logic_vector(5 downto 0);
    -- onboard USB-C Tang BL616 UART
    uart_rx     : in std_logic;
    --uart_tx     : out std_logic;
    -- external hw pin UART
    --uart_ext_rx : in std_logic;
    --uart_ext_tx : out std_logic;
    -- monitor port
    bl616_mon_tx : out std_logic;
    -- SPI interface external uC
""", """    -- SPI interface external uC (ESP32-S3 FPGA-Companion)
""")
sub("""    -- SPI connection to onboard BL616
    spi_sclk    : in std_logic;
    spi_csn     : in std_logic;
    spi_dir     : out std_logic;
    spi_dat     : in std_logic;
    spi_irqn    : out std_logic;
""", "")
sub("""    -- "Magic" port names that the gowin compiler connects to the on-chip SDRAM
    O_sdram_clk  : out std_logic;
    O_sdram_cke  : out std_logic;
    O_sdram_cs_n : out std_logic;
    O_sdram_cas_n: out std_logic;
    O_sdram_ras_n: out std_logic;
    O_sdram_wen_n: out std_logic;
    IO_sdram_dq  : inout std_logic_vector(31 downto 0);
    O_sdram_addr : out std_logic_vector(10 downto 0);
    O_sdram_ba   : out std_logic_vector(1 downto 0);
    O_sdram_dqm  : out std_logic_vector(3 downto 0);
    -- Gamepad Dualshock P0
    ds_clk          : out std_logic;
    ds_mosi         : out std_logic;
    ds_miso         : in std_logic;
    ds_cs           : out std_logic;
    -- Gamepad DualShock P1
    ds2_clk       : out std_logic;
    ds2_mosi      : out std_logic;
    ds2_miso      : in std_logic;
    ds2_cs        : out std_logic
    );
""", """    -- external SDRAM (MiSTer style 16 bit module)
    O_sdram_clk     : out std_logic;
    O_sdram_cs_n    : out std_logic; -- chip select
    O_sdram_cas_n   : out std_logic; -- columns address select
    O_sdram_ras_n   : out std_logic; -- row address select
    O_sdram_wen_n   : out std_logic; -- write enable
    IO_sdram_dq     : inout std_logic_vector(15 downto 0); -- 16 bit bidirectional data bus
    O_sdram_addr    : out std_logic_vector(12 downto 0); -- 13 bit multiplexed address bus
    O_sdram_ba      : out std_logic_vector(1 downto 0); -- two banks
    O_sdram_dqm     : out std_logic_vector(1 downto 0) -- 16/2
    );
""")

# 3. former ports become internal signals with idle values
sub("architecture datapath of nanoapple2 is\n",
    "architecture datapath of nanoapple2 is\n"
    "-- Retrocade: no buttons, LEDs, BL616 UART or DualShock ports\n"
    "signal key_reset        : std_logic := '0';\n"
    "signal key_user         : std_logic := '0';\n"
    "signal uart_rx          : std_logic := '1';\n"
    "signal ds_clk, ds_mosi, ds_cs    : std_logic;\n"
    "signal ds2_clk, ds2_mosi, ds2_cs : std_logic;\n"
    "signal ds_miso          : std_logic := '1';\n"
    "signal ds2_miso         : std_logic := '1';\n")

# 4. SPI: the ESP32 companion is the only MCU
start = t.index("  -- BL616 console to hw pins for external USB-UART adapter\n")
end = t.index("  pmod_companion_intn <= spi_intn;\n") + len("  pmod_companion_intn <= spi_intn;\n")
t = t[:start] + """  -- Retrocade: the ESP32-S3 companion is the only MCU, always on the PMOD SPI
  spi_ext     <= '1';
  spi_io_din  <= pmod_companion_din;
  spi_io_ss   <= pmod_companion_ss;
  spi_io_clk  <= pmod_companion_clk;
  pmod_companion_dout <= spi_io_dout;
  pmod_companion_intn <= spi_intn;
""" + t[end:]

# 5. PLL: same 27 MHz -> 142.7 MHz settings, GW2A-18C device
sub("pll_inst: entity work.Gowin_rPLL_tn20k\n", "pll_inst: entity work.Gowin_rPLL_retrocade\n")

# 6. SDRAM: 16 bit sdram.v (as in the Primer 25K top) instead of the 32 bit on-chip controller
start = t.index("dram_inst: entity work.sdram port map(\n")
end = t.index("    aux        => aux              -- Write to MAIN or AUX RAM\n  );\n")
end += len("    aux        => aux              -- Write to MAIN or AUX RAM\n  );\n")
t = t[:start] + """  -- Retrocade: external 16 bit SDRAM, wired like the Primer 25K top
  O_sdram_clk <= not clk_sys;

  dram_inst : entity work.sdram port map(
    sd_data => IO_sdram_dq,    -- 16 bit bidirectional data bus
    sd_addr => O_sdram_addr,   -- 13 bit multiplexed address bus
    sd_dqm  => O_sdram_dqm,    -- two byte masks
    sd_cs   => O_sdram_cs_n,   -- a single chip select
    sd_ba   => O_sdram_ba,     -- two banks
    sd_we   => O_sdram_wen_n,  -- write enable
    sd_ras  => O_sdram_ras_n,  -- row address select
    sd_cas  => O_sdram_cas_n,  -- columns address select
    clk     => clk_sys,
    clkref  => CLK_2M,
    init_n  => pll_locked,     -- init signal after FPGA config to initialize RAM
    din     => ram_di,         -- 8bit data input from chipset/cpu
    addr    => ram_addr,       -- 25 bit byte address
    we      => ram_we,         -- cpu/chipset requests write
    dout    => DO,             -- Data from RAM (lo byte: MAIN RAM, hi byte: AUX RAM)
    aux     => aux             -- Write to MAIN or AUX RAM
  );
""" + t[end:]

# 7. no LED row
sub("  leds_n <= not leds;\n", "")

open(dst, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))
print("ok", dst)
