# TP-Link Archer BE3600 (Wi-Fi 7) - Hardware and Firmware Research

> **Disclaimer**: This repository documents technical research and analysis conducted for educational purposes on personally owned hardware. Modifying firmware, opening the enclosure, or performing hardware modifications may void the manufacturer's warranty and render the device inoperable.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Analyzed Sources](#analyzed-sources)
3. [Hardware Architecture](#hardware-architecture)
4. [Software Architecture](#software-architecture)
5. [Official Firmware Analysis (.bin)](#official-firmware-analysis-bin)
6. [Security, Bootloader, and OpenWrt Feasibility](#security-bootloader-and-openwrt-feasibility)
7. [Repository Structure](#repository-structure)
8. [Progress and Next Steps](#progress-and-next-steps)

---

## Project Overview

This repository documents the reverse engineering and architectural analysis of the **TP-Link Archer BE3600 (Dual-Band Wi-Fi 7)** router in order to:
- Accurately identify the hardware platform (SoC, flash storage, networking, radio subsystems, and serial interfaces).
- Document the embedded software stack (vendor SDK, Linux kernel, bootloader, and included system packages).
- Analyze the format, encryption, and signature mechanisms of official firmware updates.
- Evaluate the technical feasibility of obtaining low-level system access or running third-party firmware (such as OpenWrt).

---

## Analyzed Sources

| Artifact | Exact Reference |
| :--- | :--- |
| **Vendor GPL Archive** | `GPL_Archer_BE3600v2.20` (internal product profile: `be220v1`, `SOFTWARE_VERSION="V1.0.1P1"`) |
| **Official Firmware Image** | `be220v1-be230v2-be3600ProJP-all-up-ver1-3-5-P1[20260812-rel8951]_2048_signed_2026-08-11_19.46.56.bin` |

**Hardware Family Note:** Both the official firmware filename and the GPL archive indicate that the **Archer BE220 v1**, **Archer BE230 v2**, **Archer BE3600 v2.20**, and **BE3600 Pro (JP)** share the same unified software base (`be220v1`).

---

## Hardware Architecture

The specifications below are extracted from `sdk.config`, `basic.config`, `6764.dtsi`, and the reference Device Tree `96764REF1.dts`. See [notes/hardware-dts.md](notes/hardware-dts.md) for the full pinmux, clock, and peripheral breakdown.

### Core Specifications

| Component | Technical Detail |
| :--- | :--- |
| **SoC** | Broadcom **BCM6764** (`BRCM_CHIP=6764`, Rev `A0`, `compatible = "brcm,bcm96764"`) |
| **Reference Board / SDK Profile** | `BRCM_BOARD_ID="96764REF1"`, SDK profile `TP6764` |
| **Processor (CPU)** | Quad-core **ARM Cortex-A7** 32-bit (`arm_softfp` / `armsfp`), SMP managed via PSCI SMC |
| **CPU Core Allocation** | Core 3 isolated at the kernel level (`isolcpus=3`) for network / Wi-Fi offloading |
| **Memory (RAM)** | `0x8000000` (128 MiB) in the reference DTS *(actual retail RAM size to be confirmed on live hardware, typically patched dynamically by U-Boot)* |
| **Flash Storage** | **SPI-NAND** (`spi-nand@0` on `brcm,bcmbca-hsspi` controller, up to 100 MHz); `spi-nor@0` disabled |
| **Flash Layout** | `options_6764_nand`, 128 KB erase blocks (`BUILD_NAND_IMG_BLKSIZE_128KB=y`), **Pure UBI** (`SquashFS` over UBI + `UBIFS`) |
| **Internal Switch** | Broadcom StarFighter 2 (`sf2@200000`, `brcm,bcmbca-sf2`) with internal EGPHY and 2x 10GAE SerDes lanes (`phy_serdes0` set to `2500Base-X`, `phy_serdes1` connected to external switch/PHY) |
| **External Switch** | `brcm,bcmbca-extsw` (`SF2_SW`, reset GPIO `0x18`) driving 4x Gigabit PHYs (`phy_ext_gphy0` through `phy_ext_gphy3`) |
| **Wi-Fi 7 Subsystem** | Dual integrated radios via virtual PCIe (`vpcie@0` `devid=0x603b`, `vpcie@1` `devid=0x6038`), UBUS masters `WIFI0`, `WIFI1`, `MLO0`, `MLO1`, plus 1x physical PCIe controller (`pcie@0`). Reserved DHD DMA memory: 11 MiB (`0xb00000`) |
| **USB** | USB 3.0 xHCI controller (`usb0_xhci`, `brcm,bcmbca-xhci`) enabled |
| **Hardware Security / Misc** | `otp`, `sotp` (`brcm,skp`), `rng` (`iproc-rng200`), `trng` (`bcmbca-trng`), hardware Watchdog (80 s) |

### Serial Interface (UART)

According to the `chosen`, `serial0`, and `pinctrl` nodes in `96764REF1.dts`:

- **Primary Console Port**: `serial0` (`arm,pl011` / `/dev/ttyAMA0`)
- **Serial Parameters**: `115200 baud, 8N1` (`stdout-path = "serial0:115200n8"`)
- **SoC Pinmux (`pinctrl`)**:
  - `uart0_sdin` (RX): GPIO 64 (`0x40`)
  - `uart0_sdout` (TX): GPIO 65 (`0x41`)
- **Kernel Command Line (`bootargs`)**:
  ```text
  coherent_pool=4M cpuidle_sysfs_switch pci=pcie_bus_safe isolcpus=3 console=ttyAMA0,115200 earlycon rootwait rng_core.default_quality=1024
  ```

---

## Software Architecture

### Toolchain and Base OS

| Layer | Detail |
| :--- | :--- |
| **Broadcom SDK** | `bcm504L04` (`bcm963xx_router`) |
| **Toolchain** | `crosstools-arm_softfp-gcc-10.3-linux-4.19-glibc-2.32-binutils-2.36.1` (`arm-buildroot-linux-gnueabi`) |
| **Bootloader** | ARM Trusted Firmware (`armtf`, `BUILD_SECURE_MONITOR=y`) + **U-Boot 2019.07** |
| **Linux Kernel** | **4.19.294** (LZMA-compressed, SquashFS ZLIB/XZ support, `CONFIG_STRICT_DEVMEM=y`, `CONFIG_CRYPTO_RSA=y`) |
| **Userspace** | **TP-Link Iplatform** built on top of **OpenWrt** (`uci`, `ubus`, `netifd`, `uhttpd`, `luci`, `busybox`, `opkg`, `hotplug2`) |

### Notable Enabled Packages (`iplatform.config`)

Although the web administration interface is heavily restricted, the underlying firmware image builds a wide range of networking, diagnostic, and security services. See [notes/packages-interesting.md](notes/packages-interesting.md) and [logs/enabled-packages.txt](logs/enabled-packages.txt) for details.

- **Networking, Routing, and Firewall**: `netifd`, `firewall`, `iptables` / `ip6tables` (with Broadcom `blog` / `blogskip` acceleration modules), `tc`, `dnsmasq`, `radvd`, `ndppd`, `miniupnpd`, `conntrack-tools`, `iperf`.
- **VPN and Encrypted DNS**: `strongswan` (IPsec), `openvpn-openssl`, `accel-pptpd`, `vpn-xl2tpd`, `https-dns-proxy` (DoH), `stubby` (DoT).
- **Administration, Access, and Debugging**:
  - `dropbear`: SSH server compiled into the firmware. Its package default configuration (`etc/config/dropbear`) sets `Port '22'`, `PasswordAuth 'on'`, `RootPasswordAuth 'on'`, and a TP-Link custom option `SysAccountLogin 'off'`.
  - `uhttpd` (OpenSSL TLS + `ubus` module), `tddp` (TP-Link Device Debug Protocol), `tmp-server` / `tmpcliv2` (Tether/Cloud management protocol), `nvrammanager`, `user-debug` (`only_paniclog`).
- **Third-Party Security, Mesh, and Telemetry**: `snort` (with IPv6 support), `avira_security_split`, `fing_support`, `homeshield_cloud_features_api`, `safethings`, `app-dpi`, `tp-easymesh`, `meshd`, `telemetry`, `telemetry_bcm`, `cloud-report`.
- **Wi-Fi Driver**: `kmod-brcm-wl` (proprietary Broadcom wireless driver).

---

## Official Firmware Analysis (.bin)

### Binary Header (`hexdump -C`)

Inspecting the first bytes of `be220v1-be230v2-be3600ProJP-all-up-ver1-3-5-P1...bin` (logged in [logs/header-hexdump.txt](logs/header-hexdump.txt) and parsed via [scripts/parse_tplink_header.py](scripts/parse_tplink_header.py)) reveals a TP-Link Cloud firmware container:

```text
00000000  02 7a 40 85 f5 36 1e 69  46 7b 0d c3 5a 6e 4c ad  |.z@..6.iF{..ZnL.|
00000010  6c e6 a7 ce 66 77 2d 74  79 70 65 3a 43 6c 6f 75  |l...fw-type:Clou|
00000020  64 0a 00 00 00 00 00 00  00 00 00 00 00 00 00 00  |d...............|
...
00000110  00 00 02 00 aa 55 4c 5e  83 1f 53 4b a1 f8 f7 c9  |.....UL^..SK....|
00000120  18 df 8f bf 7d a1 55 aa  00 00 00 00 00 00 00 00  |....}.U.........|
00000130  b5 cb ba f7 6d b7 86 7f  88 74 0f 98 6a 5c b4 fb  |....m....t..j\..|
```

| Offset | Size | Interpretation |
| :--- | :--- | :--- |
| `0x0000 - 0x0003` | 4 bytes | Big-endian image size (`0x027a4085` = 41,566,341 bytes, approx. 41.5 MB) |
| `0x0004 - 0x0013` | 16 bytes | Checksum / hash digest (likely MD5) |
| `0x0014 - 0x0021` | 14 bytes | ASCII tag `fw-type:Cloud\n`, null-padded up to `0x010F` |
| `0x0110 - 0x0127` | 24 bytes | Metadata / control block framed by `aa 55` and `55 aa` markers (`0x00000200`) |
| `0x0130 - EOF` | ~41.5 MB | Encrypted payload (RSA-2048 signature indicated by `_2048_signed` in filename) |

### Signature Scan and Entropy Analysis (`binwalk`)

Full output available in [logs/binwalk-firmware.txt](logs/binwalk-firmware.txt):

- **Signature Scan (`binwalk`)**: No plaintext Linux kernel, LZMA stream, or SquashFS filesystem detected. The two matches (`MySQL MISAM` at `0xEA44D6` and `JBOOT STAG` reporting an invalid 2.35 GB image size at `0x1D0DD51`) are typical false positives caused by high-entropy data.
- **Entropy Analysis (`binwalk -E -N`)**:
  ```text
  DECIMAL       HEXADECIMAL     ENTROPY
  --------------------------------------------------------------------------------
  0             0x0             Rising entropy edge (0.996948)
  ```
- **Conclusion**: The entire payload inside the official `.bin` update file is encrypted. Static extraction directly from the update binary is not possible without the decryption key. Additionally, TP-Link's final image packing/encryption scripts (`buildFs` and signing keys) are stripped from the public GPL archive.

---

## Security, Bootloader, and OpenWrt Feasibility

Detailed findings are documented in [notes/uboot-recovery.md](notes/uboot-recovery.md).

### Secure Boot and Integrity Verification Findings

1. **SDK Configuration (`sdk.config`)**:
   - `SECURE_BOOT_ARCH=GEN3` (hardware generation of the BCM6764 family) and `BUILD_SECURE_MONITOR=y` (ARM Trusted Firmware) are set.
   - Broadcom Secure Boot enforcement flags (`SECURE_BOOT_TURNKEY`, `SECURE_BOOT_ENCRYPT_BTLDRS`, and `SECURE_BOOT_PROCESS_FLD_OEM_COT`) are **not enabled** in `sdk.config`.
   - The `targets/keys/` directory in the GPL archive only contains Broadcom demonstration keys (`demo/`).
2. **Kernel Configuration (`kernel.config`)**:
   - `DM_VERITY`, `IMA`, and `EVM` are **not enabled**; the Linux kernel performs no cryptographic verification when mounting the `SquashFS` root filesystem.
3. **U-Boot 2019.07 Features**:
   - Includes Broadcom's serial `early_abort` menu (`board/broadcom/bcmbca/early_abort.c`) supporting fallback/recovery boot (`r - Boot Fallback; 1 - recovery`), DDR overrides, and Ymodem loading if enabled at compile time.
   - Includes a built-in HTTP recovery web server (`httpd_start` in `httpd/bcmbca_net.c`), triggered by holding the hardware Reset button during boot (`reset_button.c`).
4. **Hardware Unknown**: Whether production retail units have Broadcom OTP fuses (`otp`/`sotp`) blown at the factory can only be verified by inspecting live boot logs over the UART serial console.

### Mainline OpenWrt Feasibility

Porting **mainline OpenWrt** with functional **Wi-Fi 7** support to the Archer BE3600 is currently **not viable**:
- The **Broadcom BCM6764** SoC relies on proprietary wireless drivers (`kmod-brcm-wl` / DHD) tightly coupled to the Broadcom `5.04L.04` SDK and Linux kernel **4.19**.
- No open-source mainline Linux drivers exist for Broadcom Wi-Fi 7 (`802.11be` / MLO) radios.

Realistic paths for gaining advanced network control are therefore limited to:
- Inspecting and leveraging the existing vendor OS (TP-Link Iplatform / OpenWrt 4.19) if serial shell access or a flash dump is obtained.
- Deploying the BE3600 strictly as a **Wi-Fi 7 Access Point (AP Mode)** behind a dedicated open router (such as OpenWrt x86/MediaTek, MikroTik RouterOS, OPNsense, or VyOS).

---

## Repository Structure

```text
.
├── .gitignore                          # Excludes .bin files, extracted images, and GPL vendor archives
├── README.md                           # Main research documentation
├── logs/
│   ├── base-filesystem-files.txt       # File tree of TP-Link base-filesystem package
│   ├── binwalk-firmware.txt            # Signature scan and entropy analysis of official .bin
│   ├── enabled-packages.txt            # Active CONFIG_PACKAGE_* entries from iplatform.config
│   ├── header-hexdump.txt              # First 512 bytes of the official fw-type:Cloud header
│   ├── kernel-network-flags.txt        # Networking, netfilter, and wireless kernel config flags
│   └── sdk-config-active.txt           # Active Broadcom SDK configuration flags
├── notes/
│   ├── hardware-dts.md                 # BCM6764 SoC, switch, flash, and pinmux analysis (96764REF1.dts)
│   ├── packages-interesting.md         # Analysis of Dropbear, TDDP, VPN, Snort, and telemetry packages
│   └── uboot-recovery.md               # Secure Boot flags, kernel verification, and U-Boot recovery flow
└── scripts/
    └── parse_tplink_header.py          # Python parser for fw-type:Cloud headers and payload entropy
```

---

## Progress and Next Steps

- [x] Official `.bin` header and entropy analysis (`fw-type:Cloud`, RSA-2048, encrypted payload)
- [x] Header parser script (`scripts/parse_tplink_header.py`)
- [x] Acquisition and inventory of the `GPL_Archer_BE3600v2.20` (`be220v1`) source archive
- [x] Hardware identification via `sdk.config` and `96764REF1.dts` (Broadcom BCM6764, SPI-NAND Pure UBI, 2.5GbE/1GbE switch, UART0)
- [x] Inventory of embedded userspace packages (`dropbear`, `strongswan`, `openvpn`, `snort`, `tddp`, etc.)
- [x] Review of Secure Boot flags (`sdk.config`, `kernel.config`, `sec.mk`) and U-Boot recovery mechanisms
- [ ] Inspect `/etc/inittab` and `/lib/upgrade/platform.sh` inside `base-filesystem`
- [ ] Look up the device FCC ID and inspect internal PCB photos (physical UART header location and exact SPI-NAND / RAM chip markings)
- [ ] Analyze local web UI HTTP/JSON traffic to map exposed LuCI / `ubus` endpoints
- [ ] *(Optional - Hardware)* Connect a 3.3V USB-TTL adapter (`115200 8N1`) to `UART0` to capture live U-Boot logs, verify OTP fuse status, and check `early_abort` / serial console access