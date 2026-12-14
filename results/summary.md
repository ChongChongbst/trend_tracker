# trend_tracker results

Window 2023-01 to 2026-11. Investors: all. Detrending: linear.

## Four groups (last 12 months vs the 12 before)

Shares are papers per 10,000. 'Money before research' topics are the candidates for a next trend.

| label | source | share_previous | share_recent | papers | deals_previous | deals_recent | group |
|---|---|---|---|---|---|---|---|
| LLMs | arxiv | 3228.7 | 3261.7 | flat | 10.0 | 7.0 | Neither rising |
| LLMs | openalex | 70.8 | 109.1 | rising | 10.0 | 7.0 | Research before money: watch for deals |
| VLMs / multimodal | arxiv | 623.6 | 737.3 | flat | 10.0 | 7.0 | Neither rising |
| VLMs / multimodal | openalex | 8.9 | 14.2 | rising | 10.0 | 7.0 | Research before money: watch for deals |
| Reasoning and test-time compute | arxiv | 372.4 | 330.4 | flat | 10.0 | 7.0 | Neither rising |
| Reasoning and test-time compute | openalex | 4.2 | 5.9 | rising | 10.0 | 7.0 | Research before money: watch for deals |
| Reinforcement learning | arxiv | 855.2 | 926.8 | flat |  |  | Papers only: flat |
| Reinforcement learning | openalex | 37.0 | 36.8 | flat |  |  | Papers only: flat |
| Imitation learning & inverse RL | arxiv | 125.1 | 113.4 | flat | 4.0 | 6.0 | Money before research: candidate |
| Imitation learning & inverse RL | openalex | 2.0 | 2.3 | flat | 4.0 | 6.0 | Money before research: candidate |
| Agents | arxiv | 1141.2 | 1980.0 | rising | 6.0 | 3.0 | Research before money: watch for deals |
| Agents | openalex | 219.2 | 206.1 | flat | 6.0 | 3.0 | Neither rising |
| Diffusion / generative media | arxiv | 743.7 | 581.9 | declining | 3.0 | 9.0 | Money before research: candidate |
| Diffusion / generative media | openalex | 17.0 | 15.3 | flat | 3.0 | 9.0 | Money before research: candidate |
| Synthetic data | arxiv | 290.2 | 225.3 | declining | 8.0 | 3.0 | Neither rising |
| Synthetic data | openalex | 12.4 | 12.7 | flat | 8.0 | 3.0 | Neither rising |
| Anomaly detection (declining control) | arxiv | 130.3 | 99.4 | declining |  |  | Papers only: declining |
| Anomaly detection (declining control) | openalex | 17.6 | 15.7 | flat |  |  | Papers only: flat |
| Efficient models (counter-signal) | arxiv | 224.9 | 260.7 | flat |  |  | Papers only: flat |
| Efficient models (counter-signal) | openalex | 6.7 | 8.7 | rising |  |  | Papers only: rising |
| World models | arxiv | 60.3 | 206.5 | rising | 3.0 | 9.0 | Both rising: current trend |
| World models | openalex | 1.0 | 4.0 | rising | 3.0 | 9.0 | Both rising: current trend |
| Robot foundation models | arxiv | 76.4 | 199.2 | rising | 4.0 | 6.0 | Both rising: current trend |
| Robot foundation models | openalex | 1.8 | 3.6 | rising | 4.0 | 6.0 | Both rising: current trend |
| AI for science | arxiv | 29.8 | 22.4 | declining | 4.0 | 3.0 | Neither rising |
| AI for science | openalex | 13.2 | 13.0 | flat | 4.0 | 3.0 | Neither rising |
| Photonics and interconnect | arxiv | 7.4 | 6.5 | flat | 3.0 | 4.0 | Money before research: candidate |
| Photonics and interconnect | openalex | 1.6 | 1.5 | flat | 3.0 | 4.0 | Money before research: candidate |

## Lead-lag (does money come first?)

Positive lag = deals first. p < 0.1 is worth a look. midpoint_gap: positive = deals reached their half-way point first.

