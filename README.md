# 前线回响 · GFStory

《少女前线》一代的非官方中文离线 AVG。Windows 安装包包含游戏、配乐、音效、剧情、立绘与装扮，安装和游玩均可断网完成。[代码和素材的许可范围](#许可与署名)

## 安装和升级

下载 1.1.0 的 Windows 安装包，在 64 位 Windows 10 或 11 上双击运行，建议为安装目录预留 2.5 GB。安装后从桌面或开始菜单打开「前线回响」。已有 1.0 的玩家可以先关闭游戏，再安装到原目录。[下载 Windows x64 安装包](https://github.com/WHDNXTZ/GFstory-AVG/releases/download/v1.1.0/GFStory-Frontline-Echoes-1.1.0-Windows-x64-Setup.exe) · [查看版本说明](https://github.com/WHDNXTZ/GFstory-AVG/releases/tag/v1.1.0)

![主界面](docs/screenshots/title.jpg)

## 游玩

- **标题画面** 从黑屏淡入《少女前线》标志，再淡出进入主界面。首次游玩以暗色地图作背景。得到剧情插画后，每次返回都会从已获得插画的最新章节抽取背景。同章有多张时会轮换。
- **主线与支线** 从「开始游戏」进入序章。40 个主线篇章从序章延续到《零态潮汐》，读完一节即可接续下一节。特别活动、联动、格里芬往事、夜战和心智升级随对应的国服进度开放。选读的战场提示、其他路线和活动支线可从「章节选择」回看。
- **阅读菜单** 点击左上角「菜单」、按 Esc 或点击鼠标右键，即可选择「存档」「读档」「档案」「历史log」「继续」「返回主界面」。点击对白或按空格推进，左方向键回看，H 隐藏对白，L 查看本节的对白记录，F11 切换全屏。
- **人形档案** 遇到人形后，她的简介、立绘、出场记录与装扮故事会开放。在「装扮」页选择一套衣装，读完对应故事或寄语，再选「用于剧情」。档案预览与剧情着装可以各自选择，每名人形也可单独恢复「原立绘」。同一场景里，多名人形可以穿各自选择的装扮。换装作用于独立角色立绘，整幅剧情插画保留原画。[M16A1 默认档案](docs/screenshots/m16a1.jpg) · [M4A1 换装示例](docs/screenshots/wardrobe.jpg)
- **从剧情进入档案** 阅读中可以查看档案并进入装扮故事，读完选择「返回档案」，再点「返回剧情」就会回到原来的对白。自动档和六个手动档都记录台词位置、当前分支和支线入口。
- **CG 相册** 实际看到的画面才会收入相册。660 幅可收藏画面中，有 331 幅是剧情插画，其余是故事场景。可按章节类别和画面类型浏览、大图翻页，或回到取得画面的章节。

## 收录与资料

本版逐项对照 gfStory 的 4,741 个已发布文件和截至 **2026-11-19** 的国服剧情目录。合并后的 4,744 个来源中，4,714 个纳入可读内容，另 30 个逐项标注为演出配置、占位文本或已收录的重复版本。新增《铁雨礼赞·序》的剧情和两段活动说明，同步了《异构体》《纵向应变》《零态潮汐》共五份更新。每个来源的对应章节、合并去向或排除原因见 `game/data/coverage.json`。[gfStory 源项目](https://github.com/gudzpoz/gfStory/tree/e7bcb4d5ac8df0551233ca21d2ecd8c876ea2852) · [国服数据快照](https://github.com/gf-data-tools/gf-data-ch/tree/c6c763ca71e6f8450232fbd30e26900c51d2c09b) · [《铁雨礼赞·序》剧情对照](https://elmolibrary.com/b/g1-ev--79-1-1)

全库有 5,459 节可读内容，分为 508 个篇目。其中包含 716 节用国服装扮台词整理的「装扮寄语」。另有 29 名人形在可独立进入的脚本里缺少可辨认的出场，使用她们的国服报到和基地对白编成「报到室」短篇，随实装时期开放。主线顺序依照剧情章节，活动按国服首开时期编排。只有月份记录的保留到月份，少数缺少同期公告的零散短篇采用首次可核验的国服数据记录。[国服历届更新公告](https://gf-ogas.wiki/wiki/少女前线/历届版本更新及登录图) · [活动年表](https://iopwiki.com/wiki/Events) · [格里芬往事](https://iopwiki.com/wiki/Griffin_Memories)

档案包含 458 名人形及联动角色、876 套普通装扮和 82 套心智升级立绘。普通装扮中有 160 套有独立装扮剧情，另外 716 套使用原有装扮寄语。心智升级立绘在读完相应人形的升级回忆后解锁。人形简介注明资料来源，部分采用游戏设定和角色本人的基地对白。[少前 Wiki](https://gf-ogas.wiki/) · [IOP Wiki](https://iopwiki.com/wiki/Girls%27_Frontline_Wiki) · [Griffin Archive 素材快照](https://github.com/steve1316/gfl-archive-assets/tree/c4aba36b7d2d8d6da08dfb11f5d805d57658deb1)

少量失效的上游背景或音频引用采用暗场或静音处理。原作中的互动关卡沿用 gfStory 的剧情阅读脚本。

## 许可与署名

本项目的原创程序以 **MIT** 许可发布。散爆网络／MICA Team 及相应权利人保有《少女前线》剧情、美术、音乐、商标等原作资产的权利，联动内容归各自权利人。[MIT 许可全文](LICENSE) · [游戏资产与第三方署名](THIRD_PARTY_NOTICES.md)

感谢 **gudzpoz 与 gfStory 贡献者**整理剧情和演出资料。所用版本中，明确标注 MIT 的是其解包子包 gfUnpack。人形简介中改写自 OGAS 和 IOP Wiki 的社区文字，分别依 CC BY-NC-SA 4.0 和 CC BY-SA 3.0 共享。[上游 gfStory](https://github.com/gudzpoz/gfStory/tree/e7bcb4d5ac8df0551233ca21d2ecd8c876ea2852) · [gfUnpack 许可声明](https://github.com/gudzpoz/gfStory/blob/e7bcb4d5ac8df0551233ca21d2ecd8c876ea2852/unpack/pyproject.toml#L24) · [人形简介逐条来源](docs/dossier-sources.md)

已安装 v1.1.0 的玩家可单独下载离线许可补充包。用当前源码构建的 Windows 版也可从「设置 → 制作与许可 → 打开许可文件夹」查阅这些文件。[下载 v1.1.0 许可补充包](https://github.com/WHDNXTZ/GFstory-AVG/releases/download/v1.1.0/GFStory-1.1.0-Licenses.zip)

## 存档

在资源管理器地址栏输入 `%APPDATA%\GFStoryArchive`。主存档是 `profile.json`，备份是 `profile.json.bak`。迁移电脑时，关闭游戏，将两份文件复制到新电脑的同名目录即可。旧版存档会保留位置、选项和已读记录，并依据可还原的已读对白补登人物与画面。旧版曾经跳读的章节可以继续，后续新解锁按主线推进。卸载应用会保留这些存档。

## 运行与构建

`game` 包含已编译剧情、完整媒体和界面，`desktop` 包含 Windows 窗口及本地存档逻辑。从随项目提供的内容重新运行或打包，可使用 Python 3.12 和 7-Zip。运行环境与打包工具首次下载后可重复离线构建。

~~~powershell
python -m pip install requests Pillow PyInstaller websocket-client
python tools/fetch_build_tools.py
python tools/run_desktop.py
python tools/build_windows.py
~~~

如需重新从资料源生成内容库，安装 Git 与 UnityPy，依次运行下列命令。数据快照、游戏纹理、Wiki 页面保存在 `.build`。验证程序检查文件对应关系、主线与支线条件、装扮归属、相遇途径和本地媒体。

~~~powershell
python -m pip install UnityPy
python tools/fetch_content.py
python tools/sync_expansion.py
python tools/sync_reference.py
python tools/sync_game_art.py
python tools/compile_content.py
python tools/verify_content.py
~~~

运行 `node --test tests/engine.test.mjs` 检查阅读引擎，运行 `python tests/installer_smoke.py` 可在独立目录验证安装包、离线游玩、重启恢复与卸载。界面使用本地 Barlow Condensed 和 IBM Plex Mono，字体许可随文件存放在 `game/fonts`。
