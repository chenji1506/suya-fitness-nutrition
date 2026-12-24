# suya-fitness-nutrition 3.2.0

Community fitness and nutrition skill for Hermes Agent, with a local, opt-in health archive.
独立社区扩展，适合个人自主管理。代码和档案分开。无诊断或处方功能。

## 3.2.0 体检报告与身体成分

[完整导入、确认、纠错、查询与恢复指南](workflows/reports.md) · [依赖与字段](references/report-formats.md)

- 在本地预览 PDF、图片、CSV、TXT 或 XLSX。按页提取候选数据，未读页单独报告。识别范围有限，空结果不能证明指标不存在。
- 支持体脂率、肌肉量、腰臀围等记录，提供体脂估算、脂肪量、去脂体重、腰围比值和同单位趋势。无实测值时不会自动估算。
- 按成员分目录存放原件和已确认数据。旧档案保持原样。确认前校验来源、记录版本、同日冲突与重复报告。
- 当前版本不自动扫描旧 documents 目录。升级不会自动识别历史 PDF。使用报告功能前需主动选择文件。

在仓库根目录试用，无需建立档案。以下命令使用虚构输入。

```bash
python3 -B scripts/extract_report.py templates/example-report.csv
python3 -B scripts/composition.py --kg 80 --cm 180 --percent 25 --waist 80 --hip 100
```

基础安装需要 PyYAML。PDF 另需 Poppler，扫描件和截图需 Tesseract 与对应语言包，XLSX 需 openpyxl。缺少选装依赖时，部分测试可能跳过。不要把包含隐私的运行目录提交到 GitHub。

## 功能

- 营养分析、运动计划、体重管理、食品与补充剂评估、健康记录和趋势分析。
- 脚本支持 BMI、BMR、TDEE、宏量营养素、1RM 估算及按食用量换算标签数据。
- 可选 USDA FoodData Central 与 wger 网络查询。仅提供公共食品名或运动名，勿发送私人资料。
- 本地查询身高、体重、BMI、最近同日血脂、血压及补充剂。旧版 trend.py 处理体重，reports.py 支持多指标趋势。
- 训练与营养文件按需读取。报告候选需人工复核，不自动诊断或后台同步。

## 快速开始

### 交给智能体安装

可以把下面的提示词发给任何有权访问目标主机、执行终端命令和写入技能目录的智能体。
使用本地源码包时无需联网下载。只有聊天权限的智能体可以给出命令，但无法代为安装。

**先确认安装目标。** 本项目的安装脚本面向 Linux 上的 Hermes Agent。其他智能体可以代为执行。
如果要在另一个平台使用，请先核对该平台的技能格式、工具权限和数据目录。未确认兼容时，可以在源码目录单独运行 Python 工具。

```text
请帮我安装 suya-fitness-nutrition。优先使用我提供的源码包，否则从以下仓库获取源码。
https://github.com/chenji1506/suya-fitness-nutrition

确认目标主机、运行账户及智能体平台。目标不明确时先询问，不要默认安装到你自己的沙箱。
若目标是 Hermes，请确认实际 HERMES_HOME。若是其他平台，请按其官方机制评估兼容性，
不要运行面向 Hermes 的安装器或创建 .hermes。无法原生加载时说明限制并提供命令行用法。

在独立目录检查源码来源、版本、README.md、SKILL.md、install.sh 和依赖。
已有安装时先报告版本与本地改动，不要直接覆盖。首次安装到 Hermes 时按以下步骤操作。
1. 在仓库根目录预检，运行 bash install.sh check。失败则停止。
2. 确认没有重复安装后执行 bash install.sh install。
3. 进入目标主目录下的 skills/health/suya-fitness-nutrition，核对 SKILL.md 版本。
4. 在已安装目录运行 python3 -B scripts/food_label_calc.py --serving-g 40 --per-100g --protein 10。
预检会在本地检查档案结构。禁止初始化、迁移或改写 user-health，禁止展示体检数据。
不要上传私人文件、修改其他技能或重启服务。报告实际路径、版本和测试结果。
区分脚本运行成功与平台已加载技能。无法验证的项目请标为未验证。
```

### 交给智能体升级

