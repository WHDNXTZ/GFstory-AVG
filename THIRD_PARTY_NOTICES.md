# 前线回响 · 许可与第三方署名

## 原创程序

© 2026 WHDNXTZ 与 GFstory-AVG 贡献者。项目以 MIT 许可发布原创阅读引擎、界面程序、桌面端、存档逻辑、构建脚本和测试，包括 `v1.1.0` 中的这些代码。使用、修改、分发或销售这些代码时，须在软件副本或实质性部分中保留版权声明和 MIT 许可声明。[MIT 许可全文](LICENSE)

MIT 授权仅涵盖贡献者有权授权的原创软件。仓库、源码文件、截图和安装包里收录的原作内容、上游编排、社区文字、字体及第三方软件各有权利归属。

## 《少女前线》与联动作品

《少女前线》由散爆网络（Sunborn）／MICA Team 制作。游戏名称与标志、角色与设定、剧情与对白、装扮寄语、立绘与皮肤、CG、场景、音乐及音效等，权利归散爆网络及相应权利人。联动角色、原画、音乐和标识等由各联动作品的相应权利人享有权利。《前线回响》是玩家制作的非官方离线 AVG。[《少女前线》国服官网](https://gf-cn.sunborngame.com/) · [官方用户协议第 7.1 款](https://gf-hk.cdn.sunborngame.com/website/sources/gf1_steam_agreement.html)

这些内容分布在 `game/media/`、`game/thumbs/`、`game/data/`、启动标志和包含原作画面的截图中。转码为 WebP、生成缩略图或将对白整理为 JSON 后，原有权利仍然适用。若要把这些内容另行提取、分发、商用或用于其他作品，须另有相应权利人的许可或适用的法律依据。项目的 MIT 许可和本页署名都不授予这些权利。

## gfStory 与国服数据

- **gudzpoz 与 gfStory 贡献者**制作了本项目参考的剧情模拟器，整理了章节、剧情脚本与演出标记，以及人物、背景和音频索引。《前线回响》从这些已发布资料生成本地章节、分支和媒体映射，并补充归类及出场记录。使用的上游版本为 `e7bcb4d`。[所用版本](https://github.com/gudzpoz/gfStory/tree/e7bcb4d5ac8df0551233ca21d2ecd8c876ea2852) · [上游剧情模拟器](https://gfstory.pages.dev/simulator)
- **gfUnpack** 是该上游的 Python 解包子包。gudzpoz 在它的包元数据中明确标注 MIT。所用上游版本的仓库根目录、README 和网页项目清单未声明覆盖整个 gfStory 的许可证。上游作者保有其原创代码和编排的权利。复用未注明许可的上游内容时，应向相应权利人确认授权。[gfUnpack 许可声明](https://github.com/gudzpoz/gfStory/blob/e7bcb4d5ac8df0551233ca21d2ecd8c876ea2852/unpack/pyproject.toml#L24) · [上游 README](https://github.com/gudzpoz/gfStory/blob/e7bcb4d5ac8df0551233ca21d2ecd8c876ea2852/README.md)
- **gf-data-tools/gf-data-ch** 提供国服数据快照，用于校对原作脚本、人形和装扮名录、基地对白、实装日期及资源索引。**steve1316 的 Griffin Archive** 提供部分人形和装扮图像，其仓库注明游戏素材版权归 Sunborn／MICA Team。少前 Wiki 与国服客户端资源亦用于补齐立绘。[国服数据快照](https://github.com/gf-data-tools/gf-data-ch/tree/c6c763ca71e6f8450232fbd30e26900c51d2c09b) · [Griffin Archive 素材及声明](https://github.com/steve1316/gfl-archive-assets/blob/c4aba36b7d2d8d6da08dfb11f5d805d57658deb1/README.md)

## Wiki 人形简介

人形档案标明每段简介的资料来源。项目将部分条目摘录、节选或改写为较少涉及剧透的中文短介。逐条来源表给出所用页面的标题与链接，页面历史可查阅历次编辑及贡献者。部分简介直接采用国服角色设定或基地对白，原作部分适用上文的游戏资产声明。[人形简介来源表](docs/dossier-sources.md)

- **OGAS 数据中枢（少前 Wiki）贡献者**。站方将游戏素材、商标和剧情文本归于散爆网络。除另有标注，社区原创文字及本项目据此整理的改编部分依 **CC BY-NC-SA 4.0** 共享。再利用这部分文字时须署名、注明修改、限非商业使用，并以相同许可共享改编。[OGAS 著作权声明](https://gf-ogas.wiki/index.php/首页) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) · [离线许可全文](docs/licenses/CC-BY-NC-SA-4.0.txt)
- **IOP Wiki 贡献者**。部分中文简介参考其人形与小队条目编写。除页面另有标注，条目中的社区原创文字及相应中文改编依 **CC BY-SA 3.0** 共享。再利用这部分文字时须署名、注明修改，并以相同许可共享改编。[IOP Wiki 的 AR Team 条目与页脚许可](https://iopwiki.com/wiki/AR_Team) · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) · [离线许可全文](docs/licenses/CC-BY-SA-3.0.txt)

## 字体和 Windows 组件

| 组件 | 作者、许可与随附文件 |
| --- | --- |
| Barlow Condensed | © 2017 The Barlow Project Authors，SIL Open Font License 1.1。[字体版权与许可](game/fonts/BarlowCondensed-OFL.txt) |
| IBM Plex Mono | © 2017 IBM Corp.，保留字体名「Plex」，SIL Open Font License 1.1。[字体版权与许可](game/fonts/IBMPlexMono-OFL.txt) |
| Electron | Electron contributors 与 GitHub Inc.，MIT。Windows 安装目录根部的 `LICENSE` 是 Electron 的声明，`LICENSES.chromium.html` 列有 Chromium 及其第三方组件。[Electron 随附许可](docs/licenses/Electron-LICENSE.txt) |
| NSIS | 安装器采用 NSIS 和 zlib 压缩。NSIS 贡献者及各组件作者保有相应权利，具体条款见随附版权文件。[NSIS 随附许可](docs/licenses/NSIS-COPYING.txt) |
