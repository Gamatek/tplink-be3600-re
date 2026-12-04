# Bootloader, Recovery & Security Analysis

Sources: `sdk.config`, `kernel.config`, `build/sec.mk`, `bootloaders/u-boot-2019.07/board/broadcom/bcmbca/`.

---

## 1. Boot Chain Overview

1. **Broadcom BootROM**
2. **ARM Trusted Firmware (`armtf`)**: Enabled via `BUILD_SECURE_MONITOR=y` (`SECURE_BOOT_ARCH=GEN3`)
3. **U-Boot 2019.07**: Enabled via `BUILD_UBOOT=y`
4. **Linux Kernel 4.19.294**: LZMA-compressed (`BUILD_NAND_KERNEL_LZMA=y`) + Pure UBI rootfs (`SquashFS` + `UBIFS`)

---

## 2. Secure Boot & Integrity Flags

### SDK Configuration (`sdk.config`)
```text
SECURE_BOOT_ARCH=GEN3
BUILD_SECURE_MONITOR=y
# BUILD_SECURE_OS is not set
```
- The Broadcom Turnkey / bootloader encryption flags seen in `build/sec.mk` (`SECURE_BOOT_TURNKEY`, `SECURE_BOOT_ENCRYPT_BTLDRS`, `SECURE_BOOT_PROCESS_FLD_OEM_COT`) are **not enabled** in `be220v1/sdk.config`.
- `targets/keys/` in the GPL tarball contains only Broadcom demonstration keys (`demo/`).

### Kernel Configuration (`kernel.config`)
- `CONFIG_SQUASHFS=y` (ZLIB and XZ)
- `CONFIG_CRYPTO_RSA=y`
- `CONFIG_STRICT_DEVMEM=y`
- `DM_VERITY`, `IMA`, and `EVM` are **not enabled**: the kernel does not verify cryptographic signatures on the SquashFS root filesystem at mount time.

### Firmware Image Wrapper vs. Hardware OTP
- Official `.bin` update packages are wrapped in a TP-Link Cloud container (`fw-type:Cloud`, RSA-2048 signed, high-entropy encrypted payload).
- Whether retail hardware units have Broadcom OTP fuses (`otp`/`sotp`) programmed at the factory remains **unconfirmed** until live U-Boot serial logs are captured over UART.

---

## 3. U-Boot 2019.07 Recovery Mechanisms

Inspection of `board/broadcom/bcmbca/` shows standard Broadcom recovery features compiled into the U-Boot tree:

- **Serial Early Abort Menu (`early_abort.c`)**:
  Supports console commands at early boot (when enabled):
  - `go`: continue boot
  - `ddr`: MCB override or DDR safe mode
  - `r`: boot fallback image; `1`: recovery
  - `bid`: ignore board ID check during boot
  - `lb <hex addr> <dec baudrate>`: load binary over Ymodem (`CONFIG_BCMBCA_EARLY_ABORT_LOADB`)
  - `jtag`: unlock JTAG (`CONFIG_BCMBCA_EARLY_ABORT_JTAG_UNLOCK`)
  - `wdt`: disable SPL watchdog
- **Reset Button HTTP Recovery (`reset_button.c` & `httpd/bcmbca_net.c`)**:
  - Holding the hardware reset button during boot can trigger a built-in U-Boot HTTP recovery server (`httpd_start`), configured in the reference code as:
    ```text
    setenv ipaddr 192.168.1.1; setenv netmask 255.0.0.0 ; sdk httpd_start ; sdk poll_bg
    ```
  - After flashing via HTTPD, `httpd_poll_post_process()` waits `3` seconds (`HTTPD_RESET_WAIT_SEC`) before resetting the device.
  - Note: TP-Link may customize the default recovery IP (e.g., `192.168.0.1`) or image validation logic in proprietary patches or U-Boot environment variables.