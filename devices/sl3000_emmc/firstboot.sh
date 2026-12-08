#!/bin/sh
# shellcheck shell=dash
# OpenWrt supplies these libraries; callbacks are invoked by config_foreach.
# shellcheck disable=SC1091,SC2317,SC2329

[ "$(cat /tmp/sysinfo/board_name)" = "sl,3000-emmc" ] || exit 1
# Preinit restores these archives before uci-defaults; S95done removes them later.
if [ -f /sysupgrade.tgz ] || [ -f /tmp/sysupgrade.tar ]; then
    logger -t sl3000-setup 'Preserved sysupgrade configuration; skipping setup defaults.'
    exit 0
fi
. /lib/functions.sh
. /lib/functions/system.sh

# WIFI_PASSWORD_INJECTED_HERE
: "${wifi_password:?Missing setup Wi-Fi password}"

uci set network.lan.ipaddr='192.168.21.1'
uci set network.lan.netmask='255.255.255.0'
uci set dhcp.lan.ignore='0'
uci set dhcp.lan.start='100'
uci set dhcp.lan.limit='150'
uci set dhcp.lan.leasetime='12h'
uci set system.@system[0].hostname='SL3000'
uci set system.@system[0].zonename='Asia/Shanghai'
uci set system.@system[0].timezone='CST-8'
uci set luci.main.lang='zh_cn'

# These packages stay installed but must not capture DNS or open ports at boot.
uci -q set passwall.@global[0].enabled='0'
uci -q set passwall.@global[0].acl_enable='0'
uci -q set openclash.config.enable='0'
uci -q set upnpd.config.enabled='0'
uci -q set upnpd.config.secure_mode='1'
# ucitrack registers LuCI apply triggers only for enabled non-procd services.
[ ! -x "/etc/init.d/passwall" ] || "/etc/init.d/passwall" enable
for service in passwall_server openclash tailscale miniupnpd; do
    [ ! -x "/etc/init.d/$service" ] || "/etc/init.d/$service" disable
done
for config in network dhcp system luci passwall openclash upnpd; do
    uci -q commit "$config"
done

# Mainline mt76 generates wireless sections after its drivers load.
/sbin/wifi config
radio_count=0
iface_count=0
base_mac=$(uci -q get network.lan.macaddr)
wifi_fallback_mac=0
for mac_file in /sys/class/ieee80211/phy*/macaddress; do
    [ -r "$mac_file" ] || continue
    phy_mac=""
    read -r phy_mac < "$mac_file" || true
    case "$phy_mac" in
        00:0[cC]:43:26:60:00|82:0[cC]:43:26:60:00)
            wifi_fallback_mac=1
            ;;
    esac
done
setup_radio() {
    local section="$1"
    local band
    radio_count=$((radio_count + 1))
    config_get band "$section" band
    uci set "wireless.$section.disabled=0"
    uci set "wireless.$section.country=CN"
    if [ "$band" = "5g" ]; then
        uci set "wireless.$section.channel=149"
        uci set "wireless.$section.htmode=HE80"
    fi
}
setup_iface() {
    local section="$1"
    local device band ssid
    iface_count=$((iface_count + 1))
    config_get device "$section" device
    band=""
    [ -z "$device" ] || config_get band "$device" band
    ssid="SL3000-Setup"
    [ "$band" = "5g" ] && ssid="SL3000-Setup-5G"
    uci set "wireless.$section.mode=ap"
    uci set "wireless.$section.network=lan"
    uci set "wireless.$section.ssid=$ssid"
    uci set "wireless.$section.encryption=sae-mixed"
    uci set "wireless.$section.key=$wifi_password"
    uci set "wireless.$section.disabled=0"
    # Only derive per-device AP MACs when mt76 fell back to the shared generic EEPROM.
    if [ "$wifi_fallback_mac" -eq 1 ] && [ -n "$base_mac" ]; then
        uci set "wireless.$section.macaddr=$(macaddr_add "$base_mac" "$((iface_count + 1))")"
    fi
}
config_load wireless
config_foreach setup_radio wifi-device
config_foreach setup_iface wifi-iface
if [ "$radio_count" -eq 0 ] || [ "$iface_count" -eq 0 ]; then
    logger -t sl3000-setup 'Wi-Fi not detected; setup will retry next boot. Use wired LAN.'
    exit 1
fi
uci commit wireless
unset wifi_password
logger -t sl3000-setup 'Public setup Wi-Fi enabled. Replace its password and set a root password.'
exit 0
