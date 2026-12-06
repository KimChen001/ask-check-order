# Training a Replenishment Agent to Ask and to Check

A note for discussion, 26 November 2026. Design only: no code has been written for this project and no model has been run.

## 1. The question

When a buyer asks an assistant to place a replenishment order, the request is usually incomplete. The buyer knows which item must not run out this week and whether the budget can stretch, but often does not say so. The buyer may also state a fact from memory, such as a stock count or a delivery date, that differs from the planning system's nightly snapshot. Sometimes the buyer is right and the snapshot is out of date; sometimes the buyer is wrong. The assistant can ask, check the records, or order. We propose to study whether a small open language model can learn when each of these is worth its cost, if it is trained with the regret of an exact optimization model as its reward.

## 2. Setting and reward

A scenario has three to six items at one store on one decision day, with stock on hand, open purchase orders, minimum order quantities and 90 days of sales. Orders are scored by the sample average approximation (SAA) mixed-integer program from our earlier work: expected holding plus shortage cost over bootstrapped demand, subject to minimum orders and a budget. The buyer's hidden type enters this program in two places. A priority item has its shortage cost multiplied by four, and a flexible budget is 30% above the stated one. In each turn the agent calls one tool: ask the buyer (about priority or budget), check the live record behind the buyer's statement, preview the solver's plan under a set of assumptions, or place the order. The agent never writes quantities. It states its assumptions (the priority item, the budget level, and whether to use the buyer's number), and the solver returns the order. The reward is

$$\text{reward} = -\frac{Z(\hat q) - Z(q^*)}{Z(q^*)} - c_q \cdot \#\text{questions} - c_c \cdot \#\text{checks},$$

where $Z$ is the expected cost under the buyer's true type and the true state, estimated on 20,000 held-out demand samples, and $q^*$ is the order under full information. The question cost is stated in the prompt and varies across episodes, so one trained agent covers the trade-off between asking and regret.

## 3. Scripted buyers and data

Buyers follow fixed rules; no language model plays the user. A priority item exists with probability 0.5 and the budget is flexible with probability 0.5; each is hinted in the opening message with probability 0.5. With probability 0.6 the opening message contains one statement that differs from the snapshot. The statement is drawn first, and only then made true or false, with an error rate drawn for each buyer and shown indirectly by a short track record (“7 of the last 10 corrections were confirmed”). True and false statements therefore share their wording and their values, so the text gives nothing away. Because every probability is known, the Bayes-optimal policy can be computed exactly. Because there are at most 28 combinations of assumptions per scenario, all solver calls are made once on CPU in advance, and training rewards and baselines become table look-ups. Demand comes from public data: M5 (Walmart daily sales; Makridakis et al., 2022) for training and testing, and Online Retail II (Chen, 2012) as a transfer test. Costs, lead times and minimum orders are labelled assumptions.

## 4. Training

We plan GRPO with LoRA on Qwen3-4B-Instruct-2507 (Apache 2.0) using the verl library, after a short supervised warm start that teaches only the tool format; Qian et al. (2025) found such a warm start critical for multi-turn training. Jobs run on the MIT ORCD public partitions: two GPUs for at most six hours per job on the standard GPU partition, or preemptible jobs that resume from checkpoints. Our rough estimate, to be replaced by a measured one after a pilot job, is 20 to 50 H200 GPU-hours per training run and 240 to 450 for the whole study, with no API spending.

## 5. Comparisons and evaluation

Five baselines run on the same scenarios: (B1) a one-shot language model that writes quantities directly; (B2) a language model with the solver that never asks or checks; (B3) a solver-impact asker in the spirit of SAILOR, which asks about the unknown whose re-solve moves the optimal cost most; (B4) a minimax-regret asker built on Ask2Decide's regret measure, which asks when the worst-case regret of not knowing exceeds the cost; and (B5) the exact value-of-information oracle that knows the generator's probabilities. The prompted arms also run on a 27B open model. The primary measure is the normalized total cost per episode (regret plus the costs of asking and checking), compared scenario by scenario. Secondary measures include questions that cannot change the order, wrong statements acted on, and budget overruns. Every split lies inside the training windows of both datasets and is cut by time (M5: training to May 2014, validation to November 2014, test to November 2015), so the last 26 weeks of each dataset, locked for another study, stay unseen. Two further test sets change the wording and the generator's rates. There are two ablations: no preview tool, and imitation of the oracle instead of reinforcement learning.

