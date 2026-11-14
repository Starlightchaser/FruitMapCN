# Windows CMD 操作说明

按 Win+R，输入 `cmd` 后回车。命令在命令提示符运行，不需要管理员权限。

## 1. 进入项目

进入你实际保存的项目目录，例如：

```bat
cd /d "你的项目目录\FruitMapCN"
```

`/d` 同时切换盘符和目录。新克隆的项目名为 `FruitMapCN`，请使用实际保存路径；路径有空格时加双引号。

## 2. 日常启动和停止

```bat
Start-FruitMap.cmd
```

也可以双击该文件。保持窗口打开，在浏览器访问 <http://127.0.0.1:8018>。按 Ctrl+C 停止；若提示终止批处理，输入 Y。

不使用启动脚本时，在项目根目录执行：

```bat
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018
```

端口已占用时先停掉自己的旧服务，或将 `8018` 改为 `8019` 并访问对应地址。更新后端代码或 `.env` 后要重启服务；浏览器按 Ctrl+F5 刷新。

## 3. 新电脑首次安装

先安装 Python 3.11+、Node.js 22.12+、pnpm 10+ 和 Git，然后在准备保存项目的目录执行：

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

已有 `.env` 时不要覆盖。未导入主表时页面显示空库，这是公开源码包的正常状态；数据库、Excel 和口味资料清单没有随仓库提供。

## 4. 导入自己的主表

以下导入规则对应当前公开源码 v0.1.0。将自己的主表放在项目内 `data\imports\master.xlsx`，工作表名为 `水果产地主库`，列名须与下表一致。

| 必需列 | 填写规则 |
| --- | --- |
| 水果类目 | 每条非空，如苹果、猕猴桃 |
| 品种/地方产品名 | 每条非空；依据不足时保留已知名称 |
| 产地完整名称 | 每条非空，保留资料支持的地域范围 |
| 上市月份区间 | 如 `9-10月`；资料不足时留空 |
| 月份数字（筛选用） | 如 `9,10`，须与区间解析结果一致 |
| 月份依据类型 | 估算、有来源、已核验或待补；有月份时须填写依据，待补时月份留空 |

可选列包括 `记录UID`、`省份`、`市/州`、`县/区/旗（初步解析）`、`乡镇/村（原文）`、`产地-品种来源`、`来源URL`、`记录状态`、`备注`、`月份说明`、`月份来源名称` 和 `月份来源URL`。更名或修改产地前，把原 UID 填入 `记录UID`，以延续同一条记录。移除表格行不会自动删除库中记录。

完整校验见[当前公开导入器](backend/app/importers/excel_importer.py)。本地后续迭代的月份派生、展示控制与资料登记设计，见[工程案例报告](docs/DATA-ENGINEERING.md)。以下命令从项目根目录开始：

```bat
cd backend
..\.venv\Scripts\python.exe -m app.importers.excel_importer "..\data\imports\master.xlsx" --dry-run --report "..\data\reports\dry-run.json"
..\.venv\Scripts\python.exe -m app.maintenance backup --output "..\data\backups\before-import.db"
..\.venv\Scripts\python.exe -m app.importers.excel_importer "..\data\imports\master.xlsx" --report "..\data\reports\import.json"
cd ..
```

先确认预演报告 `error=0`。首次导入前若没有数据库，可跳过备份；后续更新应先备份，备份文件名每次换新。删除 Excel 行不会自动删除库中记录。

## 5. 修改页面后构建

```bat
cd frontend
pnpm run build
cd ..
```

成功后刷新浏览器；若同时改了后端则重启服务。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| 找不到 `.venv` / `frontend\dist` | 完成首次安装和前端构建 |
| 页面没有水果 | 公开包不带业务数据；导入自己的主表，或检查 `DATABASE_URL` |
| 改数据后数量没变 | 核对正式导入报告，再重启后端并刷新；预演不会写入 |
| `pnpm` 找不到 | 安装 pnpm 10+，重新打开 CMD |
| 地图要求 Key | 本版示例配置使用 `MAP_PROVIDER=datav`，无须天地图或高德 Key |

公开部署与地图核验另见 [开发说明](docs/DEVELOPMENT.md) 和 [地图说明](docs/MAP-NOTES.md)。
