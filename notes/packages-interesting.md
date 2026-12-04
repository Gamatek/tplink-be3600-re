# Embedded Packages & Services Inventory

Sources: `product_configs/be220v1/iplatform.config`, `packages/opensource/dropbear/`.

---

## 1. SSH Server (`dropbear`)

- `CONFIG_PACKAGE_dropbear=y` is enabled in `iplatform.config` (as well as `CONFIG_PACKAGE_libssh=y` and `CONFIG_PACKAGE_sshpass=y`).
- **Default Package Config (`etc/config/dropbear`)**:
  ```text
  config dropbear
      option PasswordAuth 'on'
      option RootPasswordAuth 'on'
      option Port '22'
      option SysAccountLogin 'off'
  ```
- **Init Script Behavior (`etc/init.d/dropbear`, `START=50`)**:
  - Checks `enable` UCI option (defaults to `1`).
  - Supports `PasswordAuth`, `RootPasswordAuth`, `RootLogin`, `Interface`, `Port`, `BannerFile`, `GatewayPorts`, and TP-Link's `SysAccountLogin` (appends `-C` when off). `RemoteSSH` is commented out in the script.
  - Host keys are generated via `/usr/bin/dropbearkey` and stored in `/etc/dropbear/`.
- **Applied Patches (`dropbear/patches/`)**:
  - `100-pubkey_path.patch`: forces `/etc/dropbear/authorized_keys` when `pw_uid == 0`
  - `110-change_user.patch`: skips `setgid`/`setuid` when `pw_gid`/`pw_uid == 0`
  - `120-openwrt_options.patch`: enables `DROPBEAR_SMALL_CODE`, disables `INETD_MODE`, `DO_MOTD`, `DROPBEAR_PASSWORD_ENV`
  - `500-set-default-path.patch`: sets `DEFAULT_PATH` to `/bin:/sbin:/usr/bin:/usr/sbin`
- Note: On retail firmware, Dropbear may be disabled at runtime via UCI/init overrides or blocked by firewall rules.

---

## 2. Vendor Debug, Management & Upgrade Stack

- `tddp`: TP-Link Device Debug Protocol (factory testing / calibration daemon)
- `tmp-server` & `tmpcliv2` / `libtmpv2`: TP-Link Management Protocol (used by Tether mobile app, OneMesh/EasyMesh, WPA3, guest network control)
- `uhttpd` (with OpenSSL TLS and `ubus` module) + `luci` / `webpages-svr`: Web administration backend
- `nvrammanager`: Firmware/NVRAM partition management
- `user-debug` (`CONFIG_PACKAGE_USER_DEBUG_only_paniclog=y`): Kernel panic logging
- `base-filesystem` scripts: includes `/sbin/sysdebug`, `/sbin/sysupgrade`, `/sbin/getfirm`, `/sbin/loadconfig`

---

## 3. Networking, VPN & DNS

- **Core Routing / Firewall**: `netifd`, `firewall`, `iptables`, `ip6tables`, `tc`, `dnsmasq`, `conntrack-tools`, `improxy`, `igmpproxy`, `radvd`, `ndppd`, `wide-dhcpv6-*`, `v6plus`, `ds-lite`, `6to4`
- **Broadcom Acceleration**: `iptables-mod-blog`, `iptables-mod-blogskip`, `iptables-mod-blogtg`
- **VPN**:
  - IPsec: `strongswan` (full charon + IKE/X509/UCI modules)
  - OpenVPN: `openvpn-openssl`, `openvpn-easy-rsa`, `openvpn-client`
  - Legacy: `accel-pptpd`, `pptpvpn-client`, `vpn-xl2tpd`, `l2tpipsecvpn-server`
- **Encrypted DNS**: `https-dns-proxy` (DoH), `stubby` (DoT), `getdns`

---

## 4. Security, Telemetry & Cloud Services

- **IDS / Content Filtering**: `snort` (`SNORT_SUPPORT_IPV6=y`, `libdaq`, `libdnet`, `libpcre`), `app-dpi` (`kmod-app-dpi`), `app-classifier`, `url-class`
- **HomeShield / Third-Party Engines**: `avira_security_split`, `avira_pay_decouple`, `kmod-avira_kctl`, `fing_support`, `homeshield_cloud_features_api`, `safethings`, `alexa`, `smart_home`
- **Cloud & Telemetry**: `libcloud-api`, `libcloud-https`, `cloud-report`, `telemetry`, `telemetry_bcm`, `sync-server`, `auto-upgrade`