====================================================================
 逸剑风云决 · 上阵武学配装器  /  Wandering Sword - Team Skills Viewer
 Version 1.0.0  (Windows x64, standalone)
 作者 / Author: elongou
====================================================================

 本工具免费分享，禁止倒卖！如果你付费购买了本工具，说明你被倒卖了，
 请立即申请退款并向平台举报。作者：elongou。

 This is a FREE fan-made tool by elongou. NOT FOR SALE. If you paid for
 it, you were scammed — request a refund and report the seller.

====================================================================

【中文说明】

一、这是什么
------------
《逸剑风云决》PC 版存档配装工具。读取本地存档，识别当前上阵角色（FightTeamInfos）
以及所有已入队队友（TeamInfos），按游戏内分类（普攻 / 二式 / 三式 / 绝式 / 轻功 / 心法）
查看已学武学，并为每个分类的 4 个槽位自由选择武学；支持方案 JSON 的导入、导出、
校验和写入最新存档。写入前会自动备份原存档，写入后会重新读取校验。

不需要安装 Python，不需要 UE4SS 或任何 Mod 加载器，也不会修改游戏安装目录。
解压后直接双击 TeamSkillsViewer.exe 即可使用。

二、快速开始
------------

启动时会弹出「使用前声明」（作者 elongou、免费分享、禁止倒卖）；
以后可随时点工具栏「关于 / 声明」再次查看。导出的方案 JSON 也会自动写入
author / license / notice 字段，保留作者与免费声明。
1. 将整个文件夹解压到任意位置（桌面、文档、D 盘目录都可以）。
2. 完全退出游戏后再写入存档（工具检测到游戏进程运行时会拒绝写入，避免被游戏覆盖）。
3. 双击 TeamSkillsViewer.exe。程序会自动寻找最新存档：
   %LOCALAPPDATA%\Wandering_Sword\Saved\<SteamID>\SaveGames\*.sav
   如果没有自动找到，点右上角「选择存档…」手动选择 .sav 文件。
4. 在左侧选择要修改的角色：
   - ● 表示已纳入本次配置；○ 表示不写入该角色。
   - 上阵 = 当前出战；在队 = 已加入队伍但未上阵。
   - 改N = 该角色相对当前存档有 N 个槽位待修改。
5. 在右侧用下拉框选择每个槽位的武学。每类 4 个槽位，槽位 1 为自动战斗首选，
   槽位 1→4 是游戏自动战斗同类技能内的选择顺序。
6. 点右上角「应用修改到最新存档」，确认后写入。原存档会自动备份到：
   %LOCALAPPDATA%\Wandering_Sword\Saved\TeamSkillsBackups\
7. 回到游戏重新读档即可看到新装配。若游戏里仍显示旧装配，请确认读取的是最新存档。

三、方案功能
------------
- 「导入方案…」：选择 JSON 方案文件，弹窗中可勾选本次要配置的角色（支持“全选 /
  全不选 / 仅方案中有”）。方案里不存在或未学会的武学会给出提示并被跳过。
- 「导出方案…」：把当前界面中选中角色的 4×6 槽位导出为 JSON，方便分享或备份。
- 「应用最新本地方案」：读取工具同目录下的「五人配装方案.json」或「配装方案.json」，
  校验后写入最新存档。本压缩包附带的「五人配装方案.json」是示例方案，可直接替换成
  你自己的方案；如果示例角色或武学在你的存档中不存在，会提示并忽略。
- 「还原为当前存档」：放弃尚未写入的界面修改，恢复为当前存档的装配。
- 「选择配置角色…」：重新勾选本次要写入的角色。

四、AI Agent 实时配装协作（压缩包已附带）
------------------------------------------------
本工具包可以和 AI Agent 一起使用：把解压后的 AGENT 文件夹（或整个压缩包）
和你的存档 .sav 直接发给支持本地文件/命令行操作的 Agent，它可以读取你
存档里实际已学武学，实时生成个性化方案 JSON。

AGENT 文件夹包含：
- TeamSkillsCLI.exe      命令行助手（无需 Python，读取存档/导出/校验方案）
- AGENT_使用说明.md      给 Agent 的完整规则、命令和自动战斗评估逻辑
- AGENT_PROMPT.txt       可直接复制给 Agent 的提示词模板

推荐流程：
1. 在 TeamSkillsCLI.exe 同目录执行 --text --save <存档>，查看已学武学；
2. Agent 生成 建议方案.json；
3. 用 --apply-plan 建议方案.json --save <存档> 试运行校验（不加 --write 不会写存档）；
4. 玩家在 TeamSkillsViewer.exe 中「导入方案…」→ 确认角色 →「应用修改到最新存档」。
默认情况下 Agent 只生成和校验方案，不直接写存档；写入前请完全退出游戏。

