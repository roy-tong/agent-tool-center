# 时尚、高定与建筑展陈配色策略全表（23 套）

> 与 `ovo-lab/ovo_content/palettes_catalog.py` 保持单一语义同步。任何商业演示、创始人 BP、产品发布或品牌画册需要确立视觉方向时，**优先从本表四大时尚/建筑色系中按题材动态挑选 3 套差异化方案**，禁止默认退回「暖白+松针绿+琥珀金」或「曜石黑+霓虹青/蓝紫暗房」大众 AI 二选一。

## 骨相与前沿版式铁律（皮、骨、构图必须同步）

只有色号、没有前沿版式骨相，依然会做出“换了颜色的 2014 企业 PPT”。选用本表任意色系时必须同时遵守：

1. **彻底打破旧 PPT 骨架**：禁用「顶部统一导航栏 + 左上角 36px 标题 + 四等分等宽竖栏 + 空白半边漂小柱图」。时尚/建筑/展陈/策展/出版风格按场景自动调用 **10 套前沿海报与画册版式**：
   - `poster_manifesto_cover`（时装海报封面）：左缘竖排书脊＋76px 巨幅主标题＋`+` 十字准星＋底部极细指标带；适用战略 BP、品牌宣言封面。
   - `zen_vertical_cover`（日系纵排策展）：原研哉 / Casa BRUTUS 式 `writing-mode: vertical-rl` 竖排大字＋印章坐标＋「间」负空间留白；适用文化、奢品、空间美学封面与章节分隔页（`role="section"`）。
   - `cinematic_photo_overlay`（电影感大片叠字）：Acne Studios / Polestar / Rimowa 式满幅出血视觉＋哑光遮罩＋1px 镜框标尺＋底部大字与参数带；适用旗舰新品、空间实拍、品牌大片。
   - `editorial_index_toc`（独立杂志目录）：Monocle / Cereal 式左侧章节总览＋右侧点线引索与页码编排；适用议程、目录、多章总览（`role="agenda"` / `chapters`）。
   - `editorial_asymmetry`（错位瑞士广幅栏）：39/61 左侧论点柱＋右侧交错缩进横贯条目（彻底替代四等分竖栏）；适用核心准则、3–4 项机制论证。
   - `swiss_bento_editorial`（0px 互锁模块化 Bento）：Dieter Rams / Vignelli 式 1px 建筑平面互锁破格网格（左主锚模块＋右 `1.35fr/1fr` 与 `1fr/1.35fr` 交错双层）；适用高密度产品能力矩阵与多维度证据。
   - `monolith_stat_hero`（138px 雕塑单数字看板）：FT Weekend / Pentagram 式巨型单数字＋右侧口径核验＋底部对照基准带；适用关键里程碑与转折点铁证（`role="milestone"` / `layout="big_stat"`）。
   - `lookbook_bleed`（37/63 满幅出血画册跨页）：右侧舞台 0px 边缘出血承载无框交互扫幕或全幅视觉；适用前后对比、交互演进与产品细节。
   - `editorial_timeline_spine`（MoMA 展墙横轴时间线）：1.5px 贯穿基准轴＋方形节点标记＋上下交错阶段列；适用路线图、演进历程与交付计划（`milestones` / `roadmap_track`）。
   - `colophon_poster`（印刷画册版权页收官）：62/38 对角终章宣言＋底部印刷版权索引与证据边界；适用全篇收官。
2. **锐角秩序**：高定三色系（Collection B）与时尚建筑系（Collection D）统一 `0px` 锐角；静奢与剧场撞色统一 `2px` 极锐角，严禁圆角套娃卡片与满屏 `999px` 胶囊标签。
3. **1px 建筑裁切线与微肌理**：用 `1px` 水平/垂直规则线、`+` 十字定位准星与极轻 inline SVG 微纸纹组织质感，不靠 `box-shadow` 投影和背景卡片框。
4. **哑光暗场**：高定暗场（`maison-oxblood`、`cartier-obsidian`、`rose-slate`、`crimson-fog`、`emerald-coral`、`neo-opulence`）使用纯平哑光底色，**禁用大面积径向霓虹光斑、毛玻璃与 AI 蓝紫渐变**。
5. **无框交互**：演示页内嵌的前后对比、参数沙盘与场景演进组件自动启用无框模式（`--frameless`），直接融入满幅出血版面。

