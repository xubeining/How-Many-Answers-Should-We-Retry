# 应该重做多少道题？

**How Many Answers Should We Retry: The Limits of Re-optimization after Conformal Calibration**

[English](README.md) · [arXiv 论文](https://arxiv.org/abs/2612.49050) · [论文 PDF](https://arxiv.org/pdf/2612.49050) · [全部图](docs/figures/README.md) · [全部表](docs/tables/README.md) · [核验记录](docs/VERIFICATION.md)

![40 道代码理解题得到 20 次重做额度。选前 16 次可多答对 1 道，第 18 次又损失 1 道。](docs/overview.svg)

假设小模型已经完成 40 道代码理解题，剩余额度足够让大模型重做其中 20 道。真实回放中，重做前 16 道净增 1 道正确答案，第 18 次重做又改坏了 1 道。系统在决定花多少额度时还看不到新答案。

**Select 先校准，再选升级量。** 给定排序、预测器、筛查规则和预算上限，先用历史批次校准 Surface。每个候选升级量都要满足两项要求。净增正确数须覆盖调用成本，还要至少达到同样付费后只采纳已知错题中通过筛查的新答案所获的收益。Select 从满足两项下界约束的选项中，选预测效用最大的一个，可以选 0。

## 复现

在解压目录的根目录打开终端。建议使用 Python 3.12。第一个例子只需标准库。

```bash
python examples/decision.py
python -m pip install -r requirements.txt
python reproduce.py
```

默认复现和逐题回放都可以离线运行，无需论文 PDF。生成的图表在 `build/figures/` 和 `build/tables/`。查看已生成的版本可直接打开 [图目录](docs/figures/README.md) 和 [表目录](docs/tables/README.md)，点击页码可跳转到 arXiv 原文。

| 想核对什么 | 命令 |
| --- | --- |
| 检查原始文件完整性 | `python reproduce.py --verify-only` |
| 从逐题数值记录重新计算全部 16 份汇总，再生成图表 | `python reproduce.py --full` |
| 用有限枚举检验定理 4、命题 5 和定理 8 等结论 | `python reproduce.py --theory` |
| 核对 arXiv 论文中的 190 个数值并导出 9 张原版矢量图 | 先运行 `python -m pip install -r requirements-audit.txt`，再执行 `python reproduce.py --check-paper` |
| 用数值特征重新拟合决策模型 | 先安装 `refit/requirements.txt`，再执行 `python refit/run.py --all` |

核对论文时，`--check-paper` 会在内存中读取 [arXiv v1](https://arxiv.org/pdf/2612.49050v1)，将 9 张图导出到 `build/paper-figures/`。若需离线核对，可提前将该版本下载到仓库外，运行 `python reproduce.py --check-paper "../2612.49050v1.pdf"`，并把引号内的路径替换为实际文件路径。检查结果见 `build/verification.json`。

## 主要发现

| 协议 | Surface | Select |
| --- | ---: | ---: |
| 调用价格 0.20 时的平均调用数 | 4.15 | 9.27 |
| 同一价格下的平均实际净效用 | 1.19 | 2.59 |
| 同一价格与最大预算下的失败率 | 0.09% | 0.81% |
| 在所有预算与四档价格中出现失败选项的比例 | 1.97% | 4.48% |
| 在所有预算与全部非负价格中出现失败选项的比例 | 5.00% | 5.00% |

[表 1](docs/tables/table-1.md) 固定 Relative 排序与筛查器。前三行使用最大预算。价格单位为每次调用需要抵偿的正确答案数。[表 5](docs/tables/table-5.md) 解释了为什么只看四档价格会漏掉部分失败情形。

完整价格范围下，两种策略在同一批次上出现至少一个失败选项。单个价格或单个预算下的失败率可以不同。风险上界对校准和部署批次共同取平均，允许个别题从正确变成错误。验证其他排序时分别校准，结果不支持看完数据后任意切换排序。

## 数据与复现范围

研究使用 Qwen3-0.6B 与 Qwen3-4B 的历史输出。9 个数据集共 12,937 题，每题有 5 个重做结果。每档设置下的 450,000 次轮换来自对同一批数据的重复划分。它们复用了 64,685 个重做结果。

- [逐题回放](replay/README.md) 包含排序、标记、预测、筛查结果和两种模型的得分。
- [可选重训](refit/README.md) 从冻结特征重新拟合两种排序、筛查器和收益预测器。
- [上游处理](src/preparation/README.md) 记录输入构造、解码配置与部分评分逻辑。完整推理环境、原始题目和回答、模型权重、第三方评分运行环境不随包发布。
- [复现说明](docs/REPRODUCE.md) 区分两套预算实验、固定价格与连续价格、数值重绘与原图导出。
