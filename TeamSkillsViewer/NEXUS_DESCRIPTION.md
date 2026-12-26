# TeamSkillsViewer — 上阵武学配装器 / Team Loadout Editor (Agent-Ready)

## 简短摘要 / Short Description

**中文：** 《逸剑风云决》独立存档配装工具：按六类武学修改上阵角色技能槽并写回存档；还能把工具包交给 AI Agent，读取你的存档后直接生成个性化配装方案，你在软件里导入并应用。

**English:** A standalone save loadout editor for Wandering Sword: edit the 4 skill slots of each of the 6 skill categories for your active party and write them back to the save. You can also hand the toolkit to an AI agent — it reads your save and builds a personalized JSON loadout that you import and apply in the app.

## 说明（中文）

《逸剑风云决》PC 版存档配装工具。读取本地存档，识别当前上阵角色（`FightTeamInfos`）以及所有已入队队友（`TeamInfos`），按游戏内分类（普攻 / 二式 / 三式 / 绝式 / 轻功 / 心法）查看已学武学，并为每个分类的 4 个槽位自由选择武学；支持方案 JSON 的导入、导出、校验和写入最新存档。写入前会自动备份原存档，写入后会重新读取校验。

不需要安装 Python，不需要 UE4SS 或任何 Mod 加载器，也不会修改游戏安装目录。**解压到任意位置，直接双击 `TeamSkillsViewer.exe` 即可使用**（不是解压进游戏根目录的 mod）。

