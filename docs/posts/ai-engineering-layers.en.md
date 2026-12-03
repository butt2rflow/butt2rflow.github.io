---
title: "From Prompt to Graph: The Five Layers of AI Engineering"
nav_title: "Five Layers of AI Engineering"
date: 2026-11-29
tags: [claude-code, codex, agents]
lang: en
description: "The craft of getting useful work out of AI has widened from prompt to context, harness, loop and graph. What each layer solves, what you build at each one, and which layer to fix when you get stuck."
---

# From Prompt to Graph: The Five Layers of AI Engineering

The craft of getting useful work out of an LLM (large language model) is split here into five layers: prompt, context, harness, loop and graph. The first three already appear in industry writing; the last two extend the same line. Each layer marks a wall people ran into. None of them replaced the one before. Each wrapped the previous layer from the outside.

An article by Birgitta Böckeler on Martin Fowler's site, known for software design, sums it up in one line: "Agent = Model + Harness." The model is something you rent, and you can't decide how fast it gets smarter. Everything around the model, though, is yours to design, and that is where an AI either works reliably or doesn't.

![Five nested boxes: context wraps prompt, harness wraps context, loop wraps harness, graph wraps loop](../assets/diagrams_en/layers-nest.png)

## 1. Prompt: say exactly what you want

The first layer fixes answers that sound right but miss the point. When a request is vague, the model fills the gaps its own way.

So you spell out the role, the task, the constraints, an example of a good answer, and the output format. "You are a quality inspector. From this test log, pick only the failures, mark the line numbers, and give me a three-column table." Think of it as the brief you would hand a smart new hire on day one.

The limit is clear too. However well you ask, a prompt can't supply facts the model has never seen: your project, your customers, what changed last week. [Anthropic, prompt engineering overview](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview)

## 2. Context: put only what's needed into a small window

The second layer deals with a model that doesn't know your situation, or one that is buried under too much information.

Anthropic calls context a limited "attention budget." Every small piece of text (a token) spends a little of it, and the fuller the window gets, the harder it is to find earlier details accurately. So the goal isn't to add more. It's to pick the smallest, richest set of information that gets the job done.

Three methods stand out: search that looks things up with a tool when needed, notes the agent writes and reads back, and compaction that summarizes old conversation. LangChain puts it as "giving the right information and tools, in the right format." [Anthropic, context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) · [LangChain, the rise of context engineering](https://blog.langchain.com/the-rise-of-context-engineering/)

## 3. Harness: make the right thing easy and the wrong thing impossible

The third layer handles a model that knows the rule and breaks it anyway, usually while fixing some other error. You can write "never delete production data," and a model rushing to fix a bug may still delete it.

A harness is originally the gear you put on a horse. In AI it means everything around the model: rule files, tools and permissions, and checks. Böckeler's article splits it into guides, which steer before the model acts, and sensors, which let it correct itself after. The point is to enforce through the environment instead of asking in the prompt.

In practice it looks like this. The OpenAI Codex team keeps its rule file (AGENTS.md) to about 100 lines and points to an organized docs folder for details. Claude Code has hooks that check a tool call just before it runs and can block a dangerous command outright. Long-running agents leave a progress log and git commits so a new session can pick up the work, or roll it back. [Fowler, harness engineering](https://martinfowler.com/articles/exploring-gen-ai/harness-engineering.html) · [OpenAI, harness engineering](https://openai.com/index/harness-engineering/) · [Claude Code hooks](https://code.claude.com/docs/en/hooks) · [Anthropic, harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)

## 4. Loop: check and fix itself, with a rule for when to stop

The fourth layer takes the human out of the tester's seat, where you keep saying "the button doesn't work," "it breaks on mobile," "try again."

The work repeats build, evaluate and fix until it passes a standard. Anthropic calls this the evaluator-optimizer pattern: one call produces an answer, another evaluates it and gives feedback. It suits work that clearly improves with each round.

![Build, then evaluate. Pass means done; a failure is fixed from feedback and rebuilt; after N tries or the same failure twice, stop and report to a person](../assets/diagrams_en/layers-loop.png)

Decide three things before you start: a measurable success criterion (tests pass, zero errors), a checker other than the builder (tests or another model), and a stop rule, meaning how many tries before it goes to a person. A loop with no exit only fails more slowly. [Anthropic, building effective agents](https://www.anthropic.com/engineering/building-effective-agents)

## 5. Graph: design the whole flow

The last layer solves one agent doing everything. Early mistakes spread downstream, and it gets hard to tell where things went wrong.

A graph lays out who does what, in what order, and under what conditions. The LangGraph docs set out the terms well. A node is one unit of work: an agent or an ordinary program. An edge is the path to the next step, and it can branch on a condition. State is the shared record every node reads and updates, and an interrupt is a point where the flow pauses for human approval.

![Market research and competitor analysis feed planning, planning goes to build, build goes to review. A failed review goes back to build only; a pass goes through human approval to launch. Planning and review share state](../assets/diagrams_en/layers-graph.png)

The biggest gain is that a failure goes back only to the step that failed, not to the very start. A loop lives inside the graph: the "build ⇄ review" pair above is one loop. [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api) · [OpenAI, a practical guide to building agents](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf)

## Which layer are you stuck on?

The five layers don't replace each other; they wrap each other. So when something goes wrong, skip the jargon and ask "which layer am I stuck on?" Then fix that layer.

| Symptom | Layer | Do this first |
| --- | --- | --- |
| It builds the wrong thing | Prompt | Make the task, constraints and format explicit |
| It doesn't know your situation, or forgets earlier details over time | Context | Search when needed, notes, compaction |
| It knows the rule and breaks it anyway | Harness | Remove the permission or add a hook that blocks it |
| A person keeps checking results by hand | Loop | Success criterion, separate checker, try limit |
| Multi-step work fails at the end and restarts from scratch | Graph | Split into steps, send failures back only to that step, share state |

**Related** [Claude Directs, Codex Does the Work: A Bridge to Save Claude Usage](ai-workbench-routing.md) · [Saving Claude Tokens by Having Local AI Read a 1,069-Page Book](local-llm-reading.md) · [Why I Used LTX for the Robot Arm and H3 for the Classroom](ltx-vs-h3.md)
