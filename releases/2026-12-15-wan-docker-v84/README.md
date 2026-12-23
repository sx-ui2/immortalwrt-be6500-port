# 京东云 BE6500（RE-CS-06）v84 测试版

本版基于 v83 配置重编内核和模块，针对 [WAN 2.5G 反复掉线](https://github.com/sx-ui2/immortalwrt-be6500-port/issues/2) 和 [Docker 缺少容器网络支持](https://github.com/sx-ui2/immortalwrt-be6500-port/issues/3)。仅供本机型测试，未完成真机验证。

## 镜像选择

- 运行本项目固件：在 LuCI「系统 → 备份与升级」选择 `immortalwrt-qualcommax-ipq53xx-jdcloud_be6500_usb_native-squashfs-sysupgrade.bin`。
- 已安装 U-BootKit：在「固件更新」选择 `be6500-v84-ubootkit-factory.bin`。这是系统镜像，不是引导程序。

升级前备份配置并保留 v83 回退镜像。请核对 SHA256SUMS，不要强制更新、混用镜像或从 v83 复制内核模块。

## WAN 2.5G

v83 已有 ADC 下降沿和 MSE 阈值设置，但都在复位后。v84 仅对本机物理 WAN（QCA8084，MDIO 地址 4）调整顺序：在已有的软复位前设置 ADC 下降沿，复位成功后再写 MSE 阈值，保留原初始化流程。没有增加轮询复位、强制 2.5G 或禁用千兆回退。

测试时沿用原来的光猫端口和网线。用 `cat /sys/class/net/eth0/speed` 确认当前为 2500，再用 `logread -f | grep -E 'eth0: Link|BE6500 WAN'` 观察至少 10 分钟及正常上网负载下是否反复掉线或回落到 1000。首次协商成功不能证明问题已解决。

## Docker（可选）

已内置网桥过滤，随镜像提供 veth、IPVS、physdev、addrtype、IPv4/IPv6 NAT 和 TUN，保留 cgroup v2，启用网络优先级和分类支持。网桥过滤功能编入内核，`lsmod` 不会列出 `br_netfilter`；未装 Docker 时沿用软件包默认值，不主动开启桥接流量过滤。

固件不预装 Docker 服务。需要时在「系统 → 软件包」刷新列表，安装 `docker`、`dockerd`（依赖 `containerd`、`runc`），按需安装 `docker-compose`、`luci-app-dockerman`。先确认数据盘已挂载且容量足够；若已扩容，可将数据目录设为 `/overlay/docker`。本版不会自动改动数据目录或代理配置。

真机验证：检查 `/proc/sys/net/bridge/bridge-nf-call-iptables` 和 `/dev/net/tun` 是否存在。安装并启动 Docker 后，用 `docker run --rm --network bridge busybox ip addr show eth0` 检查容器是否取得地址（首次运行需能拉取镜像）。另行验证端口映射和使用 Nikki 时的局域网访问。

## 离线校验

- v83 的 449 个包均保留，增加 8 个网络相关包。164 项内核依赖均匹配本次构建。
- 已从成品提取内核配置，确认 `CONFIG_BRIDGE_NETFILTER=y`、`CONFIG_VETH=m`、`CONFIG_TUN=m`。已检查 QCA8084 新驱动、设备树、DHCP 程序与启动项。
- 设备树、dnsmasq 程序、非 DFS 迁移脚本与 v83 逐字节一致。两种镜像共用同一内核与根文件系统。
- 以上为构建和静态检查，不代表已经验证设备启动、2.5G 稳定性或容器联网。
