# 地图来源与使用说明

底图使用 [阿里云 DataV GeoAtlas](https://datav.aliyun.com/portal/school/atlas/area_selector) 的[全国原始边界](https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json)，位于 `backend/assets/maps/datav-china.geojson`。同目录 `.source.json` 保存来源、大小、SHA-256 和要素清单。

当前文件有 35 个要素，保留台湾省、香港特别行政区、澳门特别行政区、海南省及原文件未命名的南部几何。SHA-256：

```text
102e099284768fd4ef486dcf0aede37389a1bc6fa2178e8aa9292b58fd4c23ca
```

SVG 根据原始经纬度投影；没有简化、拼接、补绘或移动边界。省级气泡是汇总标注，使用源文件中的中心点，不是果园位置；避让时仅调整气泡并用引线连接原中心。没有水果数据的地区仍保留边界。

默认视角便于探索主要产区，可拖动、缩放、复位。缩略图保留完整范围，另提供完整全国视图。默认裁切视窗不改变原始几何。

本地运行不需要地图账户和 Key。需要重新取得源文件时，在项目根目录执行：

```bat
.venv\Scripts\python.exe scripts\refresh_datav.py
```

更新脚本检查必要地区并记录来源摘要；不要手工编辑国界。边界与水果业务数据分离，不因水果记录数量变化而隐藏地区。

**当前 `publication_approved=false`。** 免费获取不等于拥有任意再利用许可，也不代表满足公开地图发布要求。公开部署前应核对提供方条件、适用用途、审图信息、完整显示和署名，并保留核验记录；确认后才配置生产模式。当前不声称已完成地图公开使用核验。

## 市县参考点与水果图标

`datav-localities.json` 单独保存同源行政参考中心、行政层次、来源URL及摘要。查询按省/市/县名称唯一匹配；选省或放大后显示，不改写业务记录中的 geo_status 或坐标。它不是果园定位，也没有宣称其坐标基准已经另行核验；无唯一匹配的记录仍保留在列表与省级统计中。

单条记录显示水果类目图标，多条记录显示数字；点半径受数量、近邻间距和缩放共同影响，锚点不移动。省级分档红/橙/绿表示当前记录数量，黄色表示选中，不代表质量或产量。

常见水果图标采用 [Twemoji](https://github.com/jdecked/twemoji)，图形作者 Twitter, Inc. and other contributors，适用[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，原图未修改；其他类目为项目自绘。逐项来源见[资产记录](../frontend/src/assets/fruit-icons/provenance.json)。图标不是具体品种照片。

高德和天地图适配保留为可选方案。业务坐标必须明确核验 WGS84 / CGCS2000 / GCJ02，不能混用；省级气泡和行政参考点均与该核实过程分开。
