---
title: "Adopting Qwen4: One Model on One RTX 3090"
nav_title: "Adopting Qwen4"
date: 2026-12-04
tags: [local-llm, qwen, ollama, llama-cpp, rtx-3090, claude-code]
lang: en
description: "I brought Qwen4-35B-A3B onto my RTX 3090 about three hours after it came out. Updating Ollama on the way doubled the speed of the model I already had, and the 36 GB model fit in 24 GB by keeping its n-gram table on the SSD. How two local models became one."
---

# Adopting Qwen4: One Model on One RTX 3090

In [Reading a 1,069-page book with local AI](local-llm-reading.md) my RTX 3090 shared the work between two Qwen models. Qwen3.8 27B took the jobs that had to stay faithful to the source, and Qwen3.6 35B took the ones that had to be fast. After I built the [work bridge](ai-workbench-routing.md), long reading went to the bridge's "local Qwen" slot.

Then Qwen4-35B-A3B came out. I started downloading about three hours after release, and sighed as soon as I saw the file: the 4-bit Ollama build (numbers squeezed down to shrink the model) was 36 GB. A 3090 has 24 GB. My first call was "this one won't fit in the house."

It fit. And on the way I got a present I hadn't expected.

## On the way: update Ollama, get twice the speed

Running Qwen4 needed a newer Ollama; the 0.40.11 I had couldn't read the model. So I moved to 0.40.21 and, just in case, measured the two models I already had first.

![Updating Ollama from 0.40.11 to 0.40.21 took Qwen3.8 27B from 57 to 124 tokens/s and Qwen3.6 35B from 164 to 197. The new Qwen4 runs at 112 on Ollama and 178 on llama.cpp with MTP](../assets/diagrams_en/qwen4-speed.svg)

*Rough numbers: short outputs, one or two runs. The 0.40.11 values were measured earlier with a different prompt.*

Without changing a single model, my main Qwen3.8 27B went from 57 to 124 tokens per second, more than double. Qwen3.6 35B went from 164 to 197. I didn't track down why. My guess is the newer llama.cpp engine inside the new Ollama, but that's a guess.

The lesson came before the new model even moved in: **before you swap models, update the program that runs them.** One update can double the speed of what you already have.

## How 36 GB fit in 24 GB

Qwen4-35B-A3B is bigger than its name. Only about 3B parameters work on each token, but a large lookup table, the **n-gram table**, sits next to them, and the whole thing comes to about 56B. Ollama couldn't put all 36 GB on the GPU and split it 61% GPU, 39% CPU. It still ran at 112 tokens per second, but GPU memory was full at 23.5 GB, with no room to share the card.

![The 36 GB Ollama 4-bit file is larger than a 24 GB GPU. llama.cpp keeps the lookup-only 11.5 GB n-gram table on the SSD and puts only 20.5 GB on the GPU](../assets/diagrams_en/qwen4-fit.svg)

The community had the answer. The model page had a discussion titled "Looks like it's too fat to be local", and a reply underneath got to the point: the n-gram table is only looked up, so it can live on the SSD. llama.cpp can already keep big tables on disk and read only the rows it needs. Loaded that way, Unsloth's 4-bit build (UD-IQ4_XS) puts just 20.5 GB on the GPU, and its accuracy is only 0.1 point below the original.

"36 GB won't fit" was wrong. The question wasn't the file size; it was which part of the file has to be on the GPU.

## The next step: llama.cpp and MTP

Running llama.cpp directly instead of Ollama unlocks **MTP**. A small extra head guesses the next few tokens, and the main model checks the guesses in one pass. When the guesses are right, you get several tokens at once.

The same Qwen4 ran at 112 tokens per second on Ollama, 116 on llama.cpp, and 178 with MTP on. 74% of the guessed tokens were accepted. GPU memory even dropped a little, to 22–23 GB. My old main model, Qwen3.8 on Ollama 0.40.11, ran at 57, so on the same card this is roughly three times faster.