## 6. Relation to prior work

Drossman, Jacquillat and Martin (2026) evaluate optimization agents through conversations with LLM-simulated stakeholders who have internal utility functions, and show that conversation reaches better solutions than one-shot use. Ask2Decide (Tang et al., 2026) tests whether agents ask for the facts that change the optimal plan, labels each fact by its minimax regret, and calibrates a simulated operator on human sessions. SAILOR (Sadeghi et al., 2026) ranks questions by solver perturbation, and REVOIR (Nguyen-Hien et al., 2026) decides whether to ask by value-of-information reasoning at inference time. None of these four trains a model; Drossman et al. state that they focus on prompting. CollabLLM (Wu et al., 2025) and UserRL (Qian et al., 2025) train interactive agents against LLM-simulated users with simulated or judged rewards; SIRL (Chen et al., 2025) and OptiMind (Zhang et al., 2025) train with solver feedback but without a user. As far as we can tell from these papers, a user-facing agent trained with exact optimization regret as its reward has not been studied; we will search again before writing.

## 7. Status and plan

Only this design exists. The solver and the public-data loaders come from earlier work and will be reused unchanged. The plan is to build the environment and the baselines from late January 2027, train in February and March, run the frozen test sets once in late March, present at the POMS 2027 Annual Conference in April (abstract accepted), and aim for the NeurIPS 2027 submission round, whose dates are not yet announced. These are targets, not commitments. The main risks are unstable training, an agent that learns to ask too much or too little, and the limited realism of scripted buyers; Ask2Decide's human sessions, for example, show people leaving out decisive facts far more often than simulated users do.

## 8. Questions for discussion

1. Is a scripted buyer with a hidden utility a reasonable first step, and would an evaluation-only test of the trained agent with LLM-simulated stakeholders, as in Drossman et al. (2026), be useful?
2. Is “regret minus a cost per question” the right objective, or would a fixed budget of questions be closer to practice?
3. Which features of interactive optimization in practice does this inventory setting leave out that matter most?

## References

Chen, D. (2012). Online Retail II [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

Chen, Y., Xia, J., Shao, S., Ge, D., & Ye, Y. (2025). Solver-informed RL: Grounding large language models for authentic optimization modeling. NeurIPS 2025. arXiv:2505.11792.

Drossman, J., Jacquillat, A., & Martin, S. (2026). Let's have a conversation: Designing and evaluating LLM agents for interactive optimization. arXiv:2604.02666.

Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. International Journal of Forecasting, 38(4), 1346–1364. https://doi.org/10.1016/j.ijforecast.2021.11.013

Nguyen-Hien, T. D., Teh, Y. W., Lee, W. S., & Zhi-Xuan, T. (2026). Rational clarification by assistive agents via value-of-information reasoning. arXiv:2609.37588.

Qian, C., Liu, Z., Prabhakar, A., et al. (2025). UserRL: Training interactive user-centric agent via reinforcement learning. arXiv:2509.19736.

Sadeghi, S., Smith, S. L., & Del Rey Fernández, D. C. (2026). SAILOR: Solver-assisted interactive LLM-based optimization recovery. arXiv:2609.13945.

Tang, Y., Fan, K., Zou, X., et al. (2026). From questions to decisions: Benchmarking how LLM agents acquire decision-relevant information from human beings. arXiv:2611.13015.

Wu, S., Galley, M., Peng, B., et al. (2025). CollabLLM: From passive responders to active collaborators. ICML 2025. arXiv:2502.00640.

Zhang, X., Chen, Z., Zope, H., et al. (2025). OptiMind: Improving small language models for optimization modeling through formulation guidance and multi-turn learning. arXiv:2509.22979.
