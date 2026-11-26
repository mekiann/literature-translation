# Bilingual translation — SAMPLE OUTPUT

> SAMPLE — produced by the local test run on examples/sample-source.txt
> (invented excerpt, not an official case, not a real paper).

## P001

> SAMPLE INPUT -- created by the skill author for local testing only. This is NOT an official case, NOT a real paper, and NOT a test answer. It exists only to exercise extract_text.py / segment.py / glossary.py / verify.py end to end.

样本输入——由 Skill 作者创建，仅用于本地测试。这不是正式案例，不是真实论文，也不是测试答案。它仅用于端到端演练 extract_text.py、segment.py、glossary.py 和 verify.py。

*Rationale: Sample disclaimer paragraph; translated literally.*

## P002

> A Graph Neural Network Approach to Catalyst Screening

一种基于图神经网络的催化剂筛选方法

*Rationale: Title; glossary term applied.*

## P003

> Abstract

摘要

*Rationale: Section heading.*

## P004

> Graph neural networks have attracted attention for catalyst screening. However, previous models did not account for surface defects, and they failed when the temperature exceeded 300 °C. In this work, we report a graph neural network that predicts adsorption energies within 0.12 eV of density functional theory values for 1,248 structures.

图神经网络在催化剂筛选中受到关注。然而，先前的模型未考虑表面缺陷，并且当温度超过 300 °C 时会失败。在本工作中，我们报告了一种图神经网络，它对 1,248 个结构预测的吸附能与密度泛函理论值的偏差在 0.12 eV 以内。

*Rationale: Glossary: graph neural network -> 图神经网络; negation 'did not' / 'failed' kept as 未/失败.*

## P005

> 1. Introduction

1. 引言

*Rationale: Section heading.*

## P006

> Catalyst screening is slow because density functional theory calculations are expensive. A single calculation can take 12 hours on 64 cores, and screening 1,248 candidates therefore requires months of compute time. Graph neural networks offer a faster alternative, but only if the model is trained on reliable data. Without careful validation, the model cannot be trusted for new materials.

催化剂筛选速度缓慢，因为密度泛函理论计算成本高昂。单次计算在 64 核上可能需要 12 小时，因此筛选 1,248 个候选物需要数月的计算时间。图神经网络提供了一种更快的替代方案，但只有在模型基于可靠数据训练时才成立。没有仔细验证，该模型无法被信任用于新材料。

*Rationale: Glossary applied; negation 'only if' kept as 只有……才; 'cannot' kept as 无法.*

## P007

> The graph neural network in Fig. 1 uses message passing over atomic graphs. As shown in Table 2, the model reaches a mean absolute error of 0.12 eV, which is 40% lower than the baseline reported by Smith et al. (2021) [12]. The improvement is not uniform: for oxides, the error is 0.08 eV, whereas for sulfides it is 0.21 eV (Eq. (3)).

图 1 中的图神经网络在原子图上使用消息传递。如表 2 所示，该模型的平均绝对误差为 0.12 eV，比 Smith et al. (2021) [12] 报告的基线低 40%。这种改进并非均匀：对于氧化物，误差为 0.08 eV，而对于硫化物则为 0.21 eV（Eq. (3)）。

*Rationale: Figure/Table numbers and citation preserved verbatim; negation 'not uniform' kept as 并非均匀.*

## P008

> 2. Methods

2. 方法

*Rationale: Section heading.*

## P009

> We trained the graph neural network on 1,248 structures at 300 °C and validated it on 312 structures. The model was not trained on sulfides alone; sulfides made up only 15% of the training set. This limitation is discussed in Section 4.

我们在 300 °C 下对 1,248 个结构训练了图神经网络，并在 312 个结构上进行了验证。该模型并非仅在硫化物上训练；硫化物仅占训练集的 15%。这一局限性在第 4 节中讨论。

*Rationale: Negation 'was not trained on sulfides alone' kept as 并非仅在硫化物上训练; 'only 15%' kept as 仅占 15%.*

## P010

> References

参考文献

*Rationale: Section heading.*

## P011

> [12] Smith et al., Journal of Catalysis, 2021.

[12] Smith et al., Journal of Catalysis, 2021.

*Rationale: Citation marker preserved verbatim.*
