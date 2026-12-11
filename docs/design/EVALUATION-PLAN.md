!!! success "Status: Current"
    Every evaluation check with its method, pass criterion and status, from the prototype's E1-E16 to E18, the live tier and stability gate before the FABRIC test (2026-10-28).

# The mesh GFS — Exhaustive Evaluation Plan

*Companion to `CORE-PRINCIPLES.md`. Each check has an id, a method, a pass criterion and a status:*
**RUN** = executed by `run/gfs/gfs_eval.py` on the local 8-node prototype fabric (results in
`run/gfs/results/`), **UNIT** = executed by the standalone codec self-test, **PLAN** = specified, needs
the next phase (multi-host mesh, tenant-namespaced fabric, identity provider, scale data), **INFRA** =
needs the pilot environment. Ids map to the harness sections (E1–E11) plus planned sections (E12–E16).

**Latest results (2026-09-17): functional suite 99/99 (run 5), codec self-test 23/23, and the scale
campaigns (240 sites on one host; 72 sites across 8 bridged regions; 10^6-file index) — see
`RESULTS.md` and `SCALE-RESULTS.md`. Rows marked RUN (SCALE) are executed by `run/gfs/gfs_scale.py`.**

## Methodology

- **Environment.** Local: 1 global (index core) + 7 site agents on one host (`launch_gfs_fabric.sh`),
  sites site-a (publisher+storage, server-raid, 24 MiB pledge), site-b (clustered-fs), site-c (server-raid),
  murray (desktop-single), eku (usb-single), nku (server-raid, also index replica), morehead
  (desktop-single), each 2 GiB pledge. Next: HPC 8-host mesh (region per site), then WAN emulation
  (`tc netem` latency/loss/bandwidth per site), then the BTSA nine-site pilot.
- **Harness.** Python (`gfs_client.py` over the Python transport library) drives every action through the same public
  the mesh message API a real client uses; Java internals are exercised only through the fabric. Kills
  and restarts use the launcher. Each check records PASS/FAIL + detail to JSON and Markdown.
- **Repeatability.** Fresh fabric per run (`up` wipes node state); deterministic test data (seeded);
  timing budgets are explicit per check; perf numbers are recorded, not asserted, except where a
  floor is stated.
- **Pass policy.** A section passes when every RUN check passes. Phase exit criteria are listed at
  the end.
- **Independence.** Where the harness verifies a cryptographic property it does so from *outside*
  the Java code (reading fragment files off disk, forging tokens, computing SHA-256 locally).