---

## Collection D：时尚建筑与先锋展陈（3 套 · 0px 锐角 · 首选基准）

| Theme ID | 名称 | 灵感源头与代表色 | 极性 | 适用题材 |
| --- | --- | --- | --- | --- |
| `gallery-monolith` | 石膏画廊 | The Row × Céline × 安藤忠雄 × Kinfolk；暖石膏 `#F2EFEA` + 炭墨 `#121211` + 美术馆朱砂 `#A3261A` | 浅 | 创始人 BP、战略方案、建筑与策展画册 |
| `runway-monochrome` | 先锋展陈 | Maison Margiela × Acne Studios × 032c；展厅骨白 `#F7F6F3` + 纯黑 `#0B0B0B` + 国际克莱因钴 `#0A34B5` | 浅 | 先锋科技发布、创意策略、品牌重塑 |
| `maison-oxblood` | 高定烟熏漆 | Bottega Veneta × Saint Laurent × Dries Van Noten；烟熏胡桃黑 `#13100F` + 骨瓷米 `#F3EDE3` + 氧化暗红 `#D66872` / 古铜 `#C9A472` | 暗哑光 | 旗舰发布、高端消费/资本路演、电影级叙事 |

---

## Collection B：高定奢华三色系（6 套 · 0px 锐角）

| Theme ID | 名称 | 灵感源头与代表色 | 极性 | 适用题材 |
| --- | --- | --- | --- | --- |
| `cartier-obsidian` | 卡地亚曜石 | 卡地亚红 `#A42423` × 曜石黑 `#0A0908` × 奶霜白 `#FFF2DF` | 暗哑光 | 顶级发布、珠宝/奢品提案、旗舰视觉 |
| `hermes-caramel` | 爱马仕焦糖 | 爱马仕橙 `#E87A00` × 焦糖棕 `#6E3F1E` × 乳白 `#F3F3F3` | 浅 | 消费科技、出海 DTC 品牌、工艺与产品增长 |
| `prussian-shinbashi` | 普鲁士新桥 | 普鲁士蓝 `#003153` × 新桥青 `#359AA8` × 象牙白 `#FFFBF0` | 浅 | 金融科技、全球战略、跨境支付、专业智库 |
| `titian-celadon` | 提香鸭卵青 | 提香红 `#B05B24` × 豆沙 `#461D1B` × 鸭卵青 `#E4EEE6` | 浅 | 文化艺术、博物馆/画廊、建筑设计与品牌叙事 |
| `veronese-ink` | 委罗内塞玄青 | 委罗内塞绿 `#1B5523` × 玄青 `#3B3C50` × 苣食白 `#ECEBF0` | 浅 | 新能源、碳中和/ESG、工业与学术研究报告 |
| `bordeaux-lv` | 波尔多复古 | 波尔多红 `#6E0D1B` × 路易威登棕 `#592F23` × 米汤娇 `#FCF5E2` | 浅 | 基金募资、家族办公室、私募与老钱机构叙事 |

---

## Collection A：静奢低饱和色系（7 套 · 2px 极锐角）

