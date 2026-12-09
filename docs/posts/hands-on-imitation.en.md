---
title: "Hands-on Notes, Part 1. Learning by Example with Steps and Epochs"
nav_title: "Part 1 · Steps and epochs"
tags: [physical-ai, hands-on, so-101, imitation-learning]
lang: en
description: "We taught a simulated SO-101 to put a tube in the requested hole. Follow the demonstration cards from the first lesson to a test where practice and test scores went their separate ways."
---

<div class="hands-on-note" markdown="1">

# Hands-on Notes, Part 1. Learning by Example with Steps and Epochs

> **Chapter 4 · Teaching by showing · 3/4 (Hands-on Notes, Part 1).**

After picking practice grounds in [Part 0](learn-without-industrial-robot.md), we set up a simulated SO-101 at a workbench. We put a tube in front of it and said, “Put the tube in hole 3.” The instruction fits on one line, but to teach the arm how to move, we showed it what a successful attempt looked like.

## The numbers behind the moving arm

![The five joints and gripper of the SO-101](../assets/diagrams_en/hon1-joints.svg)

<video muted loop playsinline controls preload="metadata" poster="/assets/demos/joints-side-by-side-en-poster.png" src="/assets/demos/joints-side-by-side-en.mp4" style="width:100%" aria-label="A demonstration of tube insertion into hole 3 alongside its joint position plots"></video>

Watch the vertical line on the right as the arm lifts the tube. Below it are six numbers that describe the arm at that instant. They give the **joint positions** of the five joints and how far the gripper is open. The large arm on the left was animated from those numbers. The inset below it is the simulator camera at the same instant. The plots use the original recording units.

## Turning a successful attempt into cards

![The front of the card has camera views, joint positions and a hole instruction. The back has the demonstration's next actions.](../assets/diagrams_en/hon1-cards.svg)

Imagine pausing a cooking video and guessing where the cook's hand will go next. Each recorded demonstration is an **episode**. A **frame** is one moment in that recording. On the front of a card we put the two camera views, the joint positions and an instruction such as “Put the tube in hole 3.” On the back we put a short sequence of joint commands the demonstrator sent next.

The model guessing the back was **SmolVLA**, a small model that uses camera images, joint positions and written instructions to decide how to move the arm. If it predicts lifting too high just before a grasp, its joint commands will be farther from the recorded ones. Using that difference to make small corrections is **imitation learning**.

## One batch for a step, one pass for an epoch

![Around 170,000 cards from 600 demonstrations. One update from a batch of 16 cards is a step. One pass through the whole box is an epoch.](../assets/diagrams_en/hon1-steps.svg)

The 600 successful demonstrations gave us about 170,000 cards. We shuffled them and gave the model 16 at a time. That group is a **batch**. Predicting, scoring and updating the model once on the batch is a **step**. A pass through the whole box is an **epoch**. Here, one epoch took about 11,000 steps. The training log’s `30k` means 30,000 steps, or close to three passes.

The **loss** measures how far the model's joint commands are from the demonstration. It generally fell as the model practised. Think of painting the background with a broad brush, then picking up a fine brush for details. The **learning rate** controls how much the model changes with each update. We raised it early and lowered it as training went on.

## Taking the saved models out for a test

![Correct-hole insertions out of 180 trials each. A separate 10,000-step run got 92. The 30,000-step run's saved models got 121, 103 and 114 in order.](../assets/diagrams_en/hon1-checkpoints.svg)

A **checkpoint** is like a save in a game. We could take a copy of the model from partway through training and give it fresh workbench layouts. In this **evaluation**, the arm had to pick up the tube and put it in the requested hole from start to finish.

A separately trained 10,000-step model succeeded 92 times out of 180. In the 30,000-step run, the checkpoint at 20,000 steps got 121, and the later checkpoints got 103 and 114. When a model fits its practice cards so closely that it struggles on new problems, that's **overfitting**. Here, the practice loss went down while the test scores fluctuated.

While we were deciding whether to give the model another pass through the cards, a different question came up. Who put the answers on those cards in the first place? In [Part 2](hands-on-rl-distillation.md), two teachers take turns moving the same arm to record a demonstration.

---

**Series** · [← Previous: Part 0 · Learning without a real robot](learn-without-industrial-robot.md) · [Next: Part 2 · Reinforcement learning and distillation →](hands-on-rl-distillation.md)

*Related: [Learned Policies](learned-policy-track-b.md) · [Why Robots Learn in a Fake World First](robot-simulation.md)*

### Sources and notices

The figures are redrawn from the illustrated explainer on steps and epochs. Training figures come from the SO-101 simulation experiment notes and training log. Evaluation counts follow the Part 2 source report's cross-check against the original logs. The video synchronizes the recorded joint positions and camera view of a single simulated demonstration. SmolVLA is a model released through Hugging Face's LeRobot. Product and model names are used for identification only.

### Glossary

- *Joint position*: a measurement of where a joint is or how far the gripper is open
- *Episode*: one recorded demonstration
- *Frame*: one moment in a demonstration
- *Imitation learning*: learning to reproduce actions shown in demonstrations
- *Batch*: a group of cards scored together
- *Step*: one model update based on a batch
- *Epoch*: one pass through the training set
- *Loss*: a measure of how far predicted actions are from the demonstration
- *Learning rate*: a setting that controls the size of each model update
- *Checkpoint*: a copy of the model saved during training
- *Evaluation*: a test on situations held out from training
- *Overfitting*: fitting the training data so closely that performance suffers on new problems

</div>
