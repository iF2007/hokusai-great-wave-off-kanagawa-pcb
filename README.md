# 富嶽三十六景・神奈川沖浪裏 — PCB 艺术摆件复刻工程（200 × 160 mm）

将葛饰北斋经典浮世绘《富嶽三十六景 神奈川沖浪裏》1:1 复刻为标准双层 FR-4 艺术电路板桌面摆件。
本仓库包含**原生 KiCad 7 工程**、**可直接上传板厂一键打样的标准 Gerber + Excellon 钻孔压缩包**、**3D STEP 机械模型**、**独立 CAM 工具链（KiCad + gerbv）完整验证报告**，以及 100% 可复现的 Python 矢量重建脚本。

---

## 复刻效果预览

### 1. 桌面实景 3D 渲染预览（蓝油 + 沉金 ENIG + 白丝印 + 裸 FR-4 木船）
![3D Desktop Mockup](previews/preview_3d_desktop_mockup.png)

### 2. 正反面制造层直出渲染（由 `gerbv` 解析实际 Gerber/Drill 图层合成）
| 正面（蓝油沉金 ENIG） | 背面（蓝油背衬铺铜 + 四角沉金孔） |
| :---: | :---: |
| ![Front ENIG](previews/preview_front_enig_blue.png) | ![Back Blue](previews/preview_back_blue.png) |

### 3. 原图校正对比 & 四大局部细节核验（含底部木底座遮挡区域无缝补全）
![Side by Side](previews/preview_comparison_side_by_side.png)
![Detail Comparison](previews/preview_detail_comparison.png)

### 4. 独立 CAM（`gerbv`）多图层校验图 & 低成本喷锡银色平替效果
| `gerbv` CAM 图层叠加检查 | 同一份 Gerber 改选无铅喷锡（HASL）效果 |
| :---: | :---: |
| ![gerbv CAM](previews/gerbv_cam_inspection.png) | ![HASL Silver](previews/preview_front_hasl_silver.png) |

---

## 四色物理层叠设计原理

本设计无任何电子元器件，利用双层标准 FR-4 PCB 工艺实现 4 种天然物理视觉材质：

| 视觉元素 | PCB 物理图层组合 | 实际成品质感 |
| :--- | :--- | :--- |
| **深蓝海洋与天空** | `F.Mask` 覆盖 + `F.Cu` 无铜 | 深邃沉稳的普鲁士蓝油底色 |
| **金色外框、落款《富嶽三十六景 神奈川沖浪裏》、天空走线、334 个过孔焊环、方形焊盘** | `F.Cu` 铜皮 + `F.Mask` 开窗 + **ENIG 沉金** | 镜面光泽淡金色（若改选喷锡则为亮银色） |
| **大浪白沫、浪花分支、富士山雪顶与水纹、补全底部浪线** | `F.SilkS` 白色丝印（已自动避让所有开窗，重叠率 **0.0%**） | 哑光亮白色 |
| **三艘木质押送船 & 船夫剪影** | `F.Mask` 开窗 + `F.Cu` 无铜 + `B.Cu` 实心铺铜背衬 | 半透 FR-4 玻纤基材透出底层铜色，呈现自然暖棕木质感；船身点缀 27 个 0.45mm 镀金微孔 |

---

## 板厂一键下单参数清单（嘉立创 / JLCPCB / PCBWay 等通用）

直接上传压缩包：**[`gerbers/great_wave_200x160_gerber.zip`](gerbers/great_wave_200x160_gerber.zip)**

| 下单选项 | 推荐配置（100% 还原原图） | 低成本平替配置 |
| :--- | :--- | :--- |
| **板材类型** | FR-4 | FR-4 |
| **层数** | 2 层（双面板） | 2 层（双面板） |
| **外形尺寸** | **200.0 × 160.0 mm**（自动识别） | 200.0 × 160.0 mm |
| **板厚** | **1.6 mm**（标准最划算；若木底座卡槽较宽也可选 2.0 mm） | 1.6 mm |
| **阻焊颜色** | **蓝色（Blue）** | 蓝色（Blue） |
| **字符/丝印颜色** | **白色（White）** | 白色（White） |
| **表面处理** | **沉金（ENIG, 1U"）** | **无铅喷锡（LeadFree HASL）**（同份 Gerber，金属部分变亮银色） |
| **过孔盖油** | **过孔开窗**（注意：本板已用标准通孔焊盘定义，自动保证正面开窗、背面盖油） | 同左 |
| **客编位置** | **不加客编**（或“指定加在背面”，避免破坏正面画面！） | 同左 |
| **底座配件** | 电商采购现成“胡桃木/实木 2mm 卡槽摆件底座”（约 ¥5–10） | 同左 |

> **特别提醒**：在嘉立创下单时务必勾选 **“不加客编（移除客编）”** 或备注将生产批次号印在 **背面（Bottom）**，以免正面蓝油画面被印上板厂编号！

---

## 仓库目录结构

```text
.
├── README.md                                  # 项目说明与下单指南
├── VERIFICATION_REPORT.md                     # 完整工具链验证与 DFM 审查报告
├── gerbers/
│   ├── great_wave_200x160_gerber.zip          # ★ 可直接上传板厂下单的完整制造包
│   ├── great_wave_200x160-F_Cu.gtl            # 顶层铜皮
│   ├── great_wave_200x160-B_Cu.gbl            # 底层实心防翘曲与木船背衬铺铜
│   ├── great_wave_200x160-F_Mask.gts          # 顶层阻焊开窗（沉金区 + 裸 FR-4 木船）
│   ├── great_wave_200x160-B_Mask.gbs          # 底层阻焊开窗（仅四角 M3 安装孔）
│   ├── great_wave_200x160-F_Silkscreen.gto    # 顶层白色丝印
│   ├── great_wave_200x160-B_Silkscreen.gbo    # 底层极简署名丝印
│   ├── great_wave_200x160-Edge_Cuts.gm1       # 200×160 mm（R0.5mm 圆角）闭合板框
│   ├── great_wave_200x160.drl                 # Excellon 2 公制钻孔文件（6 种钻径，334 孔）
│   ├── great_wave_200x160-drl_map.pdf         # 钻孔分布图 PDF
│   └── great_wave_200x160-job.gbrjob          # Gerber X2 工艺元数据
├── kicad/
│   ├── great_wave_200x160.kicad_pro           # KiCad 7 工程文件
│   └── great_wave_200x160.kicad_pcb           # 原生 KiCad 7 PCB 文件（可转导入 Altium / 立创EDA）
├── exports/
│   ├── great_wave_200x160.step                # 3D STEP 机械模型（1.6mm 厚 + 334 钻孔）
│   ├── great_wave_front.svg                   # 矢量预览图
│   └── great_wave_assembly.pdf                # 1:1 制造工程图 PDF
├── previews/                                  # 全部 gerbv 校验图、拟真渲染图与指标 JSON
├── data/                                      # 参考原图与特征点数据集
└── scripts/                                   # 完整可复现的重建与验证脚本
```

---

## 本地一键复现与验证

需要 Ubuntu/Linux 环境安装 `kicad`、`gerbv`、`potrace`、`fonts-noto-cjk-extra` 与 Python 依赖：

```bash
pip install -r scripts/requirements.txt
python3 scripts/build_great_wave.py
python3 scripts/verify_and_render.py
```