```text
请检查 suya-fitness-nutrition 是否有适用的稳定更新。
优先使用我指定的版本或源码包，否则核对 https://github.com/chenji1506/suya-fitness-nutrition 的发行记录。
确认来源、目标平台、实际安装位置和本地修改。已是目标版本时跳过。不要降级或直接覆盖定制内容。
若目标不是 Linux 上的 Hermes，只使用已验证的对应平台升级方式，跳过以下 Hermes 安装命令。
若发现旧名 fitness-nutrition，请先核实是本项目的旧社区版并确认用户同意改名。
此时用 bash install.sh check 预检，通过后用 bash install.sh --migrate 代替同名升级。
遇到同名官方技能、来源不明或新旧目录并存时停止。核对原有 wger 脚本及其他扩展的保留结果。
同名升级时，在新版源码目录执行 bash install.sh check。
预检通过且没有未处理的定制冲突时，使用 bash install.sh --upgrade，记录旧版备份位置和恢复方法。
预检会在本地检查档案结构。禁止初始化、迁移或改写 user-health，禁止展示体检数据。
在安装目录运行 python3 -B scripts/food_label_calc.py --serving-g 40 --per-100g --protein 10，检查版本并报告结果。
失败时保留备份，不删除个人数据。需要回滚时先核对是否有后续变更。
```

### 在其他智能体中试用命令行

将以下命令交给具备终端权限的智能体，在解压后的仓库根目录运行。此示例不读取私人档案，也不注册技能。

```bash
python3 -B scripts/food_label_calc.py --serving-g 40 --per-100g --protein 10
```

示例按每 100 克含 10 克蛋白质换算，食用 40 克对应 4 克蛋白质。此测试不涉及联网接口。

## 手动安装到 Hermes Agent

使用运行 Hermes 的 Linux 用户，Python 3.9+、PyYAML 6、时区数据、Bash、GNU coreutils 和 flock。
请在可信的独立解压目录运行。先检查源码，避免同时运行其他安装器或写入健康档案。
当前 Python 缺少 PyYAML 时可在对应虚拟环境执行 python3 -m pip install -r requirements.txt。
安装器不更改 Python 依赖、服务、记忆、个人档案或其他技能。HERMES_HOME 应是实际使用的绝对目录，未设时默认 ~/.hermes。

```bash
cd suya-fitness-nutrition
bash install.sh check
```

check 运行离线测试、检查档案核心结构及同名技能。status=absent 代表没有档案。
现有用户请先确认 status=existing，核对目标目录与实际技能身份。
旧档案出现 blocked 或意外 absent 时先核实路径和权限，不要初始化。
安装器只保留下文列明的三个旧文件，其他定制不会自动合并，升级前先检查差异，特别是同名官方技能及外部查询客户端。

- 首次安装执行 bash install.sh install
- 从同名 suya-fitness-nutrition 升级执行 bash install.sh --upgrade
- 回滚使用安装输出的 bash install.sh rollback fn3-XXXXXXXX，将编号换成实际值。回滚会另存撤下的代码版本。
- 升级前已有技能会移到当前 Hermes 主目录 backups/fn3-XXXXXXXX/previous。保留解压包用于回滚。
- 首次安装没有旧版可恢复。如需卸载，把安装目录移到 skills 之外。保留独立档案。
- 目标目录为 skills/health/suya-fitness-nutrition。技能与备份目录须在同一文件系统。不要在切换过程中中断安装。
- 新会话中核对实际加载版本和工具调用。建议仅使用本人可信私聊。

## 档案与隐私

数据位于当前 Hermes 主目录下的 user-health。兼容 V1.4 核心布局。允许档案根目录链接到本人控制的可信目录。
若发生意外中断，先检查 .suya-history/pending 与对应备份。禁止盲删标记。
check 只检查五个核心文件、CSV 结构与日期、基本 YAML 结构等，不保证所有字段正确。
只有新用户确认希望建档且状态为 absent 时，才在项目目录依次执行

```bash
python3 scripts/archive.py init
python3 scripts/archive.py init --apply
```

