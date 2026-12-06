# 重装后恢复清单

## 自动完成

| 事项 | 入口 |
| --- | --- |
| Plasma 桌面、Fcitx5、Steam、Matugen、蓝牙、登录管理器 | bootstrap.py --apply --full |
| Wallpaper Engine 上游 Arch 包与四个联动服务 | --full，包括首次 Plasma 登录后启动 |
| 日常应用、开发工具、TeX Live、AUR 应用 | --apps |
| WhiteSur/Monet 外观、面板、桌面、快捷键、壁纸列表、字体 | --personal 私有恢复包 |
| 已安装 VType 组件、词库与候选框主题 | --personal，Fcitx5/Qt ABI 一致时 |
| 自定义日历组件 | --personal，Plasma/Qt ABI 一致时 |

```sh
python bootstrap.py --apply --full --apps --personal /path/to/desktop-recovery.tar.gz
```

## 仍需要确认

1. 基础系统、分区、Bootloader、网络、用户和 sudo，以及 multilib 软件源。
2. NVIDIA 或其他显卡驱动、DKMS、内核头文件、GPU 功耗配置、触控板内核驱动与自定义 KWin 扩展。保留当前已验证的对应安装包与配置，依据新内核兼容性逐项恢复。
3. Steam 登录、Wallpaper Engine 许可及 Workshop 订阅/内容下载。某些壁纸需要下载完成后才会播放。
4. VType 手动关联手机或 Mac。设备身份、登录凭据和云同步状态不进入恢复包；重新关联后按 VType 官方说明启用词库同步和剪贴板互通。
5. 第三方应用账户、代理/订阅、Git 凭据和 SSH 密钥、Tailscale 登录、Waydroid 容器初始化，以及 Codex、Sunshine、应用个人数据。相关私有数据需单独备份。
6. 其他非软件仓库安装的 AppImage、自建程序、项目数据、模型文件和系统恢复快照。按个人目录及独立系统备份恢复。

首次登录后查看 `journalctl --user -u arch-dotfiles-first-login.service` 和 `systemctl --user status wallpaper-display-guard.service wallpaper-health-guard.timer`。如果插件尚未工作，准备好 Steam 和插件后运行 `systemctl --user start arch-dotfiles-first-login.service`。

## 验证范围

已使用当前机器的个人归档在临时目录验证联合恢复。新系统实际的驱动兼容性、图形登录、账号登录和壁纸播放仍需要现场检查。脚本默认仅预览；实际系统安装由用户在新系统通过 --apply 执行。
