> Superseded by coach-knowledge/coaching-modules-spec.md (17 Dec).

# Proposal: split the coach's knowledge into topic files (17 Dec 2026)

Docs only. No code or `methods.md` change until JP says yes. Written from `methods.md` (156 lines, about 3,800 words) and `cyclotron/coach/_package.py` on `claude/project-thread-rtr81y`.

## 1. How it works today
- `_package.system(kind)` (line 28) joins `house.md` (1,131 words) and `methods.md` (about 3,800 words), plus `onboarding.md` for onboarding. Every call gets all of it.
- That text is marked as cached (`cache_control`). Anthropic reads a cached prefix at a lower price, but only when the text is byte-identical to the last call. So today, all calls in a thread share one cache entry.
- The calls are: `check`, `note`, `reply` (ride), `chat` (general), `plan` (Plan ahead and the plan reply), `onboarding`.

## 2. The point that decides the design
If the system text changes from message to message (for example by keyword in the athlete's latest message), the cache breaks and each call pays full price for a new prefix. Savings from sending less can be eaten by losing the cache. So:
- **Choose the topic files once per thread or per task, not per message.** A ride's check, note and replies all send the same set. A chat thread sends the same set for its whole life, unless a new topic needs a file (then the set grows and the cache is rebuilt once).
- **Keyword matching only ever adds files** to a chat thread, never removes them.
- Real saving is smaller than the word counts suggest because cached reads are cheap. I have not measured this; first step of the build is to log tokens per call before and after.

## 3. The files

| File | Words (approx) | Holds (lines in `methods.md` now) |
|---|---|---|
| `core` (always) | ~1,300 | Who you are 1-5, Use only what you were sent 39-41, How you write 51-76 (de-duplicated), Never 147-156 |
| `ride` | ~850 | How a conversation runs 7-14, Asking before the note 16-24, Reading the activity 26-37, Reading a ride 43-49 |
| `fitness` | ~700 | Aerobic efficiency 78-81, Durability 83-85, Load and recovery 87-92 |
| `numbers` | ~450 | FTP, CP and max HR 94-103, power profile / FTP rating / W' lines from More coaching knowledge (115-117) |
| `flags` | ~250 | Flags on Home 105-111 |
| `strength` | ~150 | Strength lines 123 and 136 |
| `planning` | ~530 | Planning 126-145 (and a new events/specificity part if JP approves it later) |
| `extras` | ~150 | Remaining lines of More coaching knowledge (118-122, 124) |

`house.md` stays as it is (it describes the request format, every call needs it).

## 4. Which files each call gets

| Call | Files |
|---|---|
| ride note (`check`, `note`, `reply`) | core, ride, fitness, numbers, extras. Strength added when the ride log or athlete mentions it. |
| `chat` (general) | core, then added by thread, see section 5 |
| `plan` (Plan ahead, plan replies) | core, planning, fitness (load, recovery and staying tired decide plan size), strength, numbers (FTP check) |
| `flags` wording | core, flags, fitness (sleep and recovery flags), numbers |
| `onboarding` | core and `onboarding.md` only |

## 5. How general chat gets more files
1. The app starts a chat thread with core only.
2. Before each call it checks the athlete's latest message against a short keyword list kept in the code: "FTP", "test", "max HR", "CP" load `numbers`; "tired", "sleep", "load", "fatigue", "recovery" load `fitness`; "strength", "gym", "lift" load `strength`; "plan", "week", "next", "event", "race", "brevet" load `planning`; "ride", "interval", "efficiency" load `ride`.
3. Once added, a file stays for the rest of that thread, so the cached text only ever grows.
4. If a question needs a file and no keyword fired, the coach can answer with `need: ["fitness"]`. The app re-runs that call with the file. This costs a second call, so keyword lists get tuned from the logged misses.

## 6. Repeats and empty lines to remove while splitting (one change each, JP approves the list)
- Lines 69 and 72 both say "propose a profile update". Merge into one.
- Lines 66, 67, 68, 71 all describe settings and note length. Merge into two.
- Lines 73 and 74 are both "never name paths, sections, sources" and join the Never list.
- Line 123 (strength) and line 136 overlap on asking about lifting days.
- Lines 128 and 139 both say "move from base to build when decoupling is under 5%".

## 7. What the build must change
- `_package.system(kind)` takes the file list instead of joining two files.
- `test_methods_text.py`: word budget and the unique-phrase checks run per file; the byte-for-byte copy check against `docs/d2/coaching-methods.md` (`test_coach.py` line 214) needs the d2 copy split the same way.
- A token log per call (files sent, input tokens, cached tokens) so the saving and the misses are measured, not assumed.
- Real checks on JP's own ride notes and chats before the old single file is deleted. Keep the old file until then.

## 8. Not covered
- Event type and specificity wording. Separate decision.
- Whether the saving is worth it: I have not measured how much of today's cost is this text. Step one of the build measures it.