需要 Linux renameat2 支持。拒绝覆盖已有目录和断链。空白档案不生成虚构记录。
创建 profile.yaml 和 health-records 下的 measurements.csv、blood-pressure.csv、lab-results.csv、medical-history.yaml，
以及 nutrition、fitness、documents、reports 空目录。可选资料由用户按需添加。首次录入见 workflows/write.md。

```bash
python3 scripts/archive.py check
python3 scripts/query.py body
python3 scripts/trend.py
python3 scripts/food_label_calc.py --serving-g 40 --per-100g --protein 10
```

未录入数据时查询会失败，趋势需要至少两个有效测量日。日期按 Asia/Shanghai 处理。
scripts/manage.py 通过标准输入接收 JSON，默认预检，明确授权后使用相同输入加 --apply。
支持 baseline、weight、bp、labs、register、supplement 和 undo。写入前在 .suya-history 保留受影响文件副本。
撤销需要备份编号及写后状态一致。YAML 写入可能改变注释和排版。请另做受保护的离线备份。
脚本锁仅约束配合的工具。一次只操作一个人的档案。文件和终端记录未自动加密。
禁止提交或向他人发送用户目录、备份、报告、命令历史、查询输出或令牌。工具输出可能进入模型和会话日志。
两个联网脚本独立运行。可选 USDA_API_KEY 从环境注入，外部服务的可用性、条款和数据许可单独适用。
仅在核实适用市场、标签日期和权威来源后使用营养标准。估算不能替代医疗评估。

## 开发与来源

测试命令为 python3 -B -m unittest discover -s tests -v。测试仅用临时虚构数据，不访问网络。
独立维护的 MIT 社区项目，沿用 Hermes Agent Fitness Nutrition 的能力设计。
上游作者 Hailey Marshall。未获官方背书。同名版本切换时注意备份。
https://hermesagent.com/docs/user-guide/skills/optional/health/health-fitness-nutrition
https://github.com/NousResearch/hermes-agent

## 3.0.1 升级注意事项

--migrate 和 --upgrade 将旧目录中的 scripts/nutrition_search.py、references/FORMULAS.md 原样带入新版。
scripts/wger_lookup.py 仅在内容与已知 3.0.0 旧客户端 SHA-256 完全一致时替换，其他本地版本原样保留。
优先保留并不保证被保留脚本正确。升级前检查可信性，升级后比对校验值并测试。三个路径的链接或空文件会阻止升级。
缺失的旧扩展无法凭空恢复。纯净安装包含 fdc_lookup.py 和 body_calc.py，未捆绑上述两个可选旧文件。
不要把带有私人扩展的已安装目录打包发布。

内置 wger 客户端使用 exerciseinfo 列表分页及本地多语言匹配。运行 python3 scripts/wger_lookup.py refresh
可预热缓存。默认有效期 7 天，缓存 ~/.cache/hermes-fitness/fitness-nutrition-v3.json 与旧客户端隔离。
search squat --limit 5 返回 suggestions，detail 后跟动作 ID，列表按 ID 过滤后逐项核对，未命中时尝试缓存摘要。
摘要含 summary_only 标记，不能当作完整动作详情。search、detail 可追加 --offline。
缓存过期且刷新失败时输出警告，强制刷新失败会返回非零。首次搜索需要联网。服务端字段和可用性需要在实际网络验证。
保留的本地客户端可能使用不同缓存路径及参数，请先检查 --help。

## 3.1.0 从旧名称迁移

仓库与技能标识统一为 suya-fitness-nutrition。保留旧缓存名、上游链接和原版权声明。
若当前安装的是本项目旧版本 skills/health/fitness-nutrition，请先核对它属于社区扩展。
不要对其他来源的同名技能使用迁移命令。先在独立解压目录运行 bash install.sh check，
再执行 bash install.sh --migrate。此操作会将旧技能移至快照，在新路径安装并按上述规则保留扩展。
不会创建旧名别名。两个目录同时存在时停止。首次安装和后续同名升级分别用 install 和 --upgrade。
健康档案继续使用原 user-health，禁止重复初始化。迁移前核对自定义脚本中的绝对路径。
成功后将 SOUL.md、MEMORY.md 和定时任务中指向该技能的旧名及路径改为新名。
新会话核实工具调用。回滚时使用本安装器打印的命令恢复旧目录，并同步撤回手工修改的引用。
