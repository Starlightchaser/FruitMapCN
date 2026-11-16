# FruitMapCN · 国产水果赏味地图

**按月份探索国产水果与产区，按需查阅资料依据。**

FruitMap 将分散的水果、产区和月份资料整理为可查询的桌面 Web 应用。选择一个月份，沿地图发现产区，在右侧查看水果、可用简介与来源。项目同时记录个人维护场景下，多源资料如何经过整理、核对和统一查询形成数据产品。

[操作手册](docs/USER-GUIDE.md) · [安装试用](#run) · [产品与市场分析](docs/PRODUCT-ANALYSIS.md) · [参考案例研究](docs/REFERENCE-CASES.md) · [数据工程案例](docs/DATA-ENGINEERING.md)

<a id="experience"></a>
## 看看它如何工作

**1. 放大地图：从全国省级气泡进入市县图标视图。** 保持全年、全国产区，放大地图后，单条记录显示水果类目图标，多条记录显示数字。

![整页操作演示1：全国省级气泡随地图放大切换到市县水果图标](docs/screenshots/demo-01-map-zoom.gif)

地图、统计与列表共同应用筛选。省级颜色表示当前记录数量分档，不是品质或产量；市县单条记录显示水果类目图标，多条显示数字。市县点是行政区参考位置，不是果园坐标。

<details>
<summary>继续观看：选择浙江与11月 → 临海市浮窗与水果详情</summary>

**2. 选择产区与月份：点击地图上的浙江省，再选择11月。** 地图、统计与右侧列表一起更新。

![整页操作演示2：从市县图标视图点击浙江省，再切换到11月](docs/screenshots/demo-02-zhejiang-november.gif)

**3. 从产区进入水果：悬停临海市图标，查看浮窗；点击“查看该县域水果”，再打开右侧的涌泉蜜橘卡片。** 详情在右栏展开，地图保持可见。

![整页操作演示3：临海市悬停浮窗、县域水果列表与涌泉蜜橘详情](docs/screenshots/demo-03-linhai-detail.gif)

查询条件、排序、分页和详情可以通过网址恢复。详细步骤见[用户操作手册](docs/USER-GUIDE.md)。

</details>

三段GIF均为整页操作，录制于2026-11-16，后一段从前一段的结尾画面开始。演示来自维护者完整本地实例，画面中的数量不是附赠数据规模。**本仓库附24条试用样例**，足以体验筛选、统计、地图下钻和详情；不包含完整数据库或原始主表。

<a id="product-analysis"></a>
## 产品取舍

当前先回答三个问题：这个月可以关注什么、怎样沿产区继续探索、每条资料依据适用于哪里。因此地图与结果同屏，常用查询常显，复杂条件收起，详情先呈现主要资料再展开来源。缺失简介留空，口味不作为本轮必须补齐的属性。

用户任务、相邻产品观察、范围判断与验证计划见[产品与市场分析](docs/PRODUCT-ANALYSIS.md)；各参考产品的观察范围、可借鉴点与来源见[参考案例研究](docs/REFERENCE-CASES.md)。

<a id="data-engineering"></a>
## 数据如何成为产品

![多源资料到统一查询的四层架构](docs/diagrams/data-architecture.svg)

原件与抽取候选保留上下文，维护者与 AI 核对后维护主表及有依据的补充资料。导入器校验并写入 SQLite，重建可见目录；列表、统计与地图共同读取同一组候选。

<a id="core-design"></a>
| 设计 | 解决的问题 |
| --- | --- |
| 稳定 UID 与名称类型 | 更名后延续身份，区分品种、地方产品名和普通水果名 |
| 按属性保留依据 | 产地来源不自动成为月份依据，未知字段允许待补 |
| 预演、事务与备份 | 更新前检查影响，重复导入识别未变行，异常整批回滚 |
| 展示控制与统一目录 | 待规范、不显示和合并记录在各查询中一致处理 |
| 简介与地理参考独立维护 | 缺失简介不编造，行政参考点不写成已核实果园坐标 |

设计理由、实际名称核查案例和验证证据见[数据工程案例报告](docs/DATA-ENGINEERING.md)。

<a id="implementation"></a>
## 技术与当前范围

React 19、TypeScript、Vite 7；FastAPI 同域提供页面与 API；SQLite schema v3 保存记录、月份、派生展示和简介。DataV 本地边界与行政参考点无需地图 Key。Windows 启动器由 C# 源码生成。

当前源码已包含本轮桌面交互、数据维护工具和试用样例。项目目前通过本地环境运行，**没有公开在线演示站点**；手机布局、收藏、个人体验记录、跨季提醒和交易尚未实现。版本变化见[更新记录](CHANGELOG.md)。

<a id="run"></a>
## 安装与试用

需要 Python 3.11+、Node.js 22.12+、pnpm 10+ 和 Git。首次安装在 Windows CMD 中执行：

```bat
git clone https://github.com/Starlightchaser/FruitMapCN.git
cd FruitMapCN
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements.lock.txt
.venv\Scripts\python.exe -m pip install --no-deps -e ".\backend[test]"
if not exist .env copy .env.example .env
.venv\Scripts\python.exe scripts\load_sample.py
cd frontend
pnpm install --frozen-lockfile
pnpm run build
cd ..
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\Build-Launcher.ps1
```

随后双击项目根目录 **FruitMap.exe**，默认浏览器直接进入网页，无需保持命令窗口。右键通知区图标可重新打开、重启或退出。启动器需要完整的 Python 环境和前端构建产物，**不是单文件免安装程序**；仓库提供源码与生成脚本，不附 EXE 二进制。没有 .NET Framework 编译器时，可用 `Start-FruitMap.cmd` 作为备用入口。

新复制的 `.env.example` 默认读取独立的 `backend/data/sample.db`。**已有项目不要覆盖 `.env`**；样例脚本拒绝覆盖任何已有目标数据库，已有配置如需试用，手动将 `DATABASE_URL` 改为 `sqlite:///backend/data/sample.db`，试完改回。样例说明见[试用数据](data/sample/README.md)，首次安装与故障处理见[Windows 指南](CMD-GUIDE.md)。

| 阅读目标 | 文档 |
| --- | --- |
| 查水果、看地图、用详情与恢复查询 | [详细用户操作手册](docs/USER-GUIDE.md) |
| 理解定位、月份口径和建设优先级 | [产品与市场分析](docs/PRODUCT-ANALYSIS.md) |
| 查阅参考产品与研究依据 | [参考案例研究](docs/REFERENCE-CASES.md) |
| 理解资料整理、身份与统一查询 | [数据工程案例](docs/DATA-ENGINEERING.md) |
| 开发、API、测试和源码发布 | [开发说明](docs/DEVELOPMENT.md) |
| 了解底图、参考点与公开使用条件 | [地图说明](docs/MAP-NOTES.md) |

<a id="vision"></a>
<a id="roadmap"></a>
## 后续方向

先补齐名称、产地和月份的适用范围与依据，验证用户能否找到候选并正确理解资料；再根据实际使用考虑本地收藏、体验记录与下一季找回。风味扩展保留来源和适用对象，不以自动打分代替资料核对。持续使用与购买效果仍需验证。

## 来源与使用边界

底图与行政参考位置来自[阿里云 DataV GeoAtlas](https://datav.aliyun.com/portal/school/atlas/area_selector)，保留原始边界和来源摘要；地图公开使用核验尚未完成。部分水果图标使用 [Twemoji](https://github.com/jdecked/twemoji)（CC BY 4.0），其余为项目自绘类目图标，详见[来源记录](frontend/src/assets/fruit-icons/provenance.json)。第三方代码、地图和引用资料适用各自使用条件，项目代码许可尚未单独指定。

公开数据仅限明确列出的试用样例与选取的截图。完整数据库、Excel、原件、批次档案和个人配置不随源码发布。样例中的来源支持各自属性，不代表对整条记录、实时上市情况或具体批次品质的统一认证。应用不提供数据库下载或全量导出接口；公开接口中的结果仍可被分页整理。
