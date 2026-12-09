---
title: "Hands-on Notes, Part 2. Where the Demonstrations Came From"
nav_title: "Part 2 · Reinforcement learning and distillation"
tags: [physical-ai, hands-on, so-101, reinforcement-learning, distillation]
lang: en
description: "A simulated arm learned tube insertion from rewards, then two teachers took turns recording demonstrations. Could a smaller student learn to put the tube in the requested hole?"
---

<div class="hands-on-note" markdown="1">

# Hands-on Notes, Part 2. Where the Demonstrations Came From

> **Chapter 4 · Teaching by showing · 4/4 (Hands-on Notes, Part 2).**

In [Part 1](hands-on-imitation.md), we taught a simulated arm to follow an instruction such as “Put the tube in hole 3.” To make those cards, someone had to pick up the tube and get it into the right hole. At our simulated workbench, we gave two models different jobs on the same arm.

## Giving the arm a tube and scoring its moves

![The simulated arm moves with the tube in its gripper, earns points for approaching the hole or straightening the tube, and repeats moves that score well.](../assets/diagrams_en/hon2-reward.svg)

Imagine trying a maze without a map. At every turn, the only hint is whether you've got closer to the goal.

At our workbench, each step was a small movement of the arm holding the tube. We awarded points for bringing the tube closer to the target hole or straightening it. That score is a **reward**. Trying actions and learning to earn more reward is **reinforcement learning**.

We had 512 simulated arms practise just the final insertion in parallel for about 20 minutes. In a test starting with the tube already in the gripper, a stationary arm succeeded 0% of the time. The trained models reached 94–98%, depending on the reward rules. Now we needed someone to bring them the tube.

## Two teachers take turns on one arm

![Pick an empty hole first. GR00T carries the tube and the insertion model takes over. Of 947 attempts, 600 successful demonstrations are kept.](../assets/diagrams_en/hon2-recording.svg)

We picked an empty hole before the attempt. **GR00T** is an NVIDIA robot model that can grasp and carry objects. We asked it to bring the tube above the holder, then handed the arm to the insertion model and gave that model the target location. The simulator told the insertion model how the tube was tilted and how far and in which direction it was from the hole.

Each recording followed the tube from the first grasp until the arm set it down. Of 947 attempts, about 63% put a new tube in the chosen hole. We kept those 600 demonstrations. Each recording carried the hole number we'd picked before the attempt.

## The student's view from the camera

![The two teachers' actions become demonstration cards. SmolVLA learns the whole task from camera views, joint positions and a written hole instruction.](../assets/diagrams_en/hon2-distillation.svg)

At our workbench a **teacher model** showed actions and a **student model** learned to reproduce them. The student was **SmolVLA**, a small model that uses camera images and written instructions to move an arm. At test time it got camera views, joint positions and a written hole number, then did the whole task starting with the grasp. It had to judge the distance to the hole from the images, and sometimes the wrist camera lost sight of the hole.

The student learned the actions through **imitation learning**, using the cards from Part 1. Passing the teachers' demonstrated actions on to the smaller student this way is **distillation**.

## Any hole, then a particular hole

![New tubes inserted without a hole instruction. SmolVLA trained on ACT and insertion-model demonstrations got 70, ACT got 89, and SmolVLA trained on GR00T demonstrations got 101. Each model had 180 trials.](../assets/diagrams_en/hon2-results.svg)

In an earlier test, we asked the arm to put a new tube in any hole. **ACT** is a model that learns short sequences of motion from demonstrations. SmolVLA learned from 300 demonstrations in which ACT carried the tube and the insertion model finished the job. It got 70 successes out of 180, while ACT itself got 89. SmolVLA reached 101 after learning from 600 demonstrations that GR00T completed on its own, putting it ahead of ACT in this test. Both the teacher and the number of demonstrations changed.

The [checkpoint comparison in Part 1](hands-on-imitation.md) counted insertions into the requested hole. In a separate test of the final checkpoint, we reused the same starting layouts and changed only the hole number. Of the 24 attempts in which the tube went into a hole, 23 went into the requested one. That count tells us how often the model chose the right hole when it managed an insertion.

At first we let GR00T insert the tube on its own and labelled the hole afterward. That recorded whichever hole the robot happened to choose. By picking the hole first, we could record different destinations from the same starting layout simply by changing the instruction.

All of this happened at the simulated workbench.

---

**Series** · [← Previous: Part 1 · Steps and epochs](hands-on-imitation.md) · [Next chapter: AI in Pictures Part 0: How Robots Feel →](aip-robot-senses.md)

*Related: [Learned Policies](learned-policy-track-b.md) · [Why Robots Learn in a Fake World First](robot-simulation.md)*

### Sources and notices

The figures are redrawn from the illustrated explainer on reinforcement learning and distillation. Trial counts and success criteria follow the SO-101 simulation experiment notes and the Part 2 source report's cross-check against the original logs. Isaac GR00T refers to the robot model from NVIDIA Corporation. SmolVLA and LeRobot are a model and toolkit released by Hugging Face. Product and model names are used for identification only.

### Glossary

- *Reward*: a score assigned to a move or its outcome
- *Reinforcement learning*: trying actions and learning to earn more reward
- *Teacher model*: a model that shows motions for a student to copy
- *Student model*: a model that learns from the teacher's actions
- *Imitation learning*: learning to reproduce actions shown in demonstrations
- *Distillation*: in this experiment, teaching a smaller model from demonstrations made by teacher models

</div>
