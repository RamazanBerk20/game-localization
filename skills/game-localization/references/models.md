# Model selection and quotas

## Preferences

These are the user's preferred labels and effort settings. They are alternatives within a role. Match each to the user's actual inventory, exact version, supported settings and host capabilities. Don't guess API identifiers, expose keys, claim a model ran from its name, or emulate a swarm by relabeling one answer.

| Role | Requested pool | Effort |
|---|---|---|
| Tooling | GPT 6.3 Astra, Opus 5.6, Gemini 4 Neon | High |
| Translation | DeepSeek 4.1 Flash 1214 swarm | Maximum |
| Translation | Haiku 5.5, GPT 6 Luna, Gemini Helium | High |
| Translation | Local agents such as Gemma 4 26B A4B or a better fit for the language | Maximum where supported |
| Review | GPT 6.3 Astra, Opus 5.6, Gemini 4 Neon | Medium |

If a label is ambiguous, resolve the installed tag with the user or runtime. Do not silently substitute a different size or generation. If effort controls are unavailable, use an approved default and record the limitation. When no listed model is available, assign roles by demonstrated capability within the allowed pool.

## Allocate scarce calls

1. Establish the per-provider and shared account limits in the user's units (requests, tokens, money or time), reset window with time zone, allowed data, parallelism, and reserved amount. Ask how much should go to each stage. If the user wants a suggestion, propose a plan based on counts and risk. Respect a user's existing authorization and hard ceilings. A model listing alone grants no cloud budget.
2. For tight limits, do parsing, repetition checks and routine drafts locally when possible. Spend selected calls on unknown formats, culturally sensitive lines, ambiguous choices and independent review. For broader coverage, divide work by coherent scenes, reserving a review pass and room for repairs. With no local worker, prioritize a small complete flow and queue the rest. No approved extra quota means no extra cloud calls.
3. Estimate cost from a representative batch including repeated context, reasoning if billed, output, retries and review. Use the actual plan or provider meter. If the upper bound is unknown, ask for a bounded pilot or keep the work offline. Avoid speculative retries.
4. Maintain one ledger per shared limit. Record provider, window, cap, prior use, reserve, committed in-flight maximum, actual charges, stage, batch ID and remaining balance. Before dispatch reserve the worst-case charge centrally. Check every limit. Reconcile against measured usage after each call and count uncertain calls conservatively. Example with 20 calls remaining and 4 reserved for review, only 16 are available for other work. If 3 of those are in flight, dispatch at most 13 more. Use the review reserve only for its agreed purpose.
5. Commit valid results as they arrive. At a cap, rate limit, unknown balance or repeated failure, stop affected calls and record outstanding assignments, pending issues, glossary version, usage, reset time and checkpoint location. On resume, reconcile saved results before any retry. On confirmed exhaustion, follow the automatic failover procedure within the approved pool. Ask only before expanding authorized providers, budgets or data access. Never rotate accounts to evade limits.

For an authorized swarm, assign disjoint scenes with one writer per ID and read-only context from adjacent scenes. Share versioned terminology and character notes. A coordinator resolves proposed terms, merges by ID and checks consistency across boundaries. Keep all workers under the same ledger. Use a different reviewer where possible. For one agent, make a fresh target-first reading before revisiting the source.

## Research a local translator for each direction

When local translation is being considered and the pair is known, perform a fresh public web search. Use only language names, direction, script, model names and public hardware constraints. Keep project names, lines, screenshots and private details out of searches. If browsing is forbidden or unavailable, disclose that limitation and rely on approved installed options and local tests.

- Search for the exact source → target direction, language-specific models, recent translation evaluations and native-speaker evaluations. Repeat with the target language's own name. Look for dialogue, document context, pronouns, terminology and instruction following. A reverse-direction score or broad multilingual average is weak evidence.
- Check original model cards, papers and runtime documentation. Starting points include [Google TranslateGemma](https://huggingface.co/google/translategemma-12b-it) and [Tencent HY-MT](https://huggingface.co/tencent/HY-MT1.5-7B). Check successors and language-specific alternatives at run time. Use these examples to start a fresh comparison. Verify local weights, exact language support, prompt format, licensing for intended use, quantization, context capacity, peak RAM/VRAM with cache and speed. Distinguish measured requirements from estimates.
- Compare the approved baseline and viable candidates on the same small set of permitted examples. Include ambiguous UI, a branching choice, a joke, informal and formal speech, inflection, placeholders and a tight display limit. Include target-specific challenges. Use each model's documented template. For translation-only models, have tooling handle IDs and checks separately. Verify whether the translator actually uses context.
- Hide model names during scoring where feasible. Reject broken syntax or changed gameplay meaning for that sample. Count errors and compare intent, naturalness, character consistency, terminology, display fit and speed. Seek a fluent reviewer for unresolved subtleties. Do not claim a winner from parameter count, self-assessment or an unrun trial.
- Give dated source links, evidence gaps and deployment tradeoffs. When evidence favors a local model outside the approved pool, ask explicitly whether to add it. Automatically use already approved qualified local backups when eligible cloud capacity runs out. If it is missing, ask before any download, license acceptance or installation. Offer to keep the current model. Continue unaffected approved work while waiting.

> For [direction], [candidate and quantization] looks stronger than [baseline] on [evidence]. It needs [resources] and has [tradeoff]. May I use it for [pilot or scope], or should I keep [baseline]?