The bridge's local slot now uses this setup. On the first request the server comes up and answers in about 18 seconds, and it shuts itself down after about 30 idle minutes to free the GPU. While a `claude-local` window is open it stays up. I ran reading, a thinking question, a photo check, a drawing, a Korean summary and a `claude-local` search once each; all finished correctly.

## Did it get smarter? The same tests for all three

Speed is no use if the answers are wrong, so Qwen4 got the tests Qwen3.8 and 3.6 had taken before.

![On one reasoning question Qwen4 took 8–12 s, Qwen3.8 33–85 s and Qwen3.6 58–67 s. Looking up 20 facts with claude-local took Qwen4 291 s and Qwen3.8 1,155 s](../assets/diagrams_en/qwen4-think.svg)

The biggest change is **how long it thinks**. On the same reasoning question Qwen4 got it right with 600–1,000 thinking tokens in 8–12 seconds. Qwen3.8 used 2,300–7,800 and took 33–85 seconds; Qwen3.6 only answered after hitting the thinking cap. All three were right; Qwen4 just didn't take the long way round.

Qwen4 accepts four thinking levels: off, low, high and xhigh. A claim going round the community said low thinks longer and xhigh writes only a few sentences, so I measured it. Nothing was inverted. At every level the thinking stays a few sentences and the working goes into the answer, so on problems like these the levels barely differed. With thinking off, it got one answer in six wrong.

Most other tests were about the same or better.

| Job | Qwen4 | Qwen3.8 27B | Qwen3.6 35B |
|---|---|---|---|
| Web research, 7 questions | 6 right, 1 honest "not found" | mostly "not found" | invented an institution |
| `claude-local` search, 20 facts | about 18, 291 s | 19, 1,155 s | 16; on one question it looped through 48 tool calls and was cut off |
| Reading scanned text, 3 pages | 56/56 | all right | all right |
| Drawing question | hole size and thread depth both right, 7 s | depth wrong, 13 s | misread the diameter |
| Checking 7 photos | read the text well but missed a photo from the wrong place, 15 s | caught the most, 49 s | many false alarms |
| Three book chapters, 48 questions | 48/48 | 48/48 | 48/48 |
| Wrong claims in 6 summaries of those chapters | 1 | 0 | 3 |

*Apart from the reasoning question, the 3.8 and 3.6 values come from last October on the older Ollama. Every model ran once.*

On photo checks and book summaries (1 wrong claim vs 0) Qwen3.8 was a little better. That's the cost I accepted for going down to one model.

## The one weakness: Chinese characters in Korean

One weakness came back more than once: asked to summarize in Korean, Qwen4 sometimes slips in Chinese characters. Both short summary tests had three each, and one of the six book summaries had three.

So the local tools got a checker. If a Korean answer contains Chinese characters, it is thrown away and written again. After that change, one test run on the real GPU produced Korean summaries with none.

## The faster update I sent back

A few days after the adoption, a new version of the small head that guesses the next tokens came out. It was a small update: the model stays as it is and only that part gets swapped. Depending on the job, it made things 4–7% faster. I can barely feel it, but it cost nothing, so it stayed.

While I was at it, I tried a newer llama.cpp too. This time the difference showed. Korean summaries, which had started at 163 tokens per second, went up to 187. Then the drawing question I always ask came back with a different answer: it read a 6.65 mm hole as 6.85 mm. I asked six times and got 6.85 six times, while the version I had been using got 6.65 right all six times. In the photo check, one photo out of twenty-one sent it into repeating the same sentence without end.

The other numbers it read from two drawings matched between versions, so I wouldn't call the new one bad. But on a drawing, 0.2 mm can be the difference between a part that fits and one that doesn't. That's not worth a little speed, so llama.cpp went back to the version I had. The drawing and the twenty-one photos are now the entrance exam every new version takes first.

The first one to sit it was Google's LiteRT-LM, an engine that runs a smaller, squeezed-down copy of the same Qwen4. It needed about 7 GB less GPU memory, so I had my hopes up. In practice it was slower, and it read that hole as 6.85 again, because it shrinks the drawing before looking at it. It failed the exam, so llama.cpp stays.

## From two models to one