### 主要功能
- 左侧选择角色（上阵 / 在队），右侧为六类武学各 4 个槽位选择武学；槽位 1 为自动战斗首选，1→4 为同类技能选择顺序
- 支持方案 JSON「导入方案… / 导出方案… / 应用最新本地方案 / 还原为当前存档」
- 写入最新存档前自动备份到 `%LOCALAPPDATA%\Wandering_Sword\Saved\TeamSkillsBackups\`，写入后重新读取校验
- 检测到游戏进程运行时拒绝写入，避免被游戏覆盖
- 纯本地运行：不联网、不上传任何数据、无遥测

### AI Agent 协作配装（本工具特色）
工具包附带 `AGENT` 文件夹，可整体交给支持本地文件/命令行的 AI Agent：
- `AGENT/TeamSkillsCLI.exe`：命令行助手（读取存档、导出/校验方案，无需 Python）
- `AGENT/AGENT_使用说明.md`：给 Agent 的完整规则、命令和自动战斗评估逻辑
- `AGENT/AGENT_PROMPT.txt`：可直接复制给 Agent 的提示词模板

推荐流程：
1. 把压缩包（或 `AGENT` 文件夹）和你的存档 `.sav` 发给 Agent，让它先读 `AGENT/AGENT_使用说明.md`；
2. Agent 用 `TeamSkillsCLI.exe --text --save <存档>` 读取你实际已学的武学，生成个性化 `建议方案.json`，并用 `--apply-plan`（不加 `--write`）做试运行校验；
3. 你在 `TeamSkillsViewer.exe` 中「导入方案…」→ 确认角色 →「应用修改到最新存档」。
默认情况下 Agent 只生成和校验方案、不直接写存档，最终写入始终由玩家在软件里确认操作。

### 快速开始
1. 将整个文件夹解压到任意位置；完全退出游戏后再写入存档。
2. 双击 `TeamSkillsViewer.exe`，自动寻找最新存档：`%LOCALAPPDATA%\Wandering_Sword\Saved\<SteamID>\SaveGames\*.sav`（找不到可点「选择存档…」手动选择）。
3. 左侧选角色，右侧用下拉框选择每个槽位的武学。
4. 点「应用修改到最新存档」并确认，原存档自动备份。
5. 回到游戏重新读档即可看到新装配。

压缩包附带的 `五人配装方案.json` 是示例方案，可直接替换成你自己的方案。

### 需求与注意事项
- 游戏平台：Steam PC 版（基于 2026-12 的存档结构制作，游戏大版本更新后可能需等待工具更新）
- 启动时会弹出「使用前声明」（作者 elongou、免费分享、禁止倒卖），可随时点工具栏「关于 / 声明」再次查看；这是本独立工具自身的启动声明，不会在游戏内弹任何提示
- 修改存档前建议保留自己的备份；工具写入前会自动备份，但仍请谨慎操作
- 修改存档可能影响成就或云同步判定，请自行评估风险
- 部分杀毒软件或 Windows SmartScreen 可能对 PyInstaller 打包的单文件 exe 误报，可先用压缩包内 `SHA256SUMS.txt` 校验文件完整，再选择「仍要运行 / 更多信息」

### 署名 / Credits
- 作者 / Author：**elongou**
- 本工具免费分享，禁止倒卖。如果你付费购买了本工具，请立即申请退款并向平台举报。

---

## Description (English)

A standalone save loadout editor for **Wandering Sword** (PC Steam). It reads your local save, lists active party members (`FightTeamInfos`) and all recruited companions (`TeamInfos`) with their learned skills grouped into the game's 6 categories (Basic / Tier 2 / Tier 3 / Ultimate / Lightness / Inner Art), and lets you pick skills for all 4 slots of each category. Loadout JSON files can be imported, exported, validated and applied to the latest save. A backup is created automatically before every write and the written save is verified by re-reading it.

No Python install, no UE4SS and no mod loader required; the game installation is not touched. **Extract anywhere and run `TeamSkillsViewer.exe`** (this is not a mod that goes into the game root folder).

### Key Features
- Pick a character on the left (active or in party), choose skills for the 4 slots of each of the 6 categories on the right; slot 1 is the first choice for auto-battle, order 1→4
- Loadout JSON: Import / Export / Apply local plan / Revert to current save
- Automatic backup before writing to `%LOCALAPPDATA%\Wandering_Sword\Saved\TeamSkillsBackups\`, plus read-back verification
- Refuses to write while the game process is running, so the game cannot overwrite your changes
- Fully offline: no network access, no data upload, no telemetry

### AI Agent Assisted Loadout (highlight feature)
The toolkit includes an `AGENT` folder that can be handed to a desktop AI agent with local file / command-line access:
- `AGENT/TeamSkillsCLI.exe` — CLI helper (reads save, exports / validates loadouts; no Python needed)
- `AGENT/AGENT_使用说明.md` — full rules, commands and auto-battle evaluation logic for the agent
- `AGENT/AGENT_PROMPT.txt` — a ready-to-copy prompt template for the agent

Recommended workflow:
1. Send the archive (or the `AGENT` folder) plus your `.sav` save to an agent and have it read `AGENT/AGENT_使用说明.md` first;
2. The agent runs `TeamSkillsCLI.exe --text --save <save>` to read the skills you actually learned, builds a personalized `loadout.json`, and dry-run validates it with `--apply-plan` (without `--write`);
3. You open `TeamSkillsViewer.exe`, click Import Plan, confirm the characters, then click Apply to latest save.
By default the agent only generates and validates the plan and never writes the save — the final write is always confirmed by the player in the app.

### Quick Start
1. Extract the whole folder anywhere. Close the game completely before applying changes.
2. Run `TeamSkillsViewer.exe`. It auto-detects the newest save in `%LOCALAPPDATA%\Wandering_Sword\Saved\<SteamID>\SaveGames\*.sav` (use "选择存档…" / Select Save if not found).
3. Pick a character on the left and choose skills with the dropdowns on the right.
4. Click "应用修改到最新存档" (Apply to latest save) and confirm; the original save is backed up automatically.
5. Reload your save in-game to see the new loadout.

The bundled `五人配装方案.json` is a sample plan you can replace with your own.

### Requirements & Notes
- Steam PC version (built against the 2026-12 save structure; a major game update may require a tool update)
- A startup usage notice (author elongou, free, not for sale) is shown; you can reopen it anytime via About/Notice. This is the standalone tool's own notice and never appears inside the game
- Keep your own save backups; the tool backs up automatically before writing, but proceed with care
- Save editing may affect achievements or cloud sync checks — use at your own risk
- Some antivirus tools or Windows SmartScreen may flag PyInstaller single-file executables; verify the file with `SHA256SUMS.txt` included in the archive before choosing "Run anyway / More info"

### Credits
- Author: **elongou**
- This tool is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
