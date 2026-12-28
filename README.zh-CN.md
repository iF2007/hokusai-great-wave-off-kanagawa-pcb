[English](README.md) | 简体中文

# 富嶽三十六景・神奈川沖浪裏 艺术电路板（200 x 160 mm）

[![License: CC BY-NC-SA 4.0 + PolyForm NC](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0%20%2B%20PolyForm%20NC-d97706.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/iF2007/hokusai-great-wave-off-kanagawa-pcb?label=Release)](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/releases)
[![KiCad](https://img.shields.io/badge/KiCad-7.0-314CB0.svg)](kicad/great_wave_200x160.kicad_pcb)
[![Stackup](https://img.shields.io/badge/PCB-2--Layer%20FR--4%20Blue%20ENIG-1f5a7a.svg)](gerbers/great_wave_200x160_gerber.zip)
[![Surcharges](https://img.shields.io/badge/JLCPCB%20Extra%20Fees-None-2ea043.svg)](VERIFICATION_REPORT.md)
[![GitHub Stars](https://img.shields.io/github/stars/iF2007/hokusai-great-wave-off-kanagawa-pcb?style=social)](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/stargazers)

这是一个基于葛饰北斋浮世绘《富嶽三十六景 神奈川沖浪裏》（神奈川冲浪里）1:1 复刻的 `200 x 160 mm` 开源双层 FR-4 艺术电路板桌面摆件。本项目灵感源自 [@wiwiiowow 的这条 X 帖子](https://x.com/wiwiiowow/status/2136913265804648509)。板面不含任何电子元器件，无需焊接，仅通过蓝色阻焊油墨、沉金焊盘、白色丝印和裸露 FR-4 玻纤呈现四种物理色阶。

仓库提供原生 KiCad 7 工程（支持导入立创EDA 专业版与 Altium Designer）、可直接上传嘉立创或 PCBWay 下单的 RS-274X Gerber 与 Excellon 钻孔压缩包、3D STEP 实体模型、完整 CAM 与降本审计报告 [VERIFICATION_REPORT.md](VERIFICATION_REPORT.md)，以及可从参考图与特征数据完整复现的 Python 脚本。

![神奈川冲浪里艺术电路板桌面 3D 渲染](previews/preview_3d_desktop_mockup.png)

## 60 秒直接打样

1. 下载 [`gerbers/great_wave_200x160_gerber.zip`](gerbers/great_wave_200x160_gerber.zip)（或前往 [Releases](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/releases) 页面一键获取）。
2. 上传至嘉立创、JLCPCB、PCBWay 或任意支持标准 RS-274X 的板厂。
3. 选择 2 层、`1.6 mm` FR-4、`1 oz` 铜厚、蓝色阻焊、白色丝印、沉金（`1U"`）、过孔开窗，以及 "指定位置加客编"（免费，利用背面预留的 `JLCJLCJLCJLC` 占位符）。
4. 收到板子后插入常见的 2 mm 卡槽实木底座即可作为桌面摆件。

## 成品预览

### 正反面制造层直出渲染（由 gerbv 2.10.0 在 300 DPI 下解析实际 Gerber 合成）

| 正面（蓝油沉金 ENIG） | 背面（防翘曲铺铜、全开窗紧凑金环、免费客编定位符） |
| :---: | :---: |
| ![正面 ENIG 渲染](previews/preview_front_enig_blue.png) | ![背面渲染](previews/preview_back_blue.png) |

### 原图透视校正对比与四大局部细节核验

![全图对比](previews/preview_comparison_side_by_side.png)
![局部细节对比](previews/preview_detail_comparison.png)

### 独立 gerbv CAM 检查与低成本无铅喷锡银色预览

| gerbv 多图层叠加检查（334 个钻孔清晰可见） | 同一份 Gerber 改选无铅喷锡（HASL）效果 |
| :---: | :---: |
| ![gerbv CAM 检查](previews/gerbv_cam_inspection.png) | ![无铅喷锡银色渲染](previews/preview_front_hasl_silver.png) |

## 四色物理层叠方案

标准双层 FR-4 制造流程实现正面全部四种材质效果：

| 画面区域 | PCB 物理图层组合 | 实物外观 |
| :--- | :--- | :--- |
| 海洋与天空底色 | `F.Mask` 覆盖，`F.Cu` 无铜 | 深普鲁士蓝阻焊油墨 |
| 外框、落款《富嶽三十六景 神奈川沖浪裏》、天空走线、334 个金属化通孔焊环、8 个方形焊盘 | `F.Cu` 铜皮搭配 `F.Mask` 开窗与沉金工艺 | 镜面淡金色（改选无铅喷锡后呈亮银色） |
| 浪峰、181 个浪沫白环、94 颗分级白丝印飞溅水点（直径 0.98 到 1.56 mm）、富士山雪顶与水纹、补全底部浪线 | `F.SilkS` 白色丝印（与 `F.Mask` 开窗重叠率 0.0%） | 哑光纯白色 |
| 三艘木质押送船与船夫剪影 | `F.Mask` 开窗、`F.Cu` 无铜，背面配 91.58% 实心 `B.Cu` 铺铜 | 半透 FR-4 玻纤透出底层铜色，呈暖棕色木纹质感，船身配 27 个 0.50 mm 镀金铆钉孔 |

## 打样费用审查与降本优化（正面视觉零改动）

以下全部成本优化均基于最终导出的 Gerber 与钻孔文件核验，对照嘉立创（JLCPCB）及常规双层板加价规则执行，不改动正面任何视觉元素：

| 板厂加价触发项 | 本设计实测值 | 规避方式与说明 |
| :--- | :--- | :--- |
| 沉金面积超标加价（双面暴露沉金面积按 200% 计超过 30% 时按面积加收） | 双面合计 12.14%（正面 11.03%，背面 1.11%） | 背面通孔焊盘收缩为紧凑焊环（`孔径 + 0.44 mm`，环宽 0.22 mm），正面保留原设计大金环。总暴露面积低于 30% 阈值 17.86 个百分点，零沉金面积加价。 |
| 大孔单面盖油导致的塞孔加价或审单暂停（孔径大于 0.50 mm 时背面无法可靠盖油） | 0 个半盖油大孔（334 个通孔背面 `B.Mask` 100.0% 开窗） | 背面全部通孔同步开窗，避免油墨渗入正面金环，规避树脂或油墨塞孔加价，正面外观零变化。 |
| 移除客编费（每单 1.50 至 2.00 美元或对应人民币附加费） | 背面 `B.SilkS` 坐标 `(28.0, 152.8) mm` 已放置 `JLCJLCJLCJLC`（与开窗重叠 0.0%） | 下单时选择 "指定位置加客编"（免费，对应英文界面 Specify a Location），板厂会自动将批次号印在背面右下角，正面干净且省去去客编费。 |
| 微孔与多套钻刀加工费 | 5 种标准公制钻径（`0.50, 0.75, 1.00, 1.25, 3.20 mm`），100% 单次 PTH 钻孔 | 将 27 个船身微孔由 0.45 mm 归并为 0.50 mm，钻刀种类缩减为 5 种，最小孔径远高于 0.30 mm 的标准工艺下限。 |
| 钻孔密度超标费（每平方米超过 150,000 孔） | 每平方米 10,437.5 孔（0.032 平方米共 334 孔） | 孔密度仅为加价上限的 1/14，最小孔壁间距 1.003 mm。 |
| 超大板附加费（单板面积超 650 平方厘米或单边满 600 mm） | 320.0 平方厘米（`200 x 160 mm`） | 面积不足加价门槛的一半。 |
| 内槽、异形铣边与拼版割缝费 | 0 个内槽、0 条 V-Cut，单次外框 CNC 成型（`R0.5 mm` 圆角） | 仅需一次常规矩形外框铣边，无额外锣边费。 |
| 为什么不能压缩为单面板 | 必须保留双层结构 | 单层 FR-4 不支持金属化通孔，选蓝油沉金会触发特殊工艺加价。去掉背面铺铜也会让正面裸 FR-4 木船失去暖棕反光底色，同时增大 `200 x 160 mm` 板的翘曲风险。 |

下单结账阶段同样不影响正面外观的省钱选项：

- 板厚选标准 `1.6 mm`（比 `2.0 mm` 便宜），直接搭配常见 2 mm 卡槽实木底座即可稳固站立。
- 铜厚选标准 `1 oz`，沉金厚度选 `1U"`，无需升级 `2U"`。
- 按单片出货，不选拼版。
- 因本板没有任何电气网络，如果板厂提供 "免飞针测试" 选项可直接取消测试，减少基础费用。
- 如果想大幅压低单价且接受蓝银配色，直接上传同一份 Gerber 将表面处理改为 "无铅喷锡（Lead-free HASL）" 即可。

## 板厂下单参数清单

上传压缩包 [`gerbers/great_wave_200x160_gerber.zip`](gerbers/great_wave_200x160_gerber.zip) 至嘉立创、JLCPCB 或 PCBWay，按以下参数勾选：

| 下单选项 | 原图还原配置（蓝金最低成本） | 极致低价替代配置（蓝银） |
| :--- | :--- | :--- |
| 板材类型 | FR-4 | FR-4 |
| 板子层数 | 2 层 | 2 层 |
| 外形尺寸 | `200.0 x 160.0 mm`（自动识别） | `200.0 x 160.0 mm` |
| 板子厚度 | `1.6 mm` | `1.6 mm` |
| 外层铜厚 | `1 oz` | `1 oz` |
| 阻焊颜色 | 蓝色（Blue） | 蓝色（Blue） |
| 字符颜色 | 白色（White） | 白色（White） |
| 表面处理 | 沉金（ENIG `1U"`） | 无铅喷锡（Lead-free HASL） |
| 过孔覆盖 | 过孔开窗（全板 334 孔双面已按开窗焊盘定义） | 过孔开窗 |
| 客编位置 | 指定位置加客编（免费，已预留背面 `JLCJLCJLCJLC` 位置） | 指定位置加客编（免费） |
| 确认生产稿 | 可选 | 可选 |

## EDA 软件兼容说明（KiCad、立创EDA、Altium Designer）

- KiCad 7 或 KiCad 8：直接打开 [`kicad/great_wave_200x160.kicad_pro`](kicad/great_wave_200x160.kicad_pro)。
- 立创EDA 专业版（EasyEDA Pro）：使用内置 KiCad 导入工具打开 [`kicad/great_wave_200x160.kicad_pcb`](kicad/great_wave_200x160.kicad_pcb)。
- Altium Designer：通过导入向导读取 [`kicad/great_wave_200x160.kicad_pcb`](kicad/great_wave_200x160.kicad_pcb)，或直接用 CAMtastic 导入 RS-274X Gerber 文件。

## 仓库目录结构

```text
.
├── LICENSE                                    # 非商用双协议说明与商业授权条款
├── LICENSES/
│   ├── CC-BY-NC-SA-4.0.txt                    # CC BY-NC-SA 4.0 完整协议（硬件设计与图像）
│   └── PolyForm-Noncommercial-1.0.0.txt       # PolyForm Noncommercial 1.0.0 完整协议（脚本代码）
├── README.md                                  # 英文说明与成本审查（默认）
├── README.zh-CN.md                            # 简体中文说明与成本审查
├── VERIFICATION_REPORT.md                     # 完整 KiCad、gerbv、DFM 与成本审计报告
├── gerbers/
│   ├── great_wave_200x160_gerber.zip          # 可直接上传下单的完整 Gerber 与钻孔包
│   ├── great_wave_200x160-F_Cu.gtl            # 顶层铜皮
│   ├── great_wave_200x160-B_Cu.gbl            # 底层防翘曲与木船背衬铺铜（91.58%）
│   ├── great_wave_200x160-F_Mask.gts          # 顶层阻焊开窗（沉金区与裸 FR-4 木船）
│   ├── great_wave_200x160-B_Mask.gbs          # 底层阻焊开窗（紧凑通孔焊环）
│   ├── great_wave_200x160-F_Silkscreen.gto    # 顶层白色丝印（海浪、浪沫环、水点、富士山）
│   ├── great_wave_200x160-B_Silkscreen.gbo    # 底层署名与 JLCJLCJLCJLC 免费客编定位符
│   ├── great_wave_200x160-Edge_Cuts.gm1       # 200 x 160 mm 闭合外框（R0.5 mm 圆角）
│   ├── great_wave_200x160.drl                 # Excellon 2 公制钻孔文件（5 种钻径，334 孔）
│   ├── great_wave_200x160-drl_map.pdf         # 钻孔分布图 PDF
│   └── great_wave_200x160-job.gbrjob          # Gerber X2 工艺元数据
├── kicad/
│   ├── great_wave_200x160.kicad_pro           # KiCad 7 工程文件
│   └── great_wave_200x160.kicad_pcb           # 原生 KiCad 7 PCB 文件（支持转导入 Altium 或立创EDA）
├── exports/
│   ├── great_wave_200x160.step                # 3D STEP 实体模型（1.6 mm 厚，334 钻孔）
│   ├── great_wave_front.svg                   # 正面多图层 SVG 矢量预览
│   └── great_wave_assembly.pdf                # 1:1 制造工程图 PDF
├── previews/                                  # gerbv 校验图、对比图、社交分享封面与指标 JSON
├── data/                                      # 参考原图与特征点数据
└── scripts/                                   # 完整可复现的构建与验证脚本
```

## 本地复现构建与验证

在 Ubuntu 或 Debian 系统安装 `kicad`、`gerbv`、`potrace` 与 `fonts-noto-cjk-extra` 后执行：

```bash
pip install -r scripts/requirements.txt
python3 scripts/build_great_wave.py
python3 scripts/verify_and_render.py
```

## 返图交流与许可协议

如果你个人打样制作了这块电路板，欢迎在 Issue 中分享实物照片或实木底座方案。

本仓库仅免费开放用于非商业用途（完整条款见 [LICENSE](LICENSE)）：

- 硬件工程、KiCad 文件、Gerber 制造包、3D STEP 模型、渲染图与文档采用 [CC BY-NC-SA 4.0](LICENSES/CC-BY-NC-SA-4.0.txt) 协议：允许个人免费非商用打样与二次创作，公开分发修改版必须署名原作者 `iF2007` 且采用相同的非商用相同方式共享协议。
- `scripts/` 目录下的 Python 生成与验证脚本采用 [PolyForm Noncommercial 1.0.0](LICENSES/PolyForm-Noncommercial-1.0.0.txt) 协议，仅限非商业用途使用与修改。
- 严格禁止未经授权的任何商业用途（包括但不限于在淘宝、闲鱼、Etsy、亚马逊等渠道销售成品电路板、代打样牟利、付费团购或商业周边赠品）。如需商业授权或付费使用，请通过 [GitHub Issues](https://github.com/iF2007/hokusai-great-wave-off-kanagawa-pcb/issues) 或 GitHub 主页 [@iF2007](https://github.com/iF2007) 联系作者。