![Before: Qwen3.8 27B for faithfulness, Qwen3.6 35B for speed. Now one local Qwen4; coding goes to Codex and the backup is hosted Claude Code](../assets/diagrams_en/qwen4-roles.svg)

With Qwen4 nearly as fast as 3.6 and, photo checks and book summaries aside, about as accurate as 3.8, there was no reason to keep choosing between two models. I deleted 3.8 and 3.6.

I thought about keeping one as a spare and decided not to. Coding already goes to Codex through the [work bridge](ai-workbench-routing.md), and when the local model is busy or stuck, hosted Claude Code takes over. With one local model there is also only one way it can claim the GPU, which keeps things simple.

The adoption came with a house clean-up too: clearing old training checkpoints and unused images took free disk space from 165 GB to 576 GB, even after downloading the 33 GB new model file.

## Sharing one GPU by message

While I measured, the same 3090 was also running a robot-training experiment: generate 600 robot demonstrations in a simulator, train on them, evaluate. Both jobs use a lot of GPU memory, so they couldn't run at the same time.

![The robot-training chain and the local-LLM session agreed the order by message. When the chain paused, Qwen4 was measured; when the GPU was returned, the chain picked up where it stopped](../assets/diagrams_en/qwen4-gpu.svg)

So the two Claude sessions took turns by message. The local-LLM side asked, "Could you pause after this one evaluation?" The robot side stopped before its next step and replied "paused". When the measurement was done, the local side unloaded the model, checked that GPU memory was free, and sent "GPU returned". The robot side then continued from where it had stopped. They swapped three times in one day, and neither side's results were damaged.

## Limits

- Speeds come from short outputs, measured once or twice, so they are rough. Long inputs may behave differently.
- The quality comparison is small and ran once. Some 3.8 and 3.6 values are from last October on the older Ollama.
- The grading script had two bugs (an upper-case key, bold text). I checked those answers by hand and counted them as right.
- GPU memory with very long inputs (64K tokens and up) is not measured yet.

The direction was still clear. The new family member fit the house and took over the work two models used to share.

---

**Earlier posts** [Saving Claude Tokens by Having Local AI Read a 1,069-Page Book](local-llm-reading.md) · [Claude Directs, Codex Does the Work: A Bridge to Save Claude Usage](ai-workbench-routing.md)

### Sources and notices

Model structure, licence (Apache-2.0) and official benchmarks follow Qwen's Hugging Face model card. The Artificial Analysis Intelligence Index is 25 for Qwen4-35B-A3B and 20 for Qwen3.8-27B. Keeping the n-gram table on disk, and the size and accuracy of each 4-bit build, follow Unsloth's documentation and llama.cpp's `--lazy-mode` description; the new version of the guessing head follows Unsloth's notes on Hugging Face; the "too fat to be local" discussion is on the Hugging Face model page. The four thinking levels are listed on the model card, and I checked them directly on my own llama.cpp server. All speed and quality numbers were measured on my own RTX 3090. For the book test I report only the counts (three chapters, 48 questions, 6 summaries), not the content. Qwen is a trademark of Alibaba Cloud, Ollama of Ollama Inc., Claude and Claude Code of Anthropic, Codex of OpenAI, and NVIDIA, RTX and Isaac Sim of NVIDIA Corporation; they are used only to refer to the products.

### Glossary

- *4-bit (quantization)*: a build whose numbers are stored in 4 bits so the file and memory are smaller. UD-IQ4_XS is the name of Unsloth's 4-bit build
- *Tokens per second*: how many pieces of text a model produces per second
- *MoE (mixture of experts)*: a model split into many "experts", using only some for each token. Only about 3B of the 35B work at a time, so it's fast
- *n-gram table*: a large table of precomputed values looked up by character groups. It's only looked up, not computed, so it can stay on disk
- *MTP (multi-token prediction)*: an extra head guesses the next few tokens and the main model checks them in one pass
- *Ollama, llama.cpp*: programs that run language models on your own computer. Ollama wraps an engine like llama.cpp to make it easier to use
- *claude-local*: a command that opens the same Claude Code screen with a local model answering