| Theme ID | 名称 | 代表色 | 极性 | 适用题材 |
| --- | --- | --- | --- | --- |
| `celadon-laurel` | 青瓷月桂 | 青瓷绿 `#2F8E7F` × 月桂米 `#F5F0E3` × 暖金 `#B58E4B` | 浅 | 健康医疗、东方空间美学、消费升级与酒店 |
| `dusk-peach` | 暮山晚桃 | 暮山蓝 `#4A5F8C` × 晚桃粉 `#D18873` × 暖白 `#F7F3F0` | 浅 | 社交消费、社区内容、生活方式与品牌企划 |
| `pomegranate-apricot` | 石榴奶杏 | 石榴红 `#B5485D` × 奶杏白 `#F3E2D1` × 暖棕 `#7D5A47` | 浅 | 美妆香氛、高端服饰零售、跨境独立站品牌 |
| `mist-violet` | 雾霭燕麦 | 雾霭紫 `#6F5CB8` × 燕麦白 `#F0E7DB` × 陶土 `#B5836B` | 浅 | 音乐音频、创意科技、文创与设计系统 |
| `rose-slate` | 豆沙墨青 | 豆沙粉 `#D998A9` × 墨青灰 `#1F2B33` × 浅金 `#E2C08D` | 暗哑光 | 文化品牌、美学消费、高管文化/策展汇报 |
| `butter-mountain` | 酪黄远山 | 远山青 `#4A6E6A` × 酪黄 `#C49E2F` × 矿白 `#F7F5EC` | 浅 | 户外运动、文旅出行、新锐教育与自然生活方式 |
| `pine-amber` | 松针琥珀（保守备选） | 松针绿 `#365B4C` × 琥珀金 `#C48F2D` | 浅 | 仅在传统机构明确要求稳重保守风格时使用，**不作为默认推荐** |

---

## Collection C：高反差剧场与 WGSN 趋势撞色（7 套 · 0–2px）

| Theme ID | 名称 | 灵感源头与代表色 | 极性 | 适用题材 |
| --- | --- | --- | --- | --- |
| `emerald-coral` | 墨绿珊瑚 | 深墨绿 `#112D2A` × 珊瑚粉 `#F28C8F` × 香槟金 `#E8C77B` | 暗哑光 | 活动快闪、联名营销、消费品牌企划 |
| `crimson-fog` | 石榴雾灰 | 深酒红 `#260D12` × 雾灰 `#E8E4DF` × 浅玫 `#F0A3AE` | 暗哑光 | 营销战役、品牌重塑、创意机构提案 |
| `cream-espresso` | 奶油咖啡 | 奶油白 `#F8E8C8` × 浓缩咖啡棕 `#4A2C24` | 浅 | 独立出版、人文书籍、课程与内容品牌 |
| `neo-opulence` | 新奢暮光 | WGSN Future Dusk `#191224` × Cherry Lacquer `#D94A6B` × 液态金 `#D4AF37` | 暗哑光 | 奢品电商、潮流作品集、WGSN 趋势发布 |
| `post-natural` | 变革青洋红 | WGSN Transformative Teal `#0F4C5C` × Electric Fuchsia `#C83363` × 矿物白 `#F3F6F6` | 浅 | 科技奢品、生物科技、先锋设计机构 |
| `midnight-champagne` | 午夜香槟金 | 午夜蓝 `#0D1526` × 香槟金 `#E8C77B` × 莓红 `#C84B7A` | 暗 | 汽车/新能源销量复盘与广播级数据大屏 |
| `seasalt-abyss` | 海盐深墨 | 深墨蓝 `#121E26` × 海盐青 `#77B7C5` × 琥珀 `#F0B86E` | 暗 | 云原生遥测、工程架构与高密度数据汇报 |

---

## 调用方式（与 Folovo 联动）

- 动态获取当前项目最匹配的 3 套非 AI 味方向：`folovo deck --studio-directions`（或 MCP `folovo_export(format="studio_directions", ...)`）
- 指定任意色系渲染无框高定画册：`folovo deck --studio spec.json --style architectural-monograph --theme <theme-id> --frameless`
- 记录用户拒绝或偏好的色系：`python3 -m folovo.preference_learning record --kind taste ...`，合成后的 `my-taste-learned.json` 会自动参与下一次 `art_director` 选色并剔除已拒绝配色。