| topic | source | frequency | deals | best_lag | corr | p_value | midpoint_gap | reading |
|---|---|---|---|---|---|---|---|---|
| llm | arxiv | monthly | 31 | 11 | -0.252 | 0.702 | 4 | deals lead papers by 11 months (weak: could be chance) |
| llm | arxiv | quarterly | 31 | 4 | -0.555 | 0.25 | 1 | deals lead papers by 4 quarters (weak: could be chance) |
| llm | openalex | monthly | 31 | 10 | 0.309 | 0.745 | 10 | deals lead papers by 10 months (weak: could be chance) |
| llm | openalex | quarterly | 31 | 3 | 0.58 | 0.375 | 4 | deals lead papers by 3 quarters (weak: could be chance) |
| vlm | arxiv | monthly | 31 | 10 | -0.276 | 0.511 | 8 | deals lead papers by 10 months (weak: could be chance) |
| vlm | arxiv | quarterly | 31 | 3 | -0.613 | 0.125 | 2 | deals lead papers by 3 quarters (weak: could be chance) |
| vlm | openalex | monthly | 31 | 12 | 0.33 | 0.255 | 12 | deals lead papers by 12 months (weak: could be chance) |
| vlm | openalex | quarterly | 31 | 3 | 0.478 | 0.562 | 4 | deals lead papers by 3 quarters (weak: could be chance) |
| reasoning | arxiv | monthly | 31 | 12 | -0.306 | 0.702 | 7 | deals lead papers by 12 months (weak: could be chance) |
| reasoning | arxiv | quarterly | 31 | 4 | -0.658 | 0.062 | 2 | deals lead papers by 4 quarters |
| reasoning | openalex | monthly | 31 | 3 | 0.285 | 0.787 | 10 | deals lead papers by 3 months (weak: could be chance) |
| reasoning | openalex | quarterly | 31 | 3 | 0.489 | 0.562 | 4 | deals lead papers by 3 quarters (weak: could be chance) |
| imitation_learning | arxiv | monthly | 13 | -4 | 0.358 | 0.596 | -10 | papers lead deals by 4 months (weak: could be chance) |
| imitation_learning | arxiv | quarterly | 13 | 1 | -0.46 | 0.562 | -3 | deals lead papers by 1 quarters (weak: could be chance) |
| imitation_learning | openalex | monthly | 13 | 2 | -0.461 | 0.511 | -6 | deals lead papers by 2 months (weak: could be chance) |
| imitation_learning | openalex | quarterly | 13 | 0 | -0.69 | 0.375 | -2 | move together (weak: could be chance) |
| agents | arxiv | monthly | 11 | -3 | -0.239 | 0.745 | -1 | papers lead deals by 3 months (weak: could be chance) |
| agents | arxiv | quarterly | 11 | 4 | 0.287 | 0.75 | 0 | deals lead papers by 4 quarters (weak: could be chance) |
| agents | openalex | monthly | 11 | 2 | -0.353 | 0.489 | -9 | deals lead papers by 2 months (weak: could be chance) |
| agents | openalex | quarterly | 11 | 1 | -0.583 | 0.062 | -3 | deals lead papers by 1 quarters |
| diffusion | arxiv | monthly | 14 | 7 | -0.38 | 0.277 | -12 | deals lead papers by 7 months (weak: could be chance) |
| diffusion | arxiv | quarterly | 14 | 2 | -0.62 | 0.188 | -4 | deals lead papers by 2 quarters (weak: could be chance) |
| diffusion | openalex | monthly | 14 | 1 | -0.514 | 0.404 | -8 | deals lead papers by 1 months (weak: could be chance) |
| diffusion | openalex | quarterly | 14 | 0 | -0.635 | 0.5 | -3 | move together (weak: could be chance) |
| synthetic_data | arxiv | monthly | 17 | -11 | 0.26 | 0.426 | -2 | papers lead deals by 11 months (weak: could be chance) |
| synthetic_data | arxiv | quarterly | 17 | -3 | 0.537 | 0.188 | -1 | papers lead deals by 3 quarters (weak: could be chance) |
| synthetic_data | openalex | monthly | 17 | 6 | -0.47 | 0.234 | 2 | deals lead papers by 6 months (weak: could be chance) |
| synthetic_data | openalex | quarterly | 17 | -4 | 0.345 | 1.0 | 1 | papers lead deals by 4 quarters (weak: could be chance) |
| world_models | arxiv | monthly | 14 | 9 | 0.572 | 0.085 | 3 | deals lead papers by 9 months |
| world_models | arxiv | quarterly | 14 | 3 | 0.828 | 0.125 | 1 | deals lead papers by 3 quarters (weak: could be chance) |
| world_models | openalex | monthly | 14 | 9 | 0.558 | 0.085 | 4 | deals lead papers by 9 months |
| world_models | openalex | quarterly | 14 | 3 | 0.762 | 0.125 | 2 | deals lead papers by 3 quarters (weak: could be chance) |
| robot_foundation_models | arxiv | monthly | 13 | 12 | 0.425 | 0.021 | 4 | deals lead papers by 12 months |
| robot_foundation_models | arxiv | quarterly | 13 | 3 | 0.665 | 0.062 | 2 | deals lead papers by 3 quarters |
| robot_foundation_models | openalex | monthly | 13 | 10 | 0.546 | 0.043 | 0 | deals lead papers by 10 months |
| robot_foundation_models | openalex | quarterly | 13 | 3 | 0.912 | 0.062 | 1 | deals lead papers by 3 quarters |
| ai_for_science | arxiv | monthly | 8 | -5 | 0.355 | 0.255 | -4 | papers lead deals by 5 months (weak: could be chance) |
| ai_for_science | arxiv | quarterly | 8 | 4 | -0.768 | 0.062 | -2 | deals lead papers by 4 quarters |
| ai_for_science | openalex | monthly | 8 | 5 | 0.35 | 0.596 | -4 | deals lead papers by 5 months (weak: could be chance) |
| ai_for_science | openalex | quarterly | 8 | -3 | 0.577 | 0.375 | -1 | papers lead deals by 3 quarters (weak: could be chance) |
| photonics_interconnect | arxiv | monthly | 9 | 1 | 0.301 | 0.532 | -11 | deals lead papers by 1 months (weak: could be chance) |
| photonics_interconnect | arxiv | quarterly | 9 | 1 | 0.272 | 0.938 | -4 | deals lead papers by 1 quarters (weak: could be chance) |
| photonics_interconnect | openalex | monthly | 9 | -6 | 0.439 | 0.085 | -9 | papers lead deals by 6 months |
| photonics_interconnect | openalex | quarterly | 9 | 3 | 0.65 | 0.125 | -3 | deals lead papers by 3 quarters (weak: could be chance) |