五、注意与安全说明
------------------
- 本工具是粉丝制作的非官方工具，与游戏开发商/发行商无关。
- 修改存档前建议保留自己的备份；工具写入前会自动备份，但仍请谨慎操作。
- 只读取本地存档，不联网、不上传任何数据、不包含遥测。
- 修改存档可能影响成就或联机/云同步判定，请自行评估并自行承担风险。
- 建议只让游戏读取本工具写入后的存档；游戏运行期间不要写入。
- 当前版本基于 2026-12 的 PC Steam 版存档结构制作。游戏大版本更新后如存档格式变化，
  可能需要等待工具更新；遇到问题时先用自动备份还原。
- 部分杀毒软件或 Windows SmartScreen 可能对 PyInstaller 打包的单文件 exe 误报，
  可先用压缩包内 SHA256 校验值确认文件完整，再选择“仍要运行 / 更多信息”。
- 界面语言为简体中文；角色名与武学名来自游戏中文数据。

六、常见问题
------------
Q: 提示“未找到存档文件”？
A: 先运行游戏并存一次档；确认存档位于上述路径；或点「选择存档…」手动选择。
Q: 提示“检测到游戏进程正在运行”？
A: 请完全退出游戏（不是只回到主菜单），再点应用。
Q: 为什么某个队友不在左侧列表？
A: 工具只识别存档 TeamInfos 中已入队的角色；未结识、未入队或 Mod 新增角色不会显示。
Q: 为什么主角切换武器系后只看到该武器系的 4 个槽？
A: 普攻/二式/三式/绝式按武器系分别保存，切换只查看/修改对应武器系；
   轻功和心法为全武器系共用。
Q: 写入后游戏里没变化？
A: 确认游戏读取的是写入的那个存档槽，并完全退出后重新进入游戏读档；
   若被游戏内旧存档覆盖，可用 TeamSkillsBackups 里的备份恢复后重新写入。
Q: 怎么让 AI 帮我根据存档实时配装？
A: 把压缩包里的 AGENT 文件夹和你的存档 .sav 发给 Agent，并让它先阅读
   AGENT/AGENT_使用说明.md（或用 AGENT_PROMPT.txt 模板）。Agent 会用
   TeamSkillsCLI.exe 读取存档并生成 JSON，你在主程序里导入应用即可。

--------------------------------------------------------------------
【English】

What it is
----------
A standalone save-loadout editor for Wandering Sword (PC). It reads your local save,
lists active/recruited characters and their learned skills, and lets you choose skills
for all 6 categories (Basic / Tier 2 / Tier 3 / Ultimate / Lightness / Inner Art),
4 slots each. JSON loadouts can be imported, exported, validated, and applied to the
latest save. A backup is created automatically before every write, and the written
save is verified by re-reading it.

No Python install, no UE4SS, and no mod loader required. The game installation is not
modified. Extract anywhere and run TeamSkillsViewer.exe.

AI Agent assisted loadout: the included AGENT folder contains TeamSkillsCLI.exe,
AGENT_使用说明.md, and AGENT_PROMPT.txt. Give the AGENT folder plus your .sav save to
a desktop AI agent; it can read your learned skills and build a personalized JSON
loadout. By default the agent only generates and dry-run validates the JSON; you
import it in TeamSkillsViewer.exe and click Apply yourself.

Quick start
-----------
1. Extract this folder anywhere.
2. Close the game completely before applying changes.
3. Run TeamSkillsViewer.exe. It auto-detects the newest save in:
   %LOCALAPPDATA%\Wandering_Sword\Saved\<SteamID>\SaveGames\*.sav
   Use "选择存档…" (Select Save) if it cannot find your save.
4. Pick a character on the left, choose skills with the dropdowns on the right.
   Slot 1 is the first choice for auto-battle; slots are evaluated 1 to 4.
5. Click "应用修改到最新存档" to write to the latest save. A backup is stored in:
   %LOCALAPPDATA%\Wandering_Sword\Saved\TeamSkillsBackups\
6. Reload your save in game.

Notes
-----
- The UI is in Simplified Chinese; character and skill names come from the game's
  Chinese data.
- The included "五人配装方案.json" is a sample loadout. Replace it with your own or use
  "导出方案…" to create one. Unknown characters/skills in a plan are skipped with a notice.
- Fan-made, unofficial tool. Not affiliated with the developer or publisher.
- Local only: no network access, no telemetry, no data collection.
- Editing saves may affect achievements or cloud saves; use at your own risk and keep backups.
- Built for the PC Steam save format as of December 2026. A major game update may require
  an updated tool build.
- Some antivirus tools/SmartScreen may flag PyInstaller single-file executables.
  Verify the SHA256 checksum in the release and allow it only if you trust the source.

License / Credits
-----------------
Author: elongou. This tool is FREE — do not buy it from resellers.
Free for personal, non-commercial use. Do not sell or bundle into paid products.
Wandering Sword and all game assets belong to their respective owners.
See LICENSE.txt for full usage terms.
====================================================================