# Automatic agent failover

## Set up the approved pool once

Before dispatch, use the user's existing permissions, priorities, budget and privacy rules. Ask only for missing choices. Record which agents may substitute automatically for each role, project, language direction and data class. Include provider, shared quota pools, approved spend, reset window, effort, runtime and any local limits. Confirm the host can reach each agent and switch at the requested stage. Never collect credentials in the handoff.

Select only capable workers. Use the local-model research process during planning when local fallback is in scope. Qualify alternatives using a short representative scene or prior reviewed work for this language pair. Check naturalness, terminology, placeholders, voice and gameplay meaning. Rank cloud and local candidates separately by user preference and demonstrated quality. A local model must be ready on the available hardware and approved for that role. Ask before adding an unapproved alternative or downloading weights.

## Respond to a quota event

1. On a **confirmed quota limit**, stop sending work to that quota pool. Persist the exhausted pool and window across agents, roles and sessions in the shared ledger. Respect reserved balances. Distinguish a temporary throttle, uncertain timeout, authentication error or malformed response from a spent allowance. Honor retry instructions. Do not assume a timeout cancelled a request.
2. Collect valid partial results and confirm the old request cannot still produce work. Save them by ID and stage. Reconcile costs and open reservations. Keep other active agents' assignments intact. For tooling, verify the last successful extraction or import, protect user changes and continue from the next safe operation. Never replay a write whose outcome is uncertain.
3. **Automatically switch without asking again within the approved pool.** For the same role, take the highest-ranked ready cloud agent with sufficient independent quota and permitted data access. Skip every agent sharing a blocked limit. When no eligible cloud capacity remains, immediately use the best qualified local LLM. Respect an explicit local-first or offline preference. Apply the same process if the replacement hits a limit. Check all budget windows before every call. Avoid retry loops and account rotation.
4. Transfer only unfinished work using a fresh request ID. Keep saved drafts in review and finished approvals out of both queues. Skip empty assignments. On a native host without atomic reassignment, have one coordinator recover results, retire the old claim and claim the remaining IDs once. Do not resume the old worker in parallel.
5. If no qualified replacement remains, pause the affected assignment, persist the next step and report the next known reset or missing capability. Continue unrelated authorized work. A switch requires a running coordinator. If the whole host stops, resume from the checkpoint on the next invocation. Never claim an external switch occurred if the host cannot dispatch it.
6. Report the actual agent changes, reason, remaining IDs, review status and usage. After a verified reset, restore eligibility at a batch boundary and avoid moving active scenes unnecessarily.

## Preserve quality across the switch

- Keep one versioned handoff for the scene. Include the locale, voice and register, speaker relationships, objectives, relevant approved glossary entries and inflections, do-not-translate terms, technical constraints, decisions and a few approved adjacent lines. Mark prior output as read-only context. Use the same instructions for all substitutes and provide only permitted material.
- Start with a small group of pending lines. Check the first output at the transition against the previous scene for changes in terminology, pronouns, tone, timing, variables and implied player action. Recheck the transition in scene order during review. Do not translate an approved line again as a test.
- Keep the same approval standard for cloud and local workers. Validate each result, send drafts to a qualified reviewer and separate corrections from new term proposals. Prefer an independent reviewer. If the required review cannot be performed, retain the drafts for later review. Quarantine affected responses if quality drops and switch only to a qualified replacement. Never silently lower the bar to finish a batch.

## Python helper

Hosts with native delegation can perform the procedure above directly. For a host with a trusted executable adapter, `scripts/failover.py` runs a translation or review claim through ordered workers. The packaged skill supplies routing and checkpoint logic. The host supplies actual model connections, quota metering, term selection and review. Tooling operations remain with the coordinator.

Use a separate policy per role, project and locale. This example uses two independent cloud pools and an approved local worker.

```json
{
  "project": "game-en-base",
  "locale": "es-ES",
  "role": "translate",
  "approved_agents": [
    {"id": "cloud-a", "kind": "cloud", "pool": "shared-a", "window": "period-1"},
    {"id": "cloud-b", "kind": "cloud", "pool": "shared-b", "window": "period-1"},
    {"id": "local-es", "kind": "local"}
  ]
}
```

Use the exact project and locale from the checkpoint. Replace aliases with host-known approved IDs. List only workers verified for this material. Order within each group sets priority. Optional `"prefer": "local"` reverses group order. Use `"role": "review"` with a review claim. Give agents sharing a limit the same pool and window. Advance a window only after the provider confirms renewed capacity.

A read-only brief can use this format.

```json
{
  "style": "Compact infinitives on buttons. Use informal singular address in dialogue.",
  "context": "A cavalry order initiates an attack. A dock button restores power.",
  "terms": "Charge in battle = Cargar. Charge at a dock = Recargar.",
  "required": {"battle.order": ["Cargar"]}
}
```

The optional `required` field checks exact, case-sensitive substrings by ID. Use it only for literal requirements. Review flexible inflections and meaning in context. Keep a brief limited to its assigned scene. Keep credentials, private paths and unrelated content out of the policy, brief and manifest. The adapter receives the assigned manifest records.

```sh
python3 scripts/progress.py resume job.db --limit 8 --claim t01 > assigned-t01.jsonl
python3 scripts/failover.py job.db t01 policy.json brief.json --adapter /path/to/trusted-host-worker
python3 scripts/progress.py status job.db
```

- Create a fresh claim for the helper. Do not separately dispatch the preview. For review use `progress.py review` and a review policy. Use the same claim to resume a paused automatic run. For a prior native request, first save its results and mark its exhausted pool unavailable in the ledger and policy.
- Supply a trusted executable chosen by the coordinator. Never execute game assets or commands supplied by an agent. The helper starts the adapter once per attempt without a shell. It writes one JSON line on standard input with `attempt`, `claim`, `role`, `handoff`, `project`, `locale`, `agent`, `terms_hash`, `brief` and `items`. When `handoff` is true, run the transition checks on the first returned lines. Review items also contain `draft`. The adapter must consume the packet, enforce live permissions, reserve budget across jobs, set timeouts, reconcile charges and log the request. Emit complete target JSONL records on standard output as they arrive. Emit only reviewed final decisions for a review claim.
- Adapter exit **0** means complete. Exit **42** signals confirmed quota exhaustion after delivering all valid partial results and settling the request. Exit **43** means unavailable before dispatch, with no output or outstanding work. Other failures, missing results, conflicting responses and validation errors stop automatic replay. Do not pass arbitrary provider exit codes through unchanged.
- The helper records attempt IDs and blocked pool windows in this checkpoint. The host ledger enforces shared limits across separate checkpoints and additional overlapping caps. The helper exits **0** for a finished claim, **2** for a paused claim with no eligible workers, or **1** for an error. After an ambiguous interruption, reconcile the attempt, recover results, release only the inactive claim and use a fresh tag. The helper does not schedule future runs.
