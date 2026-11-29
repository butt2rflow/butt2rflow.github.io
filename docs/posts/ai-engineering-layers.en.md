---
title: "From Prompt to Graph: Holding the Five Layers of AI Engineering Up to My Workbench"
nav_title: "Five Layers of AI Engineering"
date: 2026-11-29
tags: [claude-code, codex, ltx, minimax-h3, agents]
lang: en
description: "While testing LTX video, I heard the story of five layers: prompt, context, harness, loop and graph. Habits I had picked up on my workbench without naming them matched the industry terms one by one. The one gap was a stop rule for loops."
---

# From Prompt to Graph: Holding the Five Layers of AI Engineering Up to My Workbench

It started with a comment under a YouTube video comparing LTX and MiniMax. A community-built extension (MSR) lets LTX take several reference images, the commenter said, and if you swap the light distilled model for the dev model with the right settings, you get something close to MiniMax. My GPU happened to be free, so I tried it.

I gave it two references: a golfer in a white cap, and a photo of the wrist sensor I built. The golfer's face and clothes held up the whole way. The sensor's hand case did not. It kept turning into a small box she held in her fingers. The dev model added only about 20% to the render time and sharpened the glove and strap a little, but the case problem stayed. With the same references, H3 worked at half the resolution but finished in under a minute, kept one continuous shot, and put the case on the back of her hand.

![The same golfer and sensor references. Left, LTX dev with MSR has her holding the case; right, H3 puts the case on the back of her gloved hand](../assets/diagrams_en/layers-ltx-vs-h3.jpg)

Around then I heard that the name for the craft of getting work out of AI has moved through five stages: prompt, context, harness, loop, graph. Each new name wraps the one before instead of replacing it. Martin Fowler's site sums it up in one line: "Agent = Model + Harness." You rent the model; what makes it dependable is everything around it.

![Five nested boxes: context wraps prompt, harness wraps context, loop wraps harness, graph wraps loop](../assets/diagrams_en/layers-nest.png)

None of it sounded new. Handing work to Codex, having Qwen do the long reading, blocking risky commands up front: these were habits I had picked up on my own. The industry already had a name for each.

| What I was already doing | Industry term |
| --- | --- |
| Choosing every word of a video prompt | Prompt engineering |
| Qwen reads the long text, Claude gets only the summary | Context engineering |
| Rules files, GPU job approval, blocking risky commands | Harness engineering |
| Codex builds, another Codex reviews, then fix | Loop engineering |
| Job IDs, handoff notes, approval before publishing | Graph engineering |

With names attached, scattered habits lined up into one picture. The video test I had just run touched every layer, so I used it to walk through each one.

## In 30 seconds

- The way we get work out of AI widened in five steps: prompt, context, harness, loop, graph. Earlier layers stay inside the later ones.
- My workbench was already doing most of it without the names. Claude sets the scope, Codex builds, a second Codex reviews, and local Qwen does the long reading. Now each habit lines up with an industry term.
- What was missing was a stop rule for loops. Now any repeating job starts with a success criterion, a checker who isn't the maker, and a stop after three tries or the same failure twice.

## Prompt: write "no tripod" and you get a tripod

The first layer is saying exactly what you want. Split it into role, task, constraints, an example and an output format, and the results gather where you expect.

In the LTX test a tripod kept appearing in the corner. It was my own sentence. I had described "a camera locked on a tripod", and when the tripod showed up I added "no tripod". In this LTX test, writing "no tripod" still produced a tripod. The word alone seemed to pull the picture that way. Dropping both words and writing only "static locked-off shot" made it go away.

A good prompt still can't supply facts the model never saw. No description of my sensor beats a photo of it, which is where the next layer comes in. [Anthropic prompt engineering guide](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview)

## Context: the window is small, and it blurs as it fills

The second layer is feeding the model what it doesn't know, in the right amount. Anthropic calls context a finite "attention budget": every token (a small chunk of text) spends some of it, and finding earlier details gets harder as the window fills. Picking only what the job needs matters more than adding more.

The reference photos were context too. My first sensor photo showed it on my wrist, and that arm appeared in the opening frames of the video. A photo cropped to just the sensor made the arm disappear.

