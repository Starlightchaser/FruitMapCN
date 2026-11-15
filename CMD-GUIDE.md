# Windows 安装与启动指南

本版首次安装使用命令提示符；日常直接双击 FruitMap.exe。使用者的查水果步骤见[操作手册](docs/USER-GUIDE.md)。无需管理员权限。

## 1. 首次安装

安装 Python 3.11+、Node.js 22.12+、pnpm 10+ 和Git后，在准备保存项目的目录打开CMD：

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

新 `.env` 读取独立样例库 `backend/data/sample.db`。已有 `.env` 保持原样；如需切换试用，手动设置 `DATABASE_URL=sqlite:///backend/data/sample.db`。样例加载器拒绝覆盖任何已有目标，不能用它重置正式库。样例已生成时跳过加载步骤即可。

## 2. 日常打开和退出

双击根目录 FruitMap.exe，默认浏览器直接打开，无需命令窗口或额外登录面板。关闭标签页不会停止服务；右键通知区图标可重新打开、重启、查看日志和退出。端口占用时会自动选择可用端口。

EXE依赖完整项目环境，单独复制它不能运行。源码包不附EXE，需要上一步生成。缺少 Windows .NET Framework 编译器时，暂用 `Start-FruitMap.cmd`：保持窗口打开，浏览器访问 `http://127.0.0.1:8018`，按Ctrl+C停止。

## 3. 更新页面或代码

更新前保留自己的 `.env` 与数据库；不要覆盖为样例配置。前端改变后执行：

```bat
cd frontend
pnpm install --frozen-lockfile
pnpm run build
cd ..
```

随后通过通知区重启服务并刷新浏览器。启动器源码变化时重新运行 Build-Launcher.ps1；先退出原启动器再生成EXE。

## 4. 导入自己的表格（可选）

只体验公开样例不需要这一步。自己的资料应使用单独数据库；将 `.env` 的 DATABASE_URL 指向该库，并把表格放到 `data/imports/master.xlsx`，工作表名为 `水果产地主库`。

核心列：水果类目、品种/地方产品名、产地完整名称、上市月份区间、月份依据类型。规范维护还应明确记录UID、展示状态、名称类型与省市县；展示状态为“显示/待规范/不显示”，只有显示行进入查询。月份数字由区间派生，可省略，若填写则须一致；来源不足允许月份待补。

可选：具体品种、品种来源名称/URL、产地-品种来源、来源URL、月份说明、月份来源名称/URL等。具体品种必须有依据；不能从地方名猜品种。兼容旧表不代表它已通过规范审核。完整规则以[导入器](backend/app/importers/excel_importer.py)及[数据工程说明](docs/DATA-ENGINEERING.md)为准。

```bat
cd backend
..\.venv\Scripts\python.exe -m app.importers.excel_importer "..\data\imports\master.xlsx" --dry-run --report "..\data\reports\dry-run.json"
..\.venv\Scripts\python.exe -m app.maintenance backup --output "..\data\backups\before-import.db"
..\.venv\Scripts\python.exe -m app.importers.excel_importer "..\data\imports\master.xlsx" --report "..\data\reports\import.json"
cd ..
```

先确认预演报告无错误；已有数据库先备份，文件名每次换新；全新库尚未创建时跳过备份。删除表格行不会自动删除库中记录。新增UID可以在backend目录运行 `..\.venv\Scripts\python.exe -m app.maintenance new-uid`，不要重复使用已有身份。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 找不到 .venv 或 frontend/dist | 完成首次安装和页面构建 |
| 有页面但没有水果 | 检查样例是否加载、.env是否指向sample.db，以及当前筛选 |
| 重复加载样例被拒绝 | 已有库受保护；直接使用已有样例，或指定新的 --output 并同步配置 |
| 数量与截图不同 | 公开样例24条，截图来自完整本地实例 |
| FruitMap.exe无法生成 | 先退出正在运行的EXE，再检查.NET Framework编译器；可用CMD备用入口 |
| pnpm找不到 | 安装pnpm10+并重新打开CMD |
| 地图需要Key | 示例 MAP_PROVIDER=datav，无需高德/天地图Key |

[返回 README](README.md#run) · [开发、API与部署边界](docs/DEVELOPMENT.md)
