# 媒体库通知 Pro

面向 MoviePilot V2/V3 的 Emby、Jellyfin、Plex 媒体服务器通知插件。

## 版本

- MoviePilot V2：`2.2.0`
- MoviePilot V3：`3.4.0`
- 插件 ID：`MediaServerNotifyPro`
- MoviePilot 通知类型固定为“媒体服务器”，消息渠道遵循 MoviePilot 全局设置。

## 配置界面

配置页采用左右工作台：左侧按媒体库、播放相关、账号与调试分组展示通知类型，右侧直接配置当前通知内容。“已标记”归入播放相关。每种通知可以独立启用或停用：

- 右侧按真实通知卡片排版显示固定示例封面、标题、媒体名称和字段值；勾选、改名、排序会实时更新预览，示例数据不会发送；
- 勾选需要展示的字段；
- 拖动调整字段顺序，触摸设备也可以使用上下移动按钮；
- 只允许修改字段展示名称，例如 `IP` 改为 `IP地址`；
- 字段没有真实值时自动隐藏整行。

右上角“设置”包含插件开关、媒体服务器选择、剧集入库聚合、去重及测试通知等全局选项。元数据按已勾选字段自动补查，IP 与归属地合并为同一个可选字段。

## 通知结构

事件标题和媒体名称为固定头部，不参与字段排序。

在 MoviePilot V3.3.5 及以上，插件会发送富文本卡片：V3.3.6+ 使用宿主结构化通知，V3.3.5 使用宿主 `rich_message` 受限 HTML，由 Telegram 等渠道按能力渲染：

- 封面图置顶，事件标题与媒体名称为大号标题；
- 季集、评分、服务器、进度等字段为成对表格，较长内容自动整行显示；
- 播放进度显示为 `▰▰▰▰▰▰▰▱▱▱ 72.4%` 形式的字符进度条；
- 剧情简介折叠为可展开引用；
- TMDB 详情作为卡片内链接展示，页脚显示“媒体库通知 Pro”。

### 默认展示与 Telegram 限制

- 入库、播放、停止、暂停、继续与已标记默认带出评分、地区、演员和折叠剧情简介；播放类还包含用户、设备、进度、服务器、IP 与时间，所有字段仍可在配置页逐项开启、改名或排序。从旧版本升级时，已保存字段配置会一次性补齐新增默认项，之后可自由关闭。
- Telegram 富消息单条上限为 32,768 个 UTF-8 字符、500 个区块与 20 列表格，MoviePilot 会把超长富文本自动拆分为多条消息；
- Telegram 普通消息上限 4,096 字符，图片说明上限 1,024 字符，纯文本回退由宿主按上限拆分或单独发送封面；
- 插件主动控制长度：剧情简介压缩为单行并截断到 500 字符，其他字段值截断到 160 字符，纯文本正文兜底 4,000 字符，避免长简介被意外拆条或触发接口拒绝。

旧版本 V3 宿主以及 V2 仍自动回退为纯文本通知，例如：

```text
📂 已入库 1 个文件
兰香如故 (2026)

📺 季集：S01E21
🗂️ 媒体库分类：电视剧库
⭐ 评分：6.8/10
```

成功解析 TMDB ID 时，V3 富卡片展示“TMDB 详情”链接；纯文本模式下整张通知卡片跳转对应的 TMDB 电影或电视剧页面。

### 封面图回退

封面优先使用 TMDB 或宿主提供的图片地址；如果都没有可用图片（例如分集在 TMDB 缺少剧照，或媒体库条目的图片由 Emby/Jellyfin 自动截取画面生成），插件会自动改用 Emby/Jellyfin 本地分集截图（Primary/Thumb，必要时回退剧集海报或背景图）并附带 `tag` 与 `api_key`，确保推送卡片仍能显示图片。Plex 继续沿用宿主提供的图片地址。

## Webhook 适配

已覆盖 Emby 4.7/4.9/4.10、Jellyfin 与 Plex 常见 Webhook 事件，并把各类事件接入为可独立开关的通知类型：

- 媒体库：入库（`library.new`/`ItemAdded`，兼容 `library.new.music`）、媒体更新（`library.updated`/`metadata.update`/`image.update`）、删除（`library.deleted`/`ItemDeleted`）；
- 播放与标记：开始播放、暂停、继续、停止、播放进度（`playback.progress`）、标记已看/未看（`item.markplayed`/`item.markunplayed`）、收藏变化（`item.rate`，Emby 中实际为收藏/取消收藏）；
- 账号与安全：登录成功/失败、用户锁定（`user.lockedout`/`user.locked`）、用户创建/删除（`user.created`/`user.deleted`）、密码修改（`user.passwordchanged`）、策略更新（`user.policyupdated`）；
- 系统与插件：发现新版本（`system.updateavailable`）、服务器已更新（`system.updated`）、需要重启（`system.serverrestartrequired`/`system.restartrequired`/`PendingRestart`）、服务器启动/关闭（`system.serverstartup`/`system.shuttingdown`）、计划任务完成/失败（`scheduledtasks.completed`/`failed`）、插件安装/更新/卸载/安装失败（`plugin.*`/`plugins.plugininstalled`）；
- 录制与外部：Live TV 录制计划、开始、完成、取消、失败（`recording.*` 并兼容旧版 `livetv.*` 事件名）、外部通知（`external.externalnotification`/`external.notification`）、相机上传（`device.cameraimageuploaded`/`camera.imageuploaded`）；
- 调试：`system.webhooktest` / `system.notificationtest`。

补充规则：

- 未列入默认启用的系统、插件、任务、录制与账号生命周期事件可在配置页按需开启；`playback.progress` 默认关闭，避免高频进度更新造成刷屏。
- Emby 同一剧集的分集事件共用 `SeriesId`，去重键会并入原始条目 ID 与季集号，连续入库多集时不会互相覆盖，聚合数量准确；
- 同时兼容 Emby 嵌套 `Item`、`Session`、`PlaybackInfo`、`DeviceInfo`、`PluginInfo`、`PackageVersionInfo`、`TimerInfo`/`ProgramInfo` 报文与 Jellyfin 扁平报文；Webhook 缺少播放进度或宿主截断剧情简介时优先从原始报文补全完整简介、进度、设备、用户和 IP；登录失败可从 `DeviceInfo` 提取用户名、设备与 IP；
- 新增“版本”和“详情”字段，供系统更新、插件、任务、录制与外部通知展示版本号与说明；配置页预览已覆盖所有通知类型；
- 配置版本升级到 3：旧版“已标记”拆分为收藏变化、标记已看与标记未看后，会自动保留并补齐原先启用的通知类型；
- 剧集分集在 TMDB 没有剧照时先回退剧集背景图，仍无图片时再使用上节的 Emby/Jellyfin 本地截图。

## 媒体服务器筛选

配置页读取 MoviePilot 中已启用的媒体服务器，可选择需要接收通知的 Emby、Jellyfin 或 Plex 实例。

## V2/V3 适配

- V2 使用 `NotificationType.MediaServer`、兼容 `tmdb_id` 以及 V2 媒体服务器帮助类。
- V3 使用公开 SDK、`MessageType.MediaServer` 以及 `media_source + media_id` 统一媒体身份。
- 两版共用通知字段、去重、聚合和媒体库筛选逻辑，并分别发布各自的 Vue 联邦配置界面。