## E1 — Deployment and fabric integration
| id | check | method | pass | status |
|---|---|---|---|---|
| E1.1 | all agents join the global region | `get_agent_list` | 8 present | RUN |
| E1.2 | dataset staged | local files + sha256 | 8 files | RUN |
| E1.3 | bundle uploaded to every agent | `upload_plugin_agent` | is_updated on all | RUN |
| E1.4 | primary index deploys | `add_plugin_agent` roles=index | pluginid | RUN |
| E1.5 | replica index deploys | roles=index, primary=false | pluginid | RUN |
| E1.6 | the file repository on the publisher | configured scan_dir | pluginid | RUN |
| E1.7 | gfs node on all 7 sites | roles per site | 7 pluginids | RUN |
| E1.8 | index answers | `nodeinfo` | status 10 | RUN |
| E1.9 | capability inventory | `getcapabilities` | document returned | RUN |
| E1.10 | fail-closed start | deploy without `gfs_secret` / without `index_addr` | plugin refuses to start, logged | PLAN |
| E1.11 | plugin reload | remove + re-add gfs instance 20× | no leaked threads/listeners (metrics) | PLAN |
| E1.12 | region-per-site topology | 7 regional controllers federated to a global | E2–E11 pass unchanged | PLAN (multi-host); in process: `MultiRegionChainTest` (3 regions: the writer's WAN bytes are exactly the blocks with no copy in its region); HPC: `eval/cluster/offload.sh mesh` |

## E2 — Node registry, liveness, probing, scoring
| id | check | method | pass | status |
|---|---|---|---|---|
| E2.1 | registration | `listnodes` | 7 UP | RUN |
| E2.2 | site/class recorded | compare config | equal | RUN |
| E2.3 | network probe | probe_mbps > 0 | all | RUN |
| E2.4 | class ordering of score | equal pledges, classes | clustered > server > desktop > usb | RUN |
| E2.5 | availability | ratio of heartbeats | > 0.8 | RUN |
| E2.6 | SUSPECT→LOST timing | kill node, sample states | LOST after lost_ms (+ sweep): 12–20 s measured | RUN |
| E2.7 | non-member site refused | register with site=foo | status 6 | PLAN |
| E2.8 | spoofed node id | message with forged src | ignored: identity from cert-bound src | PLAN (needs D4 signing) |
| E2.9 | availability decay | node down 50 % of window | availability ≈ 0.5, score halves | PLAN |
| E2.10 | probe under load | probe during a saturating restore | RTT within control-plane SLO (isolation) | PLAN |

## E3 — Publication and catalog consistency
| id | check | method | pass | status |
|---|---|---|---|---|
| E3.1 | dataset visible with all files | `listdatasets` | file_count = 8 | RUN |
| E3.2 | hashes equal local sha256 | `listfiles` | all equal | RUN |
| E3.3 | availability state per file | `listfiles` | ONLINE | RUN |
| E3.4 | non-owner cannot list raw index | `listfiles` as outsider | status 6 | RUN |
| E3.5 | non-admin cannot search | `search` | status 6 | RUN |
| E3.6 | admin search works | `search` | 5 hits | RUN |
| E3.7 | modify + add + delete propagate | edit files, poll | delta within 60 s | RUN |
| E3.8 | rename | rename a file | old rel deleted, new rel added, object STALE/ORPHANED handled | PLAN |
| E3.9 | nested dirs / unicode / long paths | fixtures | preserved | PLAN |
| E3.10 | large catalogs | 100k, 1M files | 10^6 files ingested at ~150k files/s (paged deltas of 2000); index heap 1.2–1.8 GB at 1.85 M files; real the file repository publication 50k files in 10 s | RUN (SCALE) |
| E3.11 | publisher restart | restart site-a-pub | re-publish idempotent, seq continues, no duplicate rows | PLAN |
| E3.12 | index restart | restart global | journal replay = same state (statehash), publishers re-register | PLAN |
| E3.13 | stale/duplicate delta | replay old seq | ignored | PLAN |
| E3.14 | source changed after promote | edit promoted file | manifest → STALE, file object cleared | PLAN |
| E3.15 | source deleted after promote | delete promoted file | manifest → ORPHANED, ledger no longer charges | PLAN |

## E4 — Projects and the authorization matrix
| id | check | pass | status |
|---|---|---|---|
| E4.1 | owner creates project | ok | RUN |
| E4.2 | owner adds member | ok | RUN |
| E4.3 | owner adds project delegate | ok | RUN |
| E4.4 | outsider self-add | 6 | RUN |
| E4.5 | dataset owner commits files | ok ×3 | RUN |
| E4.6 | dataset delegate commits | ok | RUN |
| E4.7 | project member (not dataset delegate) commits | 6 | RUN |
| E4.8 | outsider commits | 6 | RUN |
| E4.9 | commit uncataloged path | 9 | RUN |
| E4.10 | member sees exactly committed files | 4 | RUN |
| E4.11 | outsider lists project | 6 | RUN |
| E4.12 | outsider's project list empty | [] | RUN |
| E4.13 | full matrix: {owner, project delegate, member, dataset delegate, admin, outsider} × {create, add member, add delegate, commit, uncommit, list, resolve, promote, getmanifest, delegate dataset} | table of expected statuses | PLAN (extend harness) |
| E4.14 | commit "*" (whole dataset) | all files visible; later-added files appear | PLAN |
| E4.15 | uncommit revokes | resolve → 6 after uncommit; outstanding grants expire | PLAN |
| E4.16 | dataset delegate removal | delegate can no longer commit | PLAN |

## E5 — Access path (routed to origin, enforced at origin)
| id | check | pass | status |
|---|---|---|---|
| E5.1 | member resolve → origin + grant | ok | RUN |
| E5.2 | 8 MiB fetch over dataplane, sha256 verified | equal; MB/s recorded | RUN |
| E5.3 | inline fetch of a small file | equal | RUN |
| E5.4 | outsider resolve | 6 | RUN |
| E5.5 | uncommitted file resolve | 6 | RUN |
| E5.6 | forged grant at origin | 6 | RUN |
| E5.7 | tampered claims at origin | 6 | RUN |
| E5.8 | expired grant at origin | 6 | RUN |
| E5.9 | garbage grant at origin | 6 | RUN |
| E5.10 | grant replay window | reuse within TTL allowed (documented); single-use option | PLAN |
| E5.17 | verified streaming | origin per-chunk SHA-256; missing/corrupt chunks re-requested by range | RUN (SCALE transport, both topologies) |
| E5.11 | grant for dataset A presented to publisher B | 6 | PLAN (second publisher) |
| E5.12 | byte-range fetch | start/len honoured | PLAN |
| E5.13 | 32 concurrent fetches | all verified; p99 latency | PLAN |
| E5.14 | 1 GiB fetch | streamed with bounded memory | PLAN |
| E5.15 | origin offline, DURABLE_ONLY | resolve reports DURABLE_ONLY; restore-through-read from a gateway | PLAN (Phase 5) |
| E5.16 | the file repository actions bypass | direct `streamfile`/`getfile` to the origin the file repository without a grant must be refused | PLAN (FR-D1 authz): open — direct `streamfile`/`getfile` read origin plaintext without a grant (any caller with mesh reach, bypassing the project/grant share surface); the live-tier guard of LIVE-TIER §13 refuses serving verbs on live-backed repositories only |

## E6 — Durability tier correctness
| id | check | pass | status |
|---|---|---|---|
| U1 | RS(k,m) reconstructs from every ≤ m loss pattern for (3,2),(4,2),(10,4),(2,1) | 240 trials | UNIT |
| U2 | RS refuses k-1 shards | throws | UNIT |
| U3 | Shamir t-of-n recovers, t-1 does not | ok | UNIT |
| U4 | wrap/unwrap, wrong KEK fails, GCM tamper detected | ok | UNIT |
| U5 | token verify / forged / wrong secret | ok | UNIT |
| E6.1 | outsider cannot promote | 6 | RUN |
| E6.2 | owner promotes | ok | RUN |
| E6.3 | placement on 5 distinct non-origin sites | ok | RUN |
| E6.4 | encode job DONE | ok; MB/s recorded | RUN |
| E6.5 | DURABLE at index | ok; seconds recorded | RUN |
| E6.6 | 11 stripes × 5; overhead ≈ 1.67 | ok | RUN |
| E6.7 | every fragment present with manifest hash | all | RUN |
| E6.8 | fragments are ciphertext (entropy > 7.9) | all | RUN |
| E6.9/10 | plaintext marker absent from every holder's bytes | 0 hits | RUN |
| E6.11 | no KEK material on holders | none | RUN |
| E6.12 | restore at origin, sha256 equal, no decode needed | ok | RUN |
| E6.13 | holder with manifest access but no key cannot restore | FAILED "no key material" | RUN |
| E6.14 | manifest denied to outsider | 6 | RUN |
| E6.15 | AAD binding: swap two fragments between stripes/objects | decryption fails, restore FAILED | PLAN |
| E6.16 | IV uniqueness | assert nonce ‖ stripe unique per DEK across all objects | PLAN (static analysis + fuzz) |
| E6.17 | policy jurisdiction | `allowed_state_codes` honored; unsatisfiable refused with reason | RUN (SCALE policy) |
| E6.18 | capacity exhaustion | pledge too small → node excluded; store refuses beyond pledge | PLAN |
| E6.19 | promote of 0-byte and 1-byte files | manifest with one stripe; restore equal | PLAN |
| E6.20 | large object (4 GiB) | streaming encode, bounded memory, resumable | PLAN |
| E6.21 | k+m > available domains | refused with reason (site/agent/region domains, allow-lists) | RUN (SCALE policy) |
| E6.23 | survivability profiles | 12 profiles: domain=site/agent/region, min_regions, allow/deny sites, jurisdiction, dataset default | RUN (SCALE policy, 12/12 both topologies) |
| E6.22 | duplicate promote | refused "already durable" | PLAN |

## E7 — Failure injection and repair
| id | check | pass | status |
|---|---|---|---|
| E7.1 | pick 2 victims, 1 spare | ok | RUN |
| E7.2 | index marks LOST | seconds recorded | RUN |
| E7.3 | object DEGRADED | ok | RUN |
| E7.4 | restore with 2 sites down; RS decode on all stripes | sha256 equal | RUN |
| E7.5 | auto-repair re-places a lost index on the spare | ok; seconds recorded | RUN |
| E7.6 | 11 regenerated fragments present | ok | RUN |
| E7.7 | second lost index explicitly DEGRADED awaiting a site | reason contains "awaiting" | RUN |
| E7.8 | returning site → DURABLE again | ok | RUN |
| E7.9 | all UP | ok | RUN |
| E7.10 | > m losses | objects beyond m marked LOST explicitly (8/100 when 17 % of sites vanish at once) | RUN (SCALE storm) |
| E7.11 | loss during encode | holder killed mid-encode: every encode completes via fallback placement (12/12, 52–69 fallbacks), audited | RUN (SCALE tolerance) |
| E7.12 | restore with a dead holder | raced multi-round fetch completes and verifies (5/5) | RUN (SCALE tolerance) |
| E7.13 | index restart mid-repair | in-flight repair re-planned after replay | PLAN |
| E7.14 | repairer loss mid-repair | repair re-dispatched to another node; idempotent fragment ids | PLAN |
| E7.15 | network partition (bridge down) | SUSPECT not LOST until lost_ms; no repair storm; heals on reconnect | PLAN (multi-host); in process: `MultiRegionChainTest` (a region cut mid-publish loses nothing, records nothing there, heals and chains through it again), `FollowerReadTest` (a cut-off follower refuses reads, never serves stale); HPC silent-region form: `eval/cluster/offload.sh silent` |
| E-BR | broker sizing | every class saturated at the heap `eval/broker_sizing.py` gives; negative control at 1 GB | no OOM, no temp spooling, flow-control stalls < 1 s | PLAN (HPC); formulas and worked numbers UNIT (`test_broker_sizing.py`) |
| E-TP-CH | chain against star, R=3 | core_throughput C with `core_replication=star` then `chain` (`eval/cluster/offload.sh chain`, `mesh`) | chain R=3 >= 1.5x star R=3 and >= 0.7x R=1 | in process `ChainThroughputTest` (docs/OFFLOAD.md §5); HPC PLAN |
| E7.16 | repair storm | 40 of 240 sites lost at once: 83–88 objects repaired in 15–79 s, control p99 < 1 ms | RUN (SCALE storm) |
| E7.17 | orphan cleanup | fragments left on a returned site after re-placement are garbage-collected | PLAN |

## E8 — Integrity (scrub)
| id | check | pass | status |
|---|---|---|---|
| E8.1 | scrub detects corruption | bad id reported | RUN |
| E8.2 | index marks BAD → DEGRADED | ok | RUN |
| E8.3 | auto-repair in place → DURABLE | ok | RUN |
| E8.4 | on-disk fragment matches again | ok | RUN |
| E8.5 | fragment deleted outright (data + sidecar) | index-driven audit marks MISSING → repaired in place | RUN (E8.5/E8.6 + SCALE durability) |
| E8.6 | malicious holder returns garbage on getfragment | hash check rejects; restore uses another fragment | PLAN |
| E8.7 | periodic scrub cadence by class | usb scrubbed more often than clustered-fs | PLAN |
| E8.8 | scrub cost | 10 GiB store scrub time, IO throttled | PLAN |

## E9 — Key custody
| id | check | pass | status |
|---|---|---|---|
| E9.1 | KEK custodied t=3/n=5 | ok | RUN |
| E9.2 | holders on 5 distinct non-origin sites | ok | RUN |
| E9.3 | reconstruct refused with 0 approvals | 6 | RUN |
| E9.4 | non-approver cannot approve | 6 | RUN |
| E9.5 | first approval 1/2 | ok | RUN |
| E9.6 | refused below quorum | 6 | RUN |
| E9.7 | holder refuses share without valid authorization | 6 | RUN |
| E9.8 | quorum → token | ok | RUN |
| E9.9 | approvals consumed | 6 | RUN |
| E9.10 | KEK destroyed at origin | ok | RUN |
| E9.11 | restore without key fails closed | FAILED | RUN |
| E9.12 | restore at another site with token (3 of 5 shares) | sha256 equal | RUN |
| E9.13 | origin re-establishes KEK (persist) | ok | RUN |
| E9.14 | audit records approvals/issue/reads/denials | ok | RUN |
| E9.15 | t-1 holders online | reconstruction fails with count | PLAN |
| E9.16 | token expiry / wrong key id / wrong op | 6 | PLAN |
| E9.17 | key rotation | new KEK, new custody round, old objects still restorable | PLAN |
| E9.18 | approver signatures instead of index-minted token | holders verify approver keys | PLAN (Phase 2) |
| E9.19 | HSM-backed KEK | PKCS#11 provider | PLAN (Phase 6) |

## E10 — Reciprocity ledger
| id | check | pass | status |
|---|---|---|---|
| E10.1 | consumed = fragment bytes stored elsewhere | > 13 MB | RUN |
| E10.2 | holders' stored_for_others > 0 | ok | RUN |
| E10.3 | entitlement from formula | 15–22.6 MB | RUN |
| E10.4 | promote within entitlement | ok | RUN |
| E10.5 | promote beyond entitlement refused | 6 | RUN |
| E10.6 | headroom shrinks | ok | RUN |
| E10.7 | network factor capped | ≤ 1 | RUN |
| E10.8 | ledger after repair | consumed unchanged; stored moves from lost to new site | PLAN |
| E10.9 | ledger after delete/orphan | charge released | PLAN |
| E10.10 | false class claim | usb registered as clustered → scrub failures reduce effective score | PLAN |
| E10.11 | paid-in credits | manual credit entry → entitlement | PLAN |
| E10.12 | fairness across sites | no site can consume another's headroom | PLAN |

## E11 — Index consistency, replication, observability, regression
| id | check | pass | status |
|---|---|---|---|
| E11.1 | replica converges (seq) | equal | RUN |
| E11.2 | replica statehash equals primary | equal | RUN |
| E11.3 | MeasurementEngine gauges | present | RUN |
| E11.4 | audit retrievable | ok | RUN |
| E11.5 | the file repository functional regression | 10/10 | RUN |
| E11.6 | journal replay determinism | restart primary; statehash equal before/after | PLAN |
| E11.7 | replica promotion | kill primary; replica becomes primary; nodes re-home | PLAN (Phase 3) |
| E11.12 | replication at scale | replica converges at 10^6 files (hash equal, lag 8 s) when sized like the primary | RUN (SCALE index) |
| E11.8 | journal corruption | truncated last line tolerated; corrupted middle detected | PLAN |
| E11.9 | snapshot + compaction | state equal after compaction | PLAN |
| E11.10 | Raft ×4 | linearizable manifests under partition | PLAN (Phase 3) |
| E11.11 | health inventory | `gethealthinventory` shows gfs OK/WARN/CRITICAL correctly (kill index → WARN on nodes) | PLAN |

## E12 — Security and tenant isolation (zero trust)
| id | check | pass | status |
|---|---|---|---|
| E12.1 | site admission fail-closed | storage node refuses fragments/shares from a non-member owner site | PLAN (add to harness: second publisher with site=foo) |
| E12.2 | tenant-namespaced fabric | with `tenant_namespacing=true`, site tenants cannot reach each other's inboxes/topics except via the flow policy (W-GFS-1) | PLAN (Phase 1) |
| E12.3 | federation core tenant | core cannot read site dataplane topics beyond gfs sinks | PLAN |
| E12.4 | per-tenant QoS | one site's restore flood does not raise another site's control RTT beyond SLO | PLAN (W6) |
| E12.5 | message signing | forged src on `manifestput`/`catalogdelta` rejected by signature | PLAN (D4) |
| E12.6 | crypto inventory | static scan: only SHA-256/384, AES-GCM, HMAC-SHA-384, DRBG, RSA-3072/P-384 | PLAN (CI check) |
| E12.7 | secrets in logs | grep logs for KEK/DEK/share/grant material | none | PLAN |
| E12.8 | fuzz message params | malformed JSON/ids/sizes | no exceptions leak, statuses only | PLAN |
| E12.9 | data-at-rest on holders | fragments are ciphertext (E6.8) — and the index journal/manifests encrypted at rest | PLAN (SC-28) |
| E12.10 | the file repository direct access | origin the file repository refuses non-gfs callers | PLAN (FR-D1): open with E5.16 — no per-caller authorization on the origin the file repository's own actions yet; the live-tier guard of LIVE-TIER §13 covers live-backed repositories only |

## E13 — Performance and scale
| id | metric | method | target / record | status |
|---|---|---|---|---|
| E13.1 | encode MB/s vs block size (256K/512K), k/m (3,2 / 6,3 / 10,4), sizes 1 MiB–1 GiB | sweep | 210–300 MB/s at ≥ 64 MiB; codec ceiling 420–850 MB/s single thread | RUN (SCALE) |
| E13.2 | restore MB/s, all-data vs decode path | same | 280–530 MB/s; decode path 0.18 s per 8 MiB | RUN (SCALE) |
| E13.3 | fetch MB/s vs the file repository baseline (566 MB/s at 128 MiB) | 128 MiB | ≥ 80 % of baseline | PLAN |
| E13.4 | repair time per lost site for 1 GiB | | 205–410 fragments regenerated in 7.3–8.4 s | RUN (SCALE) |
| E13.5 | index op latency at 10^5, 10^6 files | listfiles/resolve p50/p99 | resolve p50 0.2 ms, p99 0.4 ms at 10^6; 6.6k resolves/s from 16 clients | RUN (SCALE) |
| E13.6 | delta throughput | 100k changed files | < 60 s to converge | PLAN |
| E13.7 | concurrent promotes | 8 × 64 MiB; 100 × 16 MiB | 250–330 MB/s aggregate; 100 objects DURABLE in 5 s | RUN (SCALE) |
| E13.8 | 64-node HPC mesh | E1–E11 | pass | PLAN |
| E13.9 | WAN emulation | 30 ms/80 ms RTT, 0-1 % loss per site (Lima VM netem) | §1a ingest and read-back goodput >= 0.5 of the run's LAN reference; commit RPC <= 20 s | RUN 2026-09-30: stock 1/7 cells pass; with the node-leg drain fix (c71fbf1), BBR on the hosts and dataplane_shards=5, 6/7 and 4/7 on a repeat (30 ms passes in every run, 0.74-1.15 at 0-1 % loss; at 80 ms ingest 0.55-0.67 but range reads 0.25-0.57, the open item); commit RPC <= 18 s throughout; repair and 150 ms profiles not rerun (eval/results/campaign/2026093*-2*; docs/OPERATIONS.md §2.1; OUT-24) |
| E13.10 | control-plane isolation under bulk | RPC p99 during a 32-way 512 KiB flood | 1.1 ms at 539 MB/s (single broker); 4.2 ms across bridges at 377 MB/s | RUN (SCALE transport) |

## E14 — Operations
| id | check | status |
|---|---|---|
| E14.1 | plugin runtime health for gfs per role (index seq, registered, store writable) | RUN (implicit) / PLAN (assert via `gethealthinventory`) |
| E14.2 | metric inventory across the mesh includes gfs gauges (per role: `gfs.index.*` on an index, `gfs.store.*` on a store) | RUN (D1: the dashboard detects the deployment and the index address from the inventory alone) |
| E14.7 | live storage monitoring: mesh dashboard Storage tab fed by `storagesummary` + the pushed `gfs_state` beacon | RUN (D1) |
| E14.3 | capability inventory lists gfs actions with params | RUN (E1.9) |
| E14.4 | ToS nag pipeline: downtime → notification → escalation → re-encode | PLAN (Phase 4) |
| E14.5 | operator runbooks: bootstrap, add site, drain/decommission/lost site, rotate key, replace a core peer, fence recovery, audit verify, DR drill, procure a site | WRITTEN (storage core, 2026-09-26); PLAN (drilled end to end) |
| E14.6 | ledger statements per site per month | PLAN |

## E15 — Compliance traceability (NIST 800-53 rev5 / CMMC L2)

*Repointed 2026-09-26 from the prototype to the storage core (OUT-12). Evidence is JUnit test
classes and committed results files. **UNIT (wave 1)** = passed on the wave-1 package branches;
the merged suite and the live fabric checks have not run yet, so no row is RUN. The prototype's own
evidence stays in E4-E9.*

| control | storage-core mechanism | evidence | status |
|---|---|---|---|
| AC-3, AC-6 | every `core.*` request signed by a principal (ECDSA P-384) and authorized against its role bindings for the resolved tenant, collection or version | `CoreServiceAuthTest`, `PrincipalRegistryTest`, `RequestVerifierTest`, `PolicyEngineTest` | UNIT (wave 1); live F11 PLAN |
| AC-4 | tenant isolation in policy and at the service; grants with scope and issuer; keyless GLOBAL domains only for signed public data | `CoreServiceAuthTest`, `GrantLifecycleTest`, `PolicyEngineTest`, `StorageEngineTest` | UNIT (wave 1); tenant-namespaced fabric (E12.2) PLAN |
| AC-5 | system administration grants no data access; no principal binds a role to itself; unscoped roles bind only to system principals | `CoreServiceAuthTest`, `PrincipalRegistryTest` | UNIT (wave 1) |
| AU-2, AU-3, AU-12 | every signed request and every refusal recorded before it runs (principal, action, target, decision, digest, result) | `AuditLogTest`, `CoreServiceAuthTest` | UNIT (wave 1) |
| AU-9, AU-10 | HMAC-SHA-384 chained audit log, chain head anchored in the replicated metadata log; per-request signatures bind each action to a key | `AuditLogTest`, `RequestVerifierTest` | UNIT (wave 1) |
| AU-11 | audit retention and archiving: closed, anchored segments archived to the WORM collection sys-audit/<peer> on tape, local copies dropped once VERIFIED and past the local retention, the chain verified across the archived prefix by its journaled heads, forget redaction by crypto-shred of archived segments (OUT-88) | `AuditArchiveTest`, `AuditLogArchiveTest`, `AuditArchiveServiceTest`, `AuditArchiveClusterTest` | UNIT (2026-10-08, `core_audit_archive` off by default); live on the standing deployment PLAN; retention period owner question S9 |
| IA-2, IA-3, IA-5 | principals authenticate per request; each storage node has its own P-384 key, pinned by the core; core-to-node requests and replies signed both ways; key records checked for strength and custody | `RequestVerifierTest`, `XAuthTest`, `NodeProtocolTest`, `SecretQualityTest`, `KeyFilesTest` | UNIT (wave 1); federated user identity PLAN |
| SC-5 | bounded frames, nonce caches, staging and download budgets, admission refusals instead of queues | `FrameBusTest`, `DownloadBudgetTest`, `StreamServiceTest`, `RequestVerifierTest` | UNIT (wave 1) |
| SC-8 | client transfers keyed per transfer (ECDH P-384, HKDF-SHA-384, AES-256-GCM, HMAC acknowledgements, signed key exchange); node bodies bound to signed digests; replication messages MAC'd | `GktTest`, `GktConformanceTest` (Java/Python golden vectors), `CoreTransferTest`, `RaftCodecTest` | UNIT (wave 1); mTLS on fabric hops PLAN |
| SC-12, SC-13 | master key from 0600 key records or a PKCS#11 envelope, Shamir escrow, kid-aware rotation; one crypto facade with an SP 800-90A DRBG; CNSA suite (AES-256, SHA-384, HMAC-SHA-384, P-384) | `KeyRecordTest`, `KeySourcesTest`, `Pkcs11KekTest`, `KeySplitTest`, `MasterKeyRotationTest`, `RotateMasterVerbTest`, `GfsCryptoTest` | UNIT (wave 1); FIPS 140-3 validated module PLAN (S7) |
| SC-28 | blocks encrypted before they leave the core; upload staging sealed at rest; metadata log integrity-protected | `BlockCodecTest`, `StreamServiceTest`, `CoreLogTest`; cost: `eval/results/staging_cost_cluster_20260926.json` | UNIT (wave 1); metadata confidentiality PLAN (S11) |
| SI-7 | content-derived block ids verified on every read; scheduled scrub; MAC-chained logs replayed fail-closed | `StorageEngineTest`, `MaintenanceSchedulerTest`, `CoreLogTest`, `IndexJournalTest` | UNIT (wave 1) |
| CP-9, CP-10 | metadata committed by a majority of three core peers before acknowledgement, leader failover, snapshot catch-up; durable collections need two or more replicas; automatic repair after a grace; drain, lost and decommission of sites | `RaftSimTest`, `ReplicatedCoreTest`, `CoreServiceClusterTest`, `SiteLifecycleTest`, `MaintenanceSchedulerTest` | UNIT (wave 1); live failover and DR drill PLAN; power-loss campaign in progress |
| MP-6 | discarding an upload erases its staging cryptographically; tenant key destruction | `StreamServiceTest` | UNIT (staging); key destruction PLAN |
| CM-6 | plain secrets refused in plugin config; an unproven fsync barrier refuses start; test hooks off by default | `NodeSecretsTest`, `CoreLogTest`, `CoreTransferTest` | UNIT (wave 1) |

Scale and cost evidence behind these rows: `eval/results/scale/summary.json` (metadata heap, replay,
snapshot and install at 10^7-10^8 blocks), `eval/results/dedup/` (block size on real imaging),
`eval/results/modules/cluster/index_resolve_durable-local-223123.json` (durable audit cost).

## E16 — Pilot readiness (BTSA, nine sites)
| id | check | status |
|---|---|---|
| E16.1 | DUA workflow: site onboarding → federation_members update → first publication | INFRA |
| E16.2 | InCommon login → project membership → fetch | INFRA |
| E16.3 | S3 gateway acceptance with a real tool (aws cli / boto3) against a project bucket | INFRA |
| E16.4 | quarterly restore drill from pledged capacity at two sites | INFRA |
| E16.5 | reciprocity statement accepted by site representatives | INFRA |


## E17 — Failure benchmarks, soak, repeatability, claims (executed by `gfs_failure.py` / `gfs_claims.py`)
| id | check | pass | status |
|---|---|---|---|
| F1 | repairer dies mid-repair | another node completes; object DURABLE | RUN |
| F2 | source holder dies mid-repair | repair completes from remaining sources | RUN |
| F3 | holder serves corrupt bytes | restore verifies via other fragments; scrub marks BAD; repaired | RUN |
| F4 | custody holders lost | reconstruct works with exactly t alive; fails closed below t | RUN |
| F5 | index primary restart | journal replay, all nodes re-register, state hash preserved, replica equal, promote/restore after | RUN |
| F6 | publisher restart | dataset online, sequence resynced, restore + fetch after | RUN |
| F7 | beyond-m loss then return | LOST explicit, restore fails closed, DURABLE after sites return | RUN |
| F8 | mixed load during a storm | ≥ 90 % promotes succeed, all repaired | RUN |
| F9 | global-controller restart ×3 (`globalrestart --runs 3`) | every agent re-registers on its own (no manual restart), zero `STUCK IN CONNECTION FAULT` lines, promote+restore work after each restart (W-GFS-6 fixed in the controller) | RUN |
| S1 | 20-min soak with random kills | error rate ≤ 5 %, all DURABLE at end, RSS < 2× | RUN |
| R1 | repeatability ×3 | throughput CV ≤ 25 % | RUN |
| J1 | Java transport library verified fetch | 5/5 verified quiet and under soak load; median ≥ 200 MB/s quiet | RUN |
| C1 | claims registry | every documented claim PROVEN by executed evidence (`CLAIMS.md`) | RUN |
| I1 | plugin identity across an agent restart (W-GFS-4) | a plugin deployed without a pinned id comes back under the same id after a real JVM restart | RUN |
| B1 | same-host bridge stability (W-GFS-5) | 8 bridged regions on one host: zero `Controller Path Lost` events in a 150 s settle window | RUN |
| G1 | encode geometry (`gfs_encode_geometry_check.py`) | for 8+3, 6+3, 4+2 and 10+4: a file that is an EXACT multiple of k x block_size, and one byte either side, yields `ceil(size/(k*block))` stripes and restores with a verified SHA-256 (defect 19) | RUN |
| D1 | dashboard storage monitoring (`gfs_dashboard_check.py`) | GFS + index auto-detected from the metric inventory, every tab renders (playwright), an agent kill shows its stores LOST and objects not DURABLE on the dashboard within 40 s, all objects DURABLE again within 90 s, poll path healthy while the beacon feeds the UI | RUN |

**Executed 2026-09-18 on the final build** (`run_final_proof.sh`, `run_mesh_fix_proof.sh`, `run_failure_final.sh`):
F1–F9, S1 (0.0 % errors), R1, J1 (5/5 at 393–395 MB/s), I1 (same id back in 17.2 s), B1 (0 flaps), D1 (`run_dashboard_proof.sh`:
GFS + index auto-detected, not-DURABLE objects visible 16.2 s after the kill, 8 stores LOST at 26.2 s, all DURABLE again at 36.3 s,
8 tabs / 0 render errors), G1 (12/12 geometries complete and verified after defect 19 was fixed) and C1
(**59 of 59 claims proven**) all pass; functional E1–E11 99/99 on the same build.

## E18 — Live tier and stability on the HPC cluster (the gate for the FABRIC national test)

*Owner, 2026-10-28: "Make sure this is highly tested and there are good test and evaluation and chaos testing and cases.
This system must be stable. Once we prove it on the HPC cluster, we will move to a much larger scale FABRIC test." Every tool
below runs unchanged on the FABRIC slice: it takes a deployment's endpoints,
never a HPC path. Status: CI = every HPC CI run; RUN = executed on the standing deployment with results recorded;
LOCAL = the tool is built and was run on a private local fabric with a live node (`eval/chaos.py local --live-node`)
with results recorded in `eval/results/chaos/`, not yet on the standing deployment; PLAN.*

**Invariants** (checked after every step of LT-M1, every chaos cycle of LT-C*, and hourly in LT-S1; any violation fails
the run):
- **I1 inventory = disk.** Every file under a live root belongs to a row the core's inventory lists at that node, with
  the size and keyed hash the row's attestation proved; every LIVE row's files are all there. No unencrypted file without a row.
- **I2 no early copy.** No row of a version leaves REALISING, and no byte of it lands on a node, before the version
  commits, for anyone, the writer included.
- **I3 every end is attested.** Every drop request (withdraw, FORGET, LEGAL_ORDER, grant or authority end, eviction,
  node un-admit) ends in a node-signed drop attestation within its bound, or the row stays listed as unconfirmed with
  its cause; never silently gone.
- **I4 legal deletion reaches copies.** After a FORGET or LEGAL_ORDER of a path, no live copy and no audit record names
  it in clear.
- **I5 budgets.** No node holds more than its budget; no tenant more than its admission.
- **I6 core health.** One serving leader; quorum OK; every acknowledged write reads back byte for byte; the state hash
  agrees across peers.

| id | check | pass | status |
|---|---|---|---|
| LT-U1 | live-tier unit and cluster tests (about 250: inventory, triggers, push, attestation, eviction, hostile workspaces, publish, client conformance) | 0 failures | CI |
| LT-M1 | model-based random test (`LiveModelTest`): seeded sequences of publish and derived publish, tape copies recorded and lost, realise (copy and workspace, prefix and whole, reader, tenant-admin and node principal), hold, pin, drop, workspace edit, livepublish, ingest and rebase, withdraw, FORGET, LEGAL_ORDER, audited reads, grants issued, revoked and expiring, admissions and bindings ended, node partition and restart, leader kill, step-down and hand-over, and crash points (`livetier.core.*`, `livetier.node.*`, `publish.block`, `publish.committed`) against a 3-peer cluster with two live nodes; I1–I6 and the authority invariants after every step | I1–I6 hold for 24 seeds x 100 steps in every CI run (4–5 min) and for the nightly and weekly sizes below; a failing seed's operations replay exactly | CI |
| LT-X1 | crash matrix live cells (`livetier.node.write/.synced/.drop`, `livetier.core.registered/.push/.attested`) on a validation deployment beside the standing one (`GK_NAME=val`: the matrix halts JVMs and needs fault injection, which the standing deployment never runs; STANDING-DEPLOYMENT §9b "Crash cells") | each cell recovers to I1–I6 with no operator action | RUN 2026-10-28 on build 88f086d6 (validation deployment `val`: index vala-core, stores vala/valb/valc, live node livev on cluster node 11): all six cells halted at their point and recovered with no operator action, 8 of 8 checks each (acked, agree, census, intents, live_settled, live_partial, live_complete, live_orphan) in 34-69 s; node.write/.synced: the cut realise dropped, nothing left at the node; node.drop: the drop finished after the restart; core.registered/.push/.attested: the realise finished under the recovered core, one LIVE row with its whole tree. `eval/results/HPC/live/crash-live-20261028.json`. To repeat on the final build. |
| LT-C1 | chaos with live load (`eval/chaos.py attach`, live realise/hold/drop/publish churn beside the write/read load): hub restart, agent restart, site roll, live node kill | every cycle recovers within its bound; I1–I6 hold | LOCAL (2026-10-28, seed 18, `chaos-20261028-094829`: live node kill x2 recovered in 39-45 s, hub restart 38 s, core follower restart, tape restarts x2 PASS, I1-I6 held in all 19 checks; the site roll, store restart and the core leader restart after it FAILED on this host's fsync-barrier probe (a restarted store stays INDETERMINATE on a 99 %-full disk), not on the live tier) |
| LT-C2 | stall injection: SIGSTOP the leader (and a follower, and the live node) for 2–20 s | a stall below the election timeout causes no election; above it, one election and recovery within its bound; the stall watchdog logs the cause | LOCAL (follower stalls 2.8-17.7 s: 0 elections; leader stall 13.2 s: 1 election; live node stalls 3.8-15.6 s: no effect beyond their window; the stall watchdog is not on this branch (fix/raft-stall), so its log line is counted, not required) |
| LT-C3 | planned restart hands leadership off: stop the leader with jobs running | no HALTED; the next leader serves within 2 s; no client call fails | LOCAL PASS (2026-10-28, branch fix/clean-stop, seed 4, `--attest --live-node`, `chaos-20261028-194747`: 10 planned stops of the leader, every JVM out by itself in 3.34-3.86 s, the next leader serving 0.726-0.740 s after the signal, no HALTED, 0 failed client calls counting every call that overlapped a stop; before, f493de8e: every JVM killed at 60 s and 5-36 failed calls per stop, `chaos-20261028-161435`; the earlier PASS runs `-165155` and `-184425` each had one failed call the stage then missed, fixed since; OUT-111). Standing deployment: to run |
| LT-C4 | memory pressure on a core node (a co-located memory hog within the job's own allocation) | no election from it, or the stall watchdog names it | LOCAL (768 MiB for 31-86 s beside a leader or a follower, 3 cycles: 0 elections) |
| LT-C5 | live node disk full / budget exhausted mid-realise; live root removed underneath; node clock skew | the realise fails cleanly or evicts by policy; I1, I5 hold | LOCAL (budget: the tenant's admission lowered below a 24 MiB realise, FAILED `quota` with its arithmetic in 3 s, x2; fill: the live root's own filesystem filled to 16.5 MB free, the 24 MiB realise FAILED retryable in 3 s (`the node gave the stream up (nospace)`), x4, `chaos-20261028-123536` PASS; I1 and I5 held after every cycle. The root removed underneath and clock skew are not injected yet: PLAN) |
| LT-S1 | soak: 72 h, chaos every 2–4 h, live churn throughout | canary success ≥ 99.9 % of rounds outside injection windows; 0 spontaneous elections; 0 invariant violations; RSS and open-file counts flat | LOCAL mini-soak (58 min, chaos every 15-20 min, `chaos-20261028-112331`): 0 spontaneous elections, 0 violations in 14 invariant checks, RSS and open files flat; canary 34 of 35 rounds (a tape commit past 180 s): FAIL. The 72 h soak: PLAN |
| LT-B1 | `livebench.py`: cold realise from disk and from tape at 1, 4, 8 flows, warm hit, cross-host | recorded with the build and configuration; regressions flagged by the bench gate | RUN 2026-10-28 on build 88f086d6, standing deployment, livea on cluster node 11, 4 GB in 8 files from the disk stores (on shared project storage), bytes SHA-384 verified: 1 flow 84.5 MB/s (47.3 s, twice), 4 flows 191.8 and 205.7 MB/s, a warm hit 0.41 s with nothing moved; 8 flows not driven (core_livetier_flows=4). Tape-sourced realise not measured (the disk copies were present). OPEN: the 4-flow rate is well under the node leg measured 2026-09-26 (733-1208 MB/s per flow); where it goes (the shared project storage read, the node's decrypt and write, the push) is not yet measured. `eval/results/HPC/live/livebench-lt-b1-88f086d6-20261028-134014.json` |
| LT-E1 | `standing_live_check.py` a–i end to end on the standing deployment | all PASS (f2 once a second tenant-admin has been bound 7 days) | RUN 2026-10-28 on build 88f086d6 (livea re-added with the file repository guard fix — LIVE-TIER §13's live-tier guard: a live-backed repository refuses the serving, writing, deleting and syncing verbs (`getfile`, `streamfile`, `putfiles`, `removefile`, `putfilesremote`, `clearrepo` and the sync verbs), it adds no grant check to origin repositories, so E5.16/E12.10 (FR-D1) stay open): 14 PASS, 0 FAIL, f2 SKIP (its approver smoke-approver was enrolled 2026-10-28T15:23Z: usable from 2026-11-04), in 1820 s, including i (siteb down during a realise: DONE, canary green, core healthy again). `eval/results/HPC/live/live-check-20261028-130325.json` |

**LT-M1 as built (2026-10-28).** A seed determines its operations exactly; they name no version, row or job but
small integers resolved against the model when they run, so any sub-list is itself a sequence: a failure is written
(`target/live-model-failures/<seed>.json`), shrunk by delta debugging, and replayed with `-Dgfs.livemodel.replay=<file>`
or `seed:<n>[:<steps>]`; the cluster's own thread interleaving under the sequence is not replayed, so a timing-sensitive
failure may need its replay run more than once (`-Dgfs.livemodel.replay.times`). The model holds every version's entries
per path (bytes, origin domain, the grant epoch a reference was made under), the roles and admissions it set, workspace
files as it wrote them, and the erasures it asked for; it reads the system only to compare. A step costs about 0.8
thread-seconds, mostly waiting (realise jobs poll at 200 ms; the live tier's 10 s link timeout after a node heals), and a
cluster about 8 s to start, so 200 seeds x 200 steps (the size first planned for CI) is about 9 thread-hours: CI runs
24 x 100; the nightly runs `-Dgfs.livemodel.seeds=300` (200 steps, about 1.6 h at 8 threads); the 10 000-seed run is
weekly on the HPC cluster, sharded by `-Dgfs.livemodel.first` across forks (about 450 thread-hours). `-Dgfs.livemodel.loss=0.05`
makes the core-to-live-node protocol lose, duplicate and reorder messages and frames (safety only, no liveness
expected). Product bugs it found are listed in LIVE-TIER §21 and in the commits that fix them, each with a regression
test.

**FABRIC gate:** LT-U1, LT-M1, LT-X1, LT-C1–C5 and LT-E1 pass on the same build, and LT-S1 completes its 72 h with the
pass criteria above. That build and its configuration are what the FABRIC test deploys.

## Phase exit criteria
- **Phase 0 (this prototype):** all RUN checks pass; perf recorded; codec UNIT tests pass.
- **Phase 1:** E12.1–E12.5 pass on a tenant-namespaced, mTLS-enabled multi-region fabric; E5.16/E12.10 pass.
- **Phase 3:** E11.6–E11.10 pass; E13.5 at 10^7 files.
- **Phase 4:** E6.20, E7.10–E7.17, E13.1–E13.4 at target sizes; LRC hierarchy evaluated against RS on WAN emulation.
- **Pilot:** E16 complete with signed drill reports.
