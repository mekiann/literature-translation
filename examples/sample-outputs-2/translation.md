# Bilingual translation (SAMPLE 2 -- not an official case)

## P001 (paragraph)

> SAMPLE INPUT 2 -- created by the skill author for local testing only. This is NOT an official case, NOT a real paper, and NOT a test answer. It exists only to exercise the table, equation, caption and already-in-target-language paths of extract_text.py / segment.py / glossary.py / verify.py end to end.

样本输入 2——由 Skill 作者创建，仅用于本地测试。这不是正式案例，不是真实论文，也不是测试答案。它仅用于端到端演练 extract_text.py、segment.py、glossary.py 和 verify.py 的表格、公式、图注与已是目标语言的段落处理路径。

*Rationale: Sample disclaimer paragraph; translated literally.*

## P002 (heading)

> An Oxygen Evolution Reaction Catalyst with Low Overpotential

一种低过电位的氧析出反应催化剂

*Rationale: Title; glossary terms applied: oxygen evolution reaction -> 氧析出反应, overpotential -> 过电位, catalyst -> 催化剂.*

## P003 (heading)

> Abstract

摘要

*Rationale: Section heading.*

## P004 (paragraph)

> The oxygen evolution reaction limits the efficiency of water splitting. We report a nickel-iron catalyst whose overpotential at 10 mA cm-2 is 0.32 V, which is 40% lower than the overpotential of the commercial catalyst reported by Wang & Li (2022). The Tafel slope is 48 mV dec-1, and the catalyst retains 95% of its activity after 100 hours.

氧析出反应限制了水分解的效率。我们报告了一种镍铁催化剂，其在 10 mA cm-2 下的过电位为 0.32 V，比 Wang & Li (2022) 报告的商业催化剂的过电位低 40%。塔菲尔斜率为 48 mV dec-1，该催化剂在 100 小时后仍保留 95% 的活性。

*Rationale: Glossary: oxygen evolution reaction -> 氧析出反应; overpotential -> 过电位; Tafel slope -> 塔菲尔斜率; nickel-iron catalyst -> 镍铁催化剂; water splitting -> 水分解. Citation Wang & Li (2022) kept verbatim.*

## P005 (paragraph)

> The results confirm the trend.

结果证实了这一趋势。

*Rationale: Short body sentence; translated literally.*

## P006 (heading)

> 1. Introduction

1. 引言

*Rationale: Section heading.*

## P007 (paragraph)

> Water splitting needs a better oxygen evolution reaction catalyst, but most catalysts degrade quickly. As shown in Eq. (2), the overpotential depends on the Tafel slope, and a lower Tafel slope means faster kinetics (Chen, 2020). Without a stable catalyst, the device cannot run for more than 24 hours, and it fails when the current exceeds 50 mA cm-2.

水分解需要更好的氧析出反应催化剂，但大多数催化剂降解很快。如 Eq. (2) 所示，过电位取决于塔菲尔斜率，较低的塔菲尔斜率意味着更快的动力学 (Chen, 2020)。没有稳定的催化剂，器件运行不能超过 24 小时，并且当电流超过 50 mA cm-2 时会失效。

*Rationale: Glossary applied; negation 'Without'/'cannot'/'fails' kept as 没有/不能/失效; Eq. (2) and (Chen, 2020) kept verbatim.*

## P008 (caption)

> Figure 1. Polarization curves for the catalysts in Table 1 show that the nickel-iron catalyst reaches 10 mA cm-2 at the lowest potential. The curves were recorded at 25 °C in 1 M KOH.

图 1. 表 1 中催化剂的极化曲线表明，镍铁催化剂在最低电位下达到 10 mA cm-2。曲线在 25 °C、1 M KOH 中记录。

*Rationale: Caption; Figure 1 / Table 1 numbers kept; glossary terms applied.*

## P009 (table)

> Catalyst          Overpotential (V)    Tafel slope (mV dec-1) NiFe/C            0.32                 48 Pt/C              0.45                 71 IrO2              0.38                 62

催化剂          过电位 (V)    塔菲尔斜率 (mV dec-1)
NiFe/C            0.32                 48
Pt/C              0.45                 71
IrO2              0.38                 62

*Rationale: Table translated cell by cell; column order and all numbers kept.*

## P010 (heading)

> 2. Methods

2. 方法

*Rationale: Section heading.*

## P011 (paragraph)

> The catalyst was prepared by a hydrothermal method at 180 °C for 12 hours. The loading was 0.5 mg cm-2 on carbon paper. The catalyst was tested against a reference electrode, and it showed drift after 100 cycles.

催化剂采用水热法在 180 °C 下制备 12 小时。载量为碳纸上 0.5 mg cm-2。催化剂与参比电极对照测试，它在 100 次循环后出现漂移 [AMBIGUOUS: 'it' 指催化剂还是参比电极，原文不明]。

[UNCERTAIN/AMBIGUOUS note] 'it' could refer to the catalyst or the reference electrode; the source is ambiguous

*Rationale: Glossary applied; ambiguous pronoun 'it' kept as 它 with an [AMBIGUOUS] marker, not resolved by guessing.*

## P012 (equation)

> E = E0 + 0.059 log(j/j0)    (2)

E = E0 + 0.059 log(j/j0)    (2)

*Rationale: Equation copied verbatim, including the equation number.*

## P013 (paragraph)

> 本工作得到了国家自然科学基金的支持。实验数据已存入公共数据库。

本工作得到了国家自然科学基金的支持。实验数据已存入公共数据库。

*Rationale: [NOTE: already in target language] copied unchanged.*

## P014 (heading)

> References

参考文献

*Rationale: Section heading.*

## P015 (reference)

> [13] Wang & Li, Nature Catalysis, 2022.

[13] Wang & Li, Nature Catalysis, 2022.

*Rationale: Citation entry copied verbatim.*

## P016 (reference)

> [14] Chen, Journal of Electrochemistry, 2020.

[14] Chen, Journal of Electrochemistry, 2020.

*Rationale: Citation entry copied verbatim.*
