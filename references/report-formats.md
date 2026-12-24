# 报告格式、依赖和适用范围

在运行技能的 Python 环境安装 PyYAML。XLSX 可选安装 openpyxl 3.1+，建议同时安装 defusedxml。
PDF 依赖 Poppler 的 pdfinfo、pdftotext、pdftoppm。扫描 PDF 与 PNG、JPG 截图需 Tesseract。
Debian/Ubuntu 可使用以下命令。其他系统请核实软件包名称，不自动更改宿主环境。

```bash
sudo apt-get install poppler-utils tesseract-ocr tesseract-ocr-chi-sim tesseract-ocr-eng
python3 -m pip install 'openpyxl>=3.1,<4' defusedxml
tesseract --list-langs
```

默认 chi_sim+eng，英文资料可传 --lang eng。PDF 文本不足 5 字符的页面自动尝试 OCR。含少量页眉的图片页面可能漏检，使用 --ocr 复查。
加密文件、复杂跨列、多页合并表头、手写、图表、旧版 XLS、未缓存的公式等不能保证识别。PDF 最多 100 页、文件最多 40 MiB。只处理可信文件，在低权限、限制资源的环境使用。外部程序错误、依赖缺失或空文档会失败，不能据此认定无指标。
CSV/TXT 应使用 UTF-8。表格推荐一行一项，列顺序为日期、中文项目或缩写、数值、单位、参考范围。XLSX 页码代表工作表序号。
简单报告结果和标签后紧跟数值的版式适配较好。OCR 可能把小数点、参考区间和实测值认错。review_lines 只提示部分未识别的已知项目。
文本摘录限带冒号的单行影像所见、检查结论、医生建议和部分尿检条目。不会识别所有影像报告或检验项目。

## 查询标识

- 身体组成：bodyfat、fat_mass、lean_mass、muscle、water、visceral。内脏脂肪等级需要结合设备口径。
- 人体测量：height、weight、BMI、waist、hip、neck。
- 心血管：systolic、diastolic（组合血压带 mmHg）、pulse、TC、TG、LDL-C、HDL-C。
- 其他：GLU、HbA1c、ALT、AST、GGT、TBIL、UA、Cr、UREA、TSH、WBC、RBC、PLT、HGB、note。
- 完整匹配词和接受单位见 scripts/extract_report.py。字段有限，自由文本不等于完整结构化病历。

## 身体成分估算

实测或设备报告体脂百分数通过 --percent 传入。搭配同期体重计算脂肪量和去脂体重，去脂体重不等于肌肉量。
仅在本人明确要求估算时，用 --age 与 --sex 代替 --percent。示例为虚构成人。
```bash
python3 scripts/composition.py --kg 81 --cm 180 --age 40 --sex male
```
采用 Deurenberg 等成人回归方程，依据 https://pubmed.ncbi.nlm.nih.gov/2043597/ 。
本工具限制年龄 18 到 83 岁。原研究估计标准误约 4.1 个百分点，不能理解为个体误差保证。
年龄及公式要求的性别变量不能猜测。儿童、孕期、体型特殊等情况不机械套用。
不可作为诊断或用药依据。估算不自动写入，不将预测结果作为仪器测量记录。