On my workbench, [having local Qwen read long documents](local-llm-reading.md) follows the same idea. Qwen reads the whole book; Claude sees a short summary and only the passages a decision needs. [Anthropic, context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

## Harness: don't ask, block

A harness was originally tack for a horse. In AI it means the rules files, tools, permissions and checks around the model. Fowler's article splits it into guides that steer before the agent acts and sensors that let it correct itself afterwards.

The point is to make the wrong move impossible rather than to forbid it in writing. A rules file can say "never delete production data", and a model can still delete it while fixing something else. Claude Code has hooks that inspect a tool call just before it runs, so a dangerous command can be stopped outright.

During this test, Claude itself hit Claude Code's permission check twice. Once when it tried to start ComfyUI in a test mode to check the new nodes, and once when it tried to read a stored access-token file for a download. Each time it went back to the normal route: the official download tool, which uses the stored token itself, and the usual launch script. With the guard in place, the worker ends up on the path you intended. [Fowler, harness engineering](https://martinfowler.com/articles/exploring-gen-ai/harness-engineering.html) · [Claude Code hooks](https://code.claude.com/docs/en/hooks)

## Loop: decide when to stop before you start

The fourth layer turns human checking into a repeating structure: build, check, fix, until the result passes. Anthropic describes it as splitting an evaluator from an optimizer. For autonomous agents, it notes that stopping conditions such as a maximum number of iterations are common.

My video test had exactly this shape. Render, look at the frames, fix the prompt, render again. What I hadn't set was when to stop. Only after three rounds and a dev-model download did I admit the same miss kept coming back. Had I written the following down first, I'd have moved to H3 sooner.

![Render, check the frames; if the case is on the back of the hand, done; if not, fix the prompt and render again; after three failures or the same miss twice, stop and switch to H3](../assets/diagrams_en/layers-loop.png)

So I added three lines to my workbench rules. Write the success criterion so it can be checked by eye, not "until it looks good". Let someone other than the maker do the checking. And stop after three tries by default, or after the same failure twice in a row, and report. [Anthropic, building effective agents](https://www.anthropic.com/engineering/building-effective-agents)

## Graph: send failures back to the step that failed

The last layer designs the whole job: who does what, where a pass goes and where a failure goes. The LangGraph docs describe it as nodes (a unit of work), edges (the path to the next one) and state (the record everyone shares), with pauses where a person has to approve.

When I built [the bridge between Claude and Codex](ai-workbench-routing.md), I didn't think of it as a graph. Looking again, that's what it is. Claude sets the scope and the done criteria, Codex builds, another Codex reviews. A failed review goes back to that step only, not to the start. Publishing and buying wait for my approval. The run folders and the handoff file act as shared state.

![Jae's request goes to Claude, which sets the scope; Codex builds; another Codex reviews and sends failures back; on a pass Claude makes the call and Jae approves. Qwen and Muse help Claude with reading and product search](../assets/diagrams_en/layers-graph.png)

This time I skipped a box. My rules say Codex supervises video generation first, but the test was fun and Claude ran the renders itself, with Codex quota still available. A graph you don't follow doesn't help much. Renders go back to Codex now, with the three lines above in every job description.

## Which layer are you stuck on?

What the names gave me is a quick answer to "what do I fix?" when something stalls. Ask where it got stuck rather than memorising the terms.

| Symptom | Layer | First fix |
| --- | --- | --- |
| It builds the wrong thing | Prompt | State the task, constraints and format |
| It doesn't know our situation, or forgets after a long session | Context | Feed only what's needed; summarise long history |
| It knows the rule and breaks it | Harness | Remove the permission, or add a hook that blocks it |
| A person keeps checking its output by hand | Loop | Success criterion, a separate checker, a stop rule |
| Multi-step work fails late and restarts from scratch | Graph | Split the steps; send failures back to their own step |

**References** [Anthropic, context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) · [Anthropic, building effective agents](https://www.anthropic.com/engineering/building-effective-agents) · [Anthropic, harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) · [OpenAI, harness engineering](https://openai.com/index/harness-engineering/) · [Fowler, harness engineering](https://martinfowler.com/articles/exploring-gen-ai/harness-engineering.html) · [LangChain, the rise of context engineering](https://blog.langchain.com/the-rise-of-context-engineering/) · [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)

**Related** [Claude Directs, Codex Does the Work: A Bridge to Save Claude Usage](ai-workbench-routing.md) · [Why I Used LTX for the Robot Arm and H3 for the Classroom](ltx-vs-h3.md) · [Saving Claude Tokens by Having Local AI Read a 1,069-Page Book](local-llm-reading.md)
