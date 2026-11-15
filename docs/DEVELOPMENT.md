# 开发与运行

适用：2026-11-15 桌面交互与试用版。React 19、TypeScript、Vite 7 负责界面，FastAPI 同域提供 API 与构建产物，SQLite schema v3 保存记录、月份、展示整理与简介。建议 Python 3.11+、Node.js 22.12+、pnpm 10+；依赖分别锁定在后端 requirements.lock.txt 和前端 pnpm-lock.yaml。

## 安装、样例与启动

完整首次安装见[README](../README.md#run)和[Windows指南](../CMD-GUIDE.md)。样例工具从明确的24条公开记录创建独立数据库，拒绝覆盖任何已有文件；不修改本地 `.env` 或正式库。需要空库时，可在 `.env` 配置一个新的 SQLite 路径，启动时初始化结构。

Windows 启动器源码在 `scripts/FruitMapLauncher.cs`，执行 `scripts/Build-Launcher.ps1` 生成根目录 FruitMap.exe。它依赖本地 Python、后端与 frontend/dist，自动打开默认浏览器，通知区可打开、重启或退出，并回收自己的服务进程；不是便携单文件应用。为本机免登录启动，它对子进程设置 `PRIVATE_MODE=false`；需要受保护访问的服务应使用直接启动方式及对应配置。

前后端开发分别打开两个终端：

```bat
rem 终端一：项目根目录
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018 --reload
rem 终端二：项目根目录
cd frontend
pnpm run dev
```

前端开发地址 `http://127.0.0.1:5178`，代理 API 到8018。日常使用先构建前端，再由 FastAPI 提供同域页面。EXE 会选择可用端口，以它自动打开的网址为准。

## 验证

```bat
cd backend
..\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
pnpm test
pnpm run typecheck
pnpm run build
cd ..
.venv\Scripts\python.exe scripts\check_release.py
```

测试使用隔离数据库与合成夹具，覆盖导入、月份、规范化、查询、材料登记、访问控制、样例保护和地图交互。依赖私有主表的检查在未提供该文件时跳过。新样例测试验证分页/详情、洛川县两条记录的行政匹配、数据库完整性及拒绝覆盖。

## API与查询状态

| 路径 | 内容 |
| --- | --- |
| `GET /api/filters` | 类目、省县、月份状态选项 |
| `GET /api/summary` | 当前筛选统计与类目分布 |
| `GET /api/map-points` | 省级汇总、已核实坐标点及独立行政参考点/未匹配计数 |
| `GET /api/map-boundary` | 原始 DataV 边界 |
| `GET /api/records` | 分页列表，默认24条，最多30条，附可用简介 |
| `GET /api/records/{id}` | 单条详情及来源 |
| `GET /api/config` | 可公开的地图配置 |

共同参数：`month / category / province / county / county_code / month_status / q`。后端兼容旧 `taste` 参数，本轮界面没有口味筛选控件。`sort=discovery` 将相同品种/产品名交错，按可用资料及确定性次序排序，不是随机打乱或个性化推荐；其他排序为 default/name/updated/status。

前端将月份、关键词、类目、地域、依据、排序、分页、每页数量与详情写入网址。地图视角及展开状态不持久化；同次浏览的详情返回恢复列表位置和焦点。详情数字ID依赖本地库，跨样例/完整库不保证一致。

列表、统计和地图共同读取可见目录。行政参考点由同源 DataV 行政名称唯一匹配产生，与核实坐标分开；没有匹配点的记录仍参与列表和省级统计。简介按稳定UID独立关联，未补资料返回空值。

## 数据与配置边界

原件、候选及主表维护工具已随源码提供，执行过程仍需要人工/获授权AI判断。不要把公开样例当作工作主表；示例 `.env` 指向 sample.db，自己的资料应配置单独库。更新前先备份，导入前看预演；字段与命令入口见[Windows指南](../CMD-GUIDE.md)。

默认服务只监听本机。业务文件不在静态目录，没有全量导出接口；公开接口仍可被分页整理。公开部署需要 HTTPS、持久化数据和备份。当前每IP每分钟180次限流是单进程内存计数，多实例应另配共享机制。本轮没有实施线上托管。

需要私有访问时，设置 `PRIVATE_MODE=true`、至少32字符的 SESSION_SECRET，并在 backend 目录用 `python -m app.auth` 生成 PASSWORD_HASH；不要使用会强制本机免登录的EXE来启动受保护服务。会话为 HttpOnly、SameSite=Strict，生产环境 Secure，8小时过期。

`ENV=production` 要先完成地图公开使用核验，再填写已核实署名、审图信息及 MAP_PUBLICATION_APPROVED，不可随意填写绕过。源码与本地开发预览不代表地图公开上线已经获准，见[地图说明](MAP-NOTES.md)。

## 源码发布

1. 核对新代码与手册同版，运行测试、类型检查和构建。
2. 仅暂存审阅过的源码、地图资产、文档、指定截图及 `data/sample` 两个指定文件；运行发布检查。
3. 从审阅后的树生成源码ZIP，运行 `scripts/check_release.py --archive 路径.zip`。任何新公开数据必须单独审阅并更新明确白名单，不能放宽整个data目录。
4. 发布并核对远端文件。版本标签与Release附件按需要另行建立，不以README更新时间推断已有新Release。

归档带源码、说明与24条样例JSON，不带数据库、Excel、原件、内部候选、环境密钥、已安装依赖、构建产物或EXE二进制。试用数据库由脚本在用户本地生成。
