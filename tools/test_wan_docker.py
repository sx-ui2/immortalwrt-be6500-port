"""Guard the BE6500 persistent profile and WAN-only QCA8084 reset sequence."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WanDockerTests(unittest.TestCase):
    def test_wan_tuning_wraps_existing_resets_only(self):
        patch = (ROOT / "package/kernel/qca-nss-phy/patches/001-be6500-wan-phy-reset.patch").read_text()
        added = "\n".join(line[1:] for line in patch.splitlines() if line.startswith("+"))
        body = added.split("static int qca8084_soft_reset", 1)[1].split("\n}", 1)[0]
        self.assertIn('phydev->mdio.addr != 4 || !of_machine_is_compatible("jdcloud,be6500")', body)
        self.assertEqual(body.count("genphy_soft_reset(phydev)"), 2)  # bypass and WAN
        steps = [
            "return genphy_soft_reset(phydev);",
            "phy_lock_mdio_bus(",
            "__phy_write(phydev, QCA8084_DEBUG_ADDR, QCA8084_ADC_CLK_SEL)",
            "__phy_modify(phydev, QCA8084_DEBUG_DATA",
            "QCA8084_ADC_CLK_SEL_ACLK_FALL",
            "phy_unlock_mdio_bus(",
            "ret = genphy_soft_reset(phydev);",
            "return ret;",
            "phy_write_mmd(phydev, MDIO_MMD_PMAPMD, QCA8084_MSE_THRESHOLD,",
            "QCA8084_MSE_THRESHOLD_2P5G_VAL",
        ]
        offsets = [body.index(step) for step in steps]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotIn(".read_status", added)
        self.assertRegex(added, r"\.soft_reset\s*=\s*qca8084_soft_reset,")
        self.assertEqual(added.count("ret = qca8084_soft_reset(phydev);"), 1)

    def test_container_network_without_daemon(self):
        source = (ROOT / "target/linux/qualcommax/image/ipq53xx.mk").read_text()
        usb = source.split("define Device/jdcloud_be6500_usb_native\n", 1)[1].split("endef", 1)[0]
        packages = {word for line in usb.splitlines() for word in line.partition("#")[0].split()}
        seed = (ROOT / "native-6.6/usb-native-final.seed.config").read_text().splitlines()
        for name in ("kmod-veth", "kmod-br-netfilter", "kmod-tun", "kmod-nf-ipvs",
                     "kmod-ipt-nat", "kmod-ipt-nat6", "kmod-ipt-physdev",
                     "kmod-ipt-extra", "iptables-mod-extra"):
            self.assertIn(name, packages)
            self.assertIn(f"CONFIG_PACKAGE_{name}=y", seed)
        for name in ("docker", "dockerd", "containerd", "runc", "luci-app-dockerman"):
            self.assertNotIn(name, packages)
            self.assertNotIn(f"CONFIG_PACKAGE_{name}=y", seed)
        for name in ("CGROUPS", "CGROUP_NET_CLASSID", "CGROUP_NET_PRIO"):
            self.assertIn(f"CONFIG_KERNEL_{name}=y", seed)

    def test_bridge_hooks_link_statically_with_qsdk_bridge(self):
        for config in (
            "target/linux/qualcommax/ipq53xx/config-default",
            "target/linux/qualcommax/ipq53xx/config-default.qsdk14",
            "native-6.6/kernel-overrides/target-ipq53xx/config-default",
        ):
            lines = (ROOT / config).read_text().splitlines()
            hooks = [line for line in lines if "CONFIG_BRIDGE_NETFILTER" in line]
            self.assertEqual(hooks, ["CONFIG_BRIDGE_NETFILTER=y"], config)
