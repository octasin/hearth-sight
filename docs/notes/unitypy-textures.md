# UnityPy 纹理扫描模式（Data/Win bundle）

对游戏 `Data/Win/` 下 `.unity3d` bundle 扫描提取 Texture2D 的 API 要点。
**以下四条 2026-08-22 活体实测**（样本 cardtexture_base_dede-…-texture-0.unity3d）：

1. **名称在 `data.m_Name`，`obj.name` 是 None**——必须先 `obj.read()`：

```python
for obj in env.objects:
    if obj.type.name != "Texture2D":
        continue
    data = obj.read()
    name = data.m_Name      # 实测 'HS4-006_D'
```

2. **texture bundle 的 container key 是 32 位 hex 哈希**（实测
   `a78cf2091f722504baf14f49808fda97`），与 dbf.unity3d 的
   `Assets/Game/DBF-Asset/NAME.asset` 可读路径不同——定位纹理只能靠 `m_Name`。
3. **导出**：`data.image` → PIL Image（实测 512×512 RGBA），`img.save()` 即可；
   `data.m_TextureFormat` 是整数 format code（实测 12）。
4. **版本清零是全 bundle 的**：texture bundle 同样触发
   `FALLBACK_UNITY_VERSION` 警告——36.2.0 起的清零不止 dbf（见
   dbf结构.md Unity bundle 头节），任何 UnityPy 加载都需 fallback。

规模：`Data/Win/` 共 ~10,781 文件（2026-08-22），其中 texture bundle 938 个
（2026-07 研究时 ~910，随版本缓增）；单 texture bundle 通常只含 1 个
Texture2D + AssetBundle 对象；bundle 文件名自带 locale 与 hex 段（如
`cardtexture_base_dede-61754518-texture-0.unity3d`）。

## 卡框命名规律（2026-07-29 研究记录，未逐条复验）

搜 "Frame" 只会命中 UI 框架，不是卡牌边框。卡牌边框的实际命名：

- **手牌卡框**：`Card_Inhand_Ability/Minion/Weapon/Hero/Quest_*`（按职业变体）、
  `Card_Inhand_Generic`、`Card_Inhand_Multiclass_Ribbon`、
  `Card_Inhand_RacePlate_*`、`Card_InHand_*_Silhouette*`（剪影）
- **回响/特效框**：`AbilityCard_Echo_*` / `WeaponCard_Echo_*` /
  `MinionCard_Echo_*` / `HeroCard_Echo_*`、`GenFX_*Card_*`
- **UI 部件**：`Card_Hand_*_Shadow`、`HeroBackplate*`、`CardTypeBanner`、
  `CardRunes_*`（DK 符文）

用途注：无当前消费端（生产 UnityPy 仅 dbf 解析）——本笔记为未来贴图/立绘/
卡框素材提取的 API 参考（用户 2026-08-22 裁决：没需求也记，不吃亏；先实测
再写）。

来源: _import/claude-memory/reference_unitypy_texture_scanning.md
（API 四条升级为 2026-08-22 实测；命名规律段保留 2026-07-29 研究原样、
标注未复验）
