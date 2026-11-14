# FruitMapCN · 国产水果赏味地图

**按时、按季吃水果，让喜欢的味道，下次还有据可寻。**

FruitMap 将分散的水果、产区和月份资料整理为可查询的桌面 Web 应用，帮助用户按月份寻找水果、比较产区，并查看品种、口味及其资料依据。项目也记录了个人维护场景下，如何将多源资料整理为可持续更新的数据产品。

**阅读导航：** [产品体验](#experience) · [产品分析](#product-analysis) · [数据工程](#data-engineering) · [运行与开发](#run)

| 你想从哪个视角了解 | 建议阅读路径 |
| --- | --- |
| **使用者**：它能帮我怎样选水果？ | [产品愿景](#vision) → [界面与能力](#experience) → [操作手册](docs/USER-GUIDE.md) |
| **产品分析**：为什么这样定位和取舍？ | [互补产品与推理过程](#product-analysis) → [完整分析报告](docs/PRODUCT-ANALYSIS.md) → [后续方向](#roadmap) |
| **数据工程**：资料怎样变成可信、可更新的查询？ | [四层架构](#data-engineering) → [核心设计](#core-design) → [已执行案例与验证](docs/DATA-ENGINEERING.md) |
| **开发与维护**：怎样运行，哪些已经实现？ | [技术与版本状态](#implementation) → [安装启动](#run) → [API、测试与部署](docs/DEVELOPMENT.md) |

<a id="vision"></a>
## 产品愿景

这个月，有什么值得吃？想找脆甜的，还是带一点酸、香气更明显的？上次吃到喜欢的品种，下一季还能不能再找到它？

FruitMap 希望成为面向个人与家庭的日常选果参考：把季节、产区、品种、口味和资料依据放在一起，让人不用先学会行业术语，也能逐渐知道自己喜欢什么、什么时候可以关注、挑选时该问些什么。

社媒推荐能带来新发现，分散的笔记与不断变化的商品名却很难留下可供下次使用的判断。水果会反复回到餐桌；一次心动之后，知道吃到的是什么、为什么合口味，以及下一季怎样再次找到它，才有机会把发现沉淀成自己的经验。

消费者更清楚偏好和预期，也有机会让认真经营的商家更容易找到合适的顾客，让平台上的长期信任有更多依据。这是项目希望验证的方向。当前先做好按月查询、产区探索和资料解释；个人记录、跨季找回与店铺线索仍属于规划。

<a id="experience"></a>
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

<a id="product-analysis"></a>
## 产品分析：从相邻产品到自己的取舍

同样呈现水果和产区信息，可能服务于采购、生产或日常消费中的不同决定。本项目先比较**谁在使用、要完成什么任务、信息如何支持选择，以及为什么会再次使用**，再决定借鉴什么、优先实现什么。

| 参考产品 | 主要任务与定位依据 | 可借鉴的经验 | FruitMap 的取舍 |
| --- | --- | --- | --- |
| [iFresh / 亚果会](https://www.yaguo.cn/about/)及[产区库](https://www.yaguo.cn/shuiguochanqu/) | 官网明确面向买家、供应商和专业渠道，服务 B2B 产销对接 | 理解产区资料与供给、渠道的联系 | 将资料组织成消费者能用的选果问题；供货撮合暂不进入核心流程 |
| [丰达集配农产品地图](https://www.fengdajipei.com/agricultural-map) | [官网业务](https://www.fengdajipei.com/)面向餐饮、商超、团餐集采；地图用地域代表产品组织概览 | 控制信息密度，把产区、特点和上市信息讲清楚 | 先做一批解释充分的资料，再补足品种、风味和时令依据 |
| [识农 AI](https://www.ttxn.com/product-snai.html)产区模块 | 官网面向农业用户；提供的体验截图含采摘月、环境、品种、风味和产业信息 | 详情分层，解释水果与当地条件的联系 | 先回答什么时候吃、可能有什么口感；再按需展开产区背景，结合地图探索 |
| [Seasonal Food Guide](https://seasonalfoodguide.org/about) | 从美国州、时段与食材进入日常时令查询 | 让消费者直接开始选择，解释采收与供应的差异 | 聚焦中国水果与地方产品的品种、风味和时令；烹饪、营养学推荐暂不在范围 |

这些产品为不同任务提供了参考，FruitMap 与它们存在信息交集，也有互补空间。分析结论是：**借鉴丰达的概览取舍、识农的详情层次、Seasonal Food Guide 的消费者入口，以及 iFresh 对供给端的理解，服务持续发生的日常选果。**

![从用户任务、相邻产品观察到范围取舍与验证的分析逻辑](docs/diagrams/product-reasoning.svg)

产品判断也会反过来约束数据工程：看懂名称需要区分品种与地方产品；解释当季需要明确月份口径；比较地图与列表需要统一目录；持续更新需要稳定身份和可追溯依据。由此连接下面的数据架构与核心设计。

四个产品的详细观察、B2B 识别依据、用户任务、决策对应关系与验证办法，见[产品分析与互补定位报告](docs/PRODUCT-ANALYSIS.md)。

<a id="data-engineering"></a>
## 数据如何成为产品

![多源资料到产品查询的四层架构](docs/diagrams/data-architecture.svg)

上图展示本地数据工程迭代的完整结构。原件与候选保留资料上下文，维护者与 AI 逐项核对后，分别维护 Excel 主表和已确认的品种、口味等补充资料。导入器校验并写入 SQLite，重建展示数据；列表、统计和地图共同读取统一可见目录。人工判断与程序处理在图中分别标示。

<a id="core-design"></a>
## 核心设计

| 设计 | 解决的问题 |
| --- | --- |
| 证据按属性核对 | 产地名录、月份报道与口味描述各支持相应属性，保留适用范围和待补状态 |
| 规范主表固定 UID | 更名后延续记录身份；新对象和多地拆分有明确身份关系 |
| 预演、内容比较与事务导入 | 预先查看主表影响，重复导入识别未变行，异常阻止整批提交 |
| 确认值与展示结果分离 | 原始关系留存，按规则重建产地展示与重复关联 |
| 统一目录和查询口径 | 列表、统计、地图共同应用可见性与筛选规则 |

设计理由、已执行的西街口人参果案例及验证证据，见[数据工程案例报告](docs/DATA-ENGINEERING.md)。

<a id="implementation"></a>
## 技术与实现状态

React、TypeScript 和 Vite 负责桌面界面，FastAPI 提供 API 与构建后的页面，SQLite 保存水果记录、月份关联和展示数据。Python 工具完成表格导入，pytest 和前端测试验证处理规则与交互。DataV 本地边界和省级汇总无需地图 Key。

| 版本范围 | 内容 |
| --- | --- |
| 当前公开源码 / v0.1.0 | Excel 导入、月份及地域筛选、列表与地图联动、品种与口味补充、统一查询 |
| 本地数据工程迭代 / schema v3 | 原件与候选登记、主表显式 UID、名称与地域规范化、展示控制、跨年月份派生；本次公开其[设计与验证报告](docs/DATA-ENGINEERING.md) |

资料理解、候选采用和语义冲突由维护者与 AI 处理；自动抓取、OCR、审核工作台及多人编辑保护属于后续范围。产品面向电脑浏览器，省级气泡表示行政区汇总；县域定位和地图公开使用仍需完成相应核验。

<a id="run"></a>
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
| 理解用户任务、相邻产品与定位取舍 | [产品分析与互补定位报告](docs/PRODUCT-ANALYSIS.md) |
| 理解数据工程问题、选择与成果 | [数据工程案例报告](docs/DATA-ENGINEERING.md) |
| 使用月份、地图及详情 | [产品操作手册](docs/USER-GUIDE.md) |
| 安装、启动及导入自己的表格 | [Windows CMD 指南](CMD-GUIDE.md) |
| 查看 API、测试与部署说明 | [开发说明](docs/DEVELOPMENT.md) |
| 了解底图来源与公开使用边界 | [地图说明](docs/MAP-NOTES.md) |

维护者的资料整理 SOP、主表技术手册和批次档案保存在本地。

<a id="roadmap"></a>
## 后续方向

| 阶段 | 希望给使用者带来的价值 | 数据与实现前提 |
| --- | --- | --- |
| **先把查询做好** | 按月份缩小候选，看懂名称、口感与资料依据 | 优先补月份和来源，核对名称、地域与鲜食用途；持续完善候选审核与资料维护 |
| **再让经验留下来** | 记住喜欢与不喜欢，下一季能找回 | 规划本地收藏、体验记录与季节清单；区分个人体验与品种共性 |
| **按验证结果扩展** | 探索相近风味、可选提醒与店铺线索 | 按实际需要扩展别名、年份及栽培或供应条件；匹配方式和店铺信息仍待研究 |

产品验证关注能否缩小候选、理解依据，以及下一次是否愿意回来查询。复购与长期信任是待验证目标，实际体验还取决于成熟度、批次品质和履约。手机适配暂不在当前范围。版本变化见[更新记录](CHANGELOG.md)。

## 来源、许可与数据边界

项目从维护者的原始 Demo、主表与界面参考起步。底图来自[阿里云 DataV GeoAtlas](https://datav.aliyun.com/portal/school/atlas/area_selector)，保留原始边界及来源摘要。项目使用 [React](https://react.dev/)、[TypeScript](https://www.typescriptlang.org/)、[Vite](https://vite.dev/)、[FastAPI](https://fastapi.tiangolo.com/)、[SQLite](https://www.sqlite.org/)、[openpyxl](https://openpyxl.readthedocs.io/) 和 [Lucide](https://lucide.dev/)。第三方代码、地图和引用资料适用各自的使用条件，项目代码许可待后续版本明确。

产品研究参考 iFresh / 亚果会、丰达集配、识农 AI 和 Seasonal Food Guide，感谢它们提供的不同视角。官网与用户截图的观察范围、来源及分析判断见[产品分析报告](docs/PRODUCT-ANALYSIS.md)。相关引用不代表合作、背书或业务数据授权。

业务文件位于静态目录之外，项目没有数据库下载或全量导出接口。公开分页仍可能被逐页获取，需要限制访问时使用私有模式。公开源码与管理方法不授予未发布数据库的使用权，也不代表地图已通过公开发布核验。
