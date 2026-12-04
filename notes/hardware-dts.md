# Hardware & Device Tree Analysis (`BCM6764` / `96764REF1`)

Sources: `sdk.config`, `basic.config`, `kernel/dts/6764/6764.dtsi`, `kernel/dts/6764/96764REF1.dts`.

---

## 1. SoC & CPU Subsystem

- **SoC**: Broadcom `BCM6764` (`BRCM_CHIP=6764`, Rev `A0`, `compatible = "brcm,bcm96764"`)
- **CPU**: 4x ARM Cortex-A7 (`arm,cortex-a7`, 32-bit `arm_softfp`)
- **SMP / Power**: PSCI v0.2 via SMC (`cpu_on = <0x2>`, `cpu_off = <0x1>`, `cpu-release-addr = <0xff800568>`)
- **Interrupt Controller**: ARM Cortex-A7 GIC (`0x81001000`, `0x81002000`)
- **Clocks**:
  - `periph-osc`: `200 MHz` (`0xbebc200`)
  - `hsspi-pll`: `200 MHz` (`0xbebc200`)
  - `refclk50mhz`: `50 MHz` (`0x2faf080`)
- **Kernel Boot Arguments (`chosen/bootargs`)**:
  ```text
  coherent_pool=4M cpuidle_sysfs_switch pci=pcie_bus_safe isolcpus=3 console=ttyAMA0,115200 earlycon rootwait rng_core.default_quality=1024
  ```
  Note: CPU core 3 is isolated (`isolcpus=3`) for network/wireless packet processing.

---

## 2. Memory & Flash Storage

- **Reference DTS RAM**: `memory@00000000` -> `0x8000000` (`128 MiB`), with `/memreserve/ 0x0 0x108000`
  *(Note: actual retail RAM size is typically patched by U-Boot at boot time and should be verified on live hardware or PCB.)*
- **Reserved DMA Pool (`plat_rsvmem_uncached_device`)**:
  - `dt_reserved_dhd0`: `0xb00000` (`11 MiB`) reserved for Broadcom DHD wireless driver
- **Flash Controller & Layout**:
  - `sdk.config`: `BCM_FLASH_LAYOUT_OPTIONS="options_6764_nand"`, `BRCM_FLASH_BUILD_NAND=y`, `BUILD_NAND_IMG_BLKSIZE_128KB=y`
  - Partition scheme: **Pure UBI** (`BRCM_FLASH_NAND_LAYOUT_PUREUBI=y`), `SquashFS` over UBI (`BRCM_FLASH_NAND_ROOTFS_SQUBI=y`) + `UBIFS` (`BRCM_FLASH_NAND_ROOTFS_UBIFS=y`)
  - `spi-nand@0` on `brcm,bcmbca-hsspi` (max `100 MHz` / `0x5f5e100`): `status = "okay"`
  - `spi-nor@0`: `status = "disabled"`
  - Parallel `nand` (`brcm,brcmnand-v7.1`) and `sdhci` (`brcm,bcm63xx-sdhci`) nodes present (`status = "okay"`)

---

## 3. Networking & Switch Topology

- **Internal Switch (`sf2@200000`)**: `brcm,bcmbca-sf2` (`SF2_SW`)
  - `port_gphy` (port `0`): `gmii-direct` -> `phy_gphy` (`EGPHY` at MDIO `0x8`)
  - `port_sgmii0` (port `5`): `serdes` -> `phy_serdes0` (`10GAE`, `config-xfi = "2500Base-X"`)
  - `port_sgmii1` (port `6`): `serdes` -> `phy_serdes1` -> `phy_cascade1` (`EXT3` at MDIO `0x18`)
  - `port_imp` (port `8`): internal CPU management port
- **External Switch (`brcm,bcmbca-extsw`, `unit = 1`)**:
  - Connected via `extswsgmii_addr = <0x6>`, reset GPIO `0x18` (GPIO 24)
  - 4x Gigabit ports: `port_ext_gphy0`..`3` -> `phy_ext_gphy0`..`3` (`EGPHY` at MDIO `0x0`..`0x3`)
  - `port_ext_imp` (port `8`): management port

---

## 4. Wireless (Wi-Fi 7) & PCIe

- **Virtual PCIe (Integrated Radios)**:
  - `vpcie@0`: `brcm,bcm963xx-vpcie`, `coreid = 0`, `devid = 0x603b`, `linux,pci-domain = 0`
  - `vpcie@1`: `brcm,bcm963xx-vpcie`, `coreid = 1`, `devid = 0x6038`, `linux,pci-domain = 1`
- **Physical PCIe**:
  - `pcie@0`: `brcm,bcm963xx-pcie`, `coreid = 0`, `linux,pci-domain = 2`, power regulator `vreg-pcie0` on GPIO `0x1b` (GPIO 27)
- **UBUS Masters (`ubus_mst`)**: `BIU`, `PER`, `PCIE0`, `SPU`, `USB`, `SNP`, `WIFI0`, `WIFI1`, `MLO0`, `MLO1`

---

## 5. Peripherals, UART, LEDs, and Buttons

- **USB**: `usb_ctrl` (pins `0x42`, `0x43` / GPIO 66, 67) + `usb0_xhci` (`brcm,bcmbca-xhci`, USB 3.0)
- **Serial Interfaces**:
  - `serial0` (`/dev/ttyAMA0`, `arm,pl011`, `0x12000`): `115200n8`, RX = GPIO 64 (`0x40`), TX = GPIO 65 (`0x41`)
  - `serial1` (`0x13000`, `okay`): RX = GPIO 32 (`0x20`), TX = GPIO 2 (`0x2`)
  - `hs_serial0` (`0x10400`, `okay`): CTS/RTS/RX/TX = GPIO 14, 26, 11, 13 (`0x0e, 0x1a, 0x0b, 0x0d`)
- **LEDs (Reference DTS)**:
  - `WiFi_2` (`sw_parallel_led_5`, active low, GPIO 38 / `0x26`)
  - `WiFi_1` (`sw_parallel_led_10`, active low, GPIO 10 / `0x0a`)
  - `WPS` (`sw_parallel_led_28`, active low, GPIO 28 / `0x1c`)
- **Buttons (Reference DTS)**:
  - `reset_button`: external IRQ `0x27` (39), 5-second hold triggers factory reset
  - `ses_button`: external IRQ `0x0c` (12), short/long (3 s) press
- **Hardware Security & Watchdog**:
  - `otp` (`0x2800`), `sotp` (`0x5000`), `rng` (`iproc-rng200`, `0xb80`), `trng` (`bcmbca-trng`, `0x3800`)
  - `watchdog`: `brcm,bcm96xxx-wdt`, `timeout-sec = 80` (`0x50`)