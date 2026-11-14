# FruitMapCN · 国产水果赏味地图

**按时、按季吃水果。** FruitMap 将分散的水果、产区和月份资料整理为可查询的桌面 Web 应用，帮助用户按月份寻找水果、比较产区，并查看品种、口味及其资料依据。

项目由原 HTML Demo 重构而来。产品侧保留地图探索体验，数据侧逐步建立资料留存、属性核验、持续更新和统一查询机制。项目同时记录了个人维护场景下，如何将多源资料整理为数据产品。

## 产品效果

![桌面地图与省级气泡](docs/screenshots/01-overview.jpg)

月份、类目、省县及关键词筛选会同时更新列表、统计与地图。省级气泡表示当前记录数，详情提供月份状态和相应来源；有可靠补充资料的记录可以查看品种与风味描述。

<details>
<summary>查看月份筛选、详情和完整全国视图</summary>

![月份筛选](docs/screenshots/02-season.jpg)

![品种、口味和资料来源](docs/screenshots/03-detail.jpg)

![完整全国视图](docs/screenshots/04-national.jpg)

</details>

截图来自维护者的本地实例。公开仓库和 Release 提供源码与说明；数据库、Excel 主表和业务原件由维护者本地保存，克隆后可以运行空库界面。

## 数据如何成为产品

![多源资料到产品查询的四层架构](docs/diagrams/data-architecture.svg)

上图展示本地数据工程迭代的完整结构。原件与候选保留资料上下文，维护者与 AI 逐项核对后，分别维护 Excel 主表和已确认的品种、口味等补充资料。导入器校验并写入 SQLite，重建展示数据；列表、统计和地图共同读取统一可见目录。人工判断与程序处理在图中分别标示。

## 核心设计

| 设计 | 解决的问题 |
| --- | --- |
| 证据按属性核对 | 产地名录、月份报道与口味描述各支持相应属性，保留适用范围和待补状态 |
| 规范主表固定 UID | 更名后延续记录身份；新对象和多地拆分有明确身份关系 |
| 预演、内容比较与事务导入 | 预先查看主表影响，重复导入识别未变行，异常阻止整批提交 |
| 确认值与展示结果分离 | 原始关系留存，按规则重建产地展示与重复关联 |
| 统一目录和查询口径 | 列表、统计、地图共同应用可见性与筛选规则 |

设计理由、已执行的西街口人参果案例及验证证据，见[数据工程案例报告](docs/DATA-ENGINEERING.md)。

## 技术与实现状态

React、TypeScript 和 Vite 负责桌面界面，FastAPI 提供 API 与构建后的页面，SQLite 保存水果记录、月份关联和展示数据。Python 工具完成表格导入，pytest 和前端测试验证处理规则与交互。DataV 本地边界和省级汇总无需地图 Key。

| 版本范围 | 内容 |
| --- | --- |
| 当前公开源码 / v0.1.0 | Excel 导入、月份及地域筛选、列表与地图联动、品种与口味补充、统一查询 |
| 本地数据工程迭代 / schema v3 | 原件与候选登记、主表显式 UID、名称与地域规范化、展示控制、跨年月份派生；本次公开其[设计与验证报告](docs/DATA-ENGINEERING.md) |

资料理解、候选采用和语义冲突由维护者与 AI 处理；自动抓取、OCR、审核工作台及多人编辑保护属于后续范围。产品面向电脑浏览器，省级气泡表示行政区汇总；县域定位和地图公开使用仍需完成相应核验。

## 快速运行与文档

以下步骤对应当前公开源码。建议 Python 3.11+、Node.js 22.12+、pnpm 10+，在 Windows CMD 中执行：

```bat
git clone https://github.com/Starlightchaser/FruitMapCN.git
cd FruitMapCN
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements.lock.txt
.venv\Scripts\python.exe -m pip install --no-deps -e ".\backend[test]"
copy .env.example .env
cd frontend
pnpm install --frozen-lockfile
pnpm run build
cd ..
Start-FruitMap.cmd
```

访问 <http://127.0.0.1:8018>，按 Ctrl+C 停止。已有 `.env` 时保留原配置。项目目前提供本地运行方式。

| 阅读目标 | 入口 |
| --- | --- |
| 理解数据工程问题、选择与成果 | [数据工程案例报告](docs/DATA-ENGINEERING.md) |
| 使用月份、地图及详情 | [产品操作手册](docs/USER-GUIDE.md) |
| 安装、启动及导入自己的表格 | [Windows CMD 指南](CMD-GUIDE.md) |
| 查看 API、测试与部署说明 | [开发说明](docs/DEVELOPMENT.md) |
| 了解底图来源与公开使用边界 | [地图说明](docs/MAP-NOTES.md) |

维护者的资料整理 SOP、主表技术手册和批次档案保存在本地。

## 与已有方案的侧重点

FruitMap 延续原 HTML Demo 的季节与产区探索，重点补上可追溯更新和服务端统一查询。[Seasonal Food Guide](https://www.seasonalfoodguide.org/about)提供美国地区时令查询，[北京“京果飘香”采摘地图](https://www.forestry.gov.cn/c/www/slgs/591759.jhtml)面向果园采摘与位置；FruitMap 聚焦中国水果地方名称、产区、大致上市月份及来源解释，资料覆盖与核验仍在持续建设。

## 后续方向

优先补充上市月份和来源证据，核对名称、地域与鲜食用途，再改善候选审核与资料维护体验。别名、年份及栽培或供应条件按实际需求扩展；收藏、季节清单与推荐属于产品规划。手机适配暂不在当前范围。版本变化见[更新记录](CHANGELOG.md)。

## 来源、许可与数据边界

项目从维护者的原始 Demo、主表与界面参考起步。底图来自[阿里云 DataV GeoAtlas](https://datav.aliyun.com/portal/school/atlas/area_selector)，保留原始边界及来源摘要。项目使用 [React](https://react.dev/)、[TypeScript](https://www.typescriptlang.org/)、[Vite](https://vite.dev/)、[FastAPI](https://fastapi.tiangolo.com/)、[SQLite](https://www.sqlite.org/)、[openpyxl](https://openpyxl.readthedocs.io/) 和 [Lucide](https://lucide.dev/)。第三方代码、地图和引用资料适用各自的使用条件，项目代码许可待后续版本明确。

业务文件位于静态目录之外，项目没有数据库下载或全量导出接口。公开分页仍可能被逐页获取，需要限制访问时使用私有模式。公开源码与管理方法不授予未发布数据库的使用权，也不代表地图已通过公开发布核验。
