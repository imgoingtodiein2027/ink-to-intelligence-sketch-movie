# INK TO INTELLIGENCE — Master Movie Bible

**Title:** *Ink to Intelligence: Building Your Own Coding Language & AI Agents*
**Format:** Hand-drawn animated sketch feature film (1280×720, 16:9, H.264/AAC MP4 + SRT subtitles)
**Target Runtime:** ~60 minutes (10 chapters × ~6.0 minutes each)
**Narrator:** Smooth young male English voice (`en-US-AndrewNeural` or verified best neural voice), conversational, warm, curious, clear, documentary-meets-friendly-mentor tone.
**Target Word Count per Chapter:** **880 to 960 spoken words** (across **7 to 8 scenes** per chapter, ~110–135 words per scene; Scene 1 of each chapter is a short `title_card` intro of ~40–65 words so the chapter opens cleanly!).

---

## 1. Canonical Language: **SparkScript** (`.spark`)

Every chapter uses the exact same fictional-yet-realizable language syntax so the entire 1-hour film builds ONE cohesive project from scratch:

```spark
// Variables, types, collections
let name = "Nova"
let version = 1.0
let ready = true
let topics = ["lexing", "parsing", "agents"]
let config = { max_steps: 6, budget: 0.50 }

// Functions & control flow
fn greet(who) {
    if who == "" {
        return "Hello, stranger!"
    }
    return "Hello, " + who + "!"
}

for t in topics {
    print("Learning: " + t)
}

// Native AI Agent Primitives (Act III & IV)
tool search(query: string) -> string {
    return web_lookup(query)
}

tool run_code(snippet: string) -> string {
    return sandbox_exec(snippet)
}

agent Researcher {
    model: "fast",
    memory: episodic,
    tools: [search],
    max_steps: 5,
    budget: 0.25
}

agent Coder {
    model: "smart",
    memory: semantic,
    tools: [run_code],
    max_steps: 6,
    budget: 0.40
}

guard max_steps <= 6 and budget <= 1.00

let answer = run Researcher("Explain Pratt parsing in 3 lines")
let demo = team [Researcher, Coder] -> pipeline("Build a tiny lexer")
```

**Core SparkScript Keywords:**
`let`, `fn`, `return`, `if`, `else`, `while`, `for`, `in`, `true`, `false`, `null`, `print`, `and`, `or`, `not`, `tool`, `agent`, `team`, `run`, `guard`, `pipeline`, `parallel`

**Core SparkScript Opcodes (Chapter 5 VM):**
`OP_CONST`, `OP_LOAD`, `OP_STORE`, `OP_ADD`, `OP_SUB`, `OP_MUL`, `OP_DIV`, `OP_EQ`, `OP_LT`, `OP_JUMP`, `OP_JUMP_IF_FALSE`, `OP_CALL`, `OP_RETURN`, `OP_PRINT`, `OP_TOOL_CALL`, `OP_AGENT_RUN`, `OP_GUARD_CHECK`, `OP_HALT`

---

## 2. Mascots & Visual Identity

- **`sketch`**: Friendly hand-drawn coder character (round expressive head, minimal glasses, hoodie outline, holding pencil/pointer). Poses: `explain`, `think`, `celebrate`, `wave`, `point`, `warn`.
- **`nova`**: Cute hand-drawn AI agent bot (rounded square head, glowing teal eyes, bobbing antenna, little tool belt). Poses: `explain`, `think`, `celebrate`, `wave`, `point`, `warn`.

### Themes
- `"paper"` — warm cream drafting sketchbook (`#FBF6EC`) with subtle grid & ink (`#1E2430`)
- `"blueprint"` — deep architect blueprint navy (`#13294B`) with crisp cyan/white chalk grid (great for architecture, compilers, MCP, VM internals!)
- `"chalkboard"` — dark matte slate (`#1C2426`) with soft chalk pastel accents (great for deep-dives, bytecode, memory math, warnings!)
- `"sunset_paper"` — warm golden-ivory paper (`#FDF3E1`) with amber highlights (great for intros, breakthroughs, finale!)

### Colors
`ink`, `blue`, `amber`, `teal`, `coral`, `violet`, `green`, `gray`
Soft fills: `amber_soft`, `blue_soft`, `teal_soft`, `coral_soft`, `violet_soft`, `green_soft`, `cream`, `slate_soft`, `none`

### Safe Layout Coordinates (Normalized `0.0..1.0` for 1280×720)
- **Top margin:** `y >= 0.06` (top-right corner reserved for subtle chapter badge)
- **Banner zone:** `y = 0.09..0.18`
- **Main canvas:** `x = 0.05..0.95`, `y = 0.20..0.78`
- **Subtitle safe zone:** **NEVER place key content below `y = 0.80`!** Bottom `0.81..0.96` is reserved for crisp synced subtitles!
- Leave clean breathing room so nothing overlaps awkwardly. Keep labels concise (max ~3–6 words in boxes, max ~46 chars per code line, max 10 lines per code block, max 5–6 bullets per card).

---

## 3. Chapter Breakdown (10 Chapters × ~6 Minutes = ~60 Minutes)

| Ch | Title | Subtitle | Act | Mood | Focus |
|---|---|---|---|---|---|
| 01 | The Blank Page | Why Invent a Coding Language? | 1 | `curious` | Language intuition, compilers vs interpreters, why DSLs give AI agents deterministic guardrails, introducing SparkScript & full roadmap |
| 02 | The Lexer | Turning Raw Text into Tokens | 1 | `curious` | Source chars → tokens, scanning loop, single/double-char ops, identifiers/keywords, strings/numbers, comments, line/col errors |
| 03 | The Parser & AST | Finding Structure in Chaos | 2 | `focused` | Grammars & BNF, precedence traps, recursive descent, Pratt parsing (binding powers!), AST trees, caret syntax error messages |
| 04 | Bringing Code to Life | The Tree-Walking Interpreter | 2 | `focused` | Post-order AST evaluation, value representation, environments & lexical scope, closures, functions, call stack, `if`/`while`/`for`, live run |
| 05 | Speed & Bytecode | Building a Virtual Machine | 2 | `focused` | Why tree-walking slows down, stack vs register VMs, compiling AST to opcodes, constant pool, jump patching, fetch-decode-execute loop, GC & type hints |
| 06 | Meet the AI Agent | Beyond a Single Prompt | 3 | `futuristic` | Prompt vs workflow vs agent, 6 layers (perception/reasoning/planning/memory/tools/oversight), ReAct loop, structured outputs, first SparkScript agent |
| 07 | Hands and Eyes | Tool Calling, APIs & MCP | 3 | `futuristic` | Function/tool JSON schemas, strict validation, Model Context Protocol (MCP) standard, retries & error feedback, sandboxed execution |
| 08 | Remembering Everything | Working, Episodic & Semantic Memory | 3 | `futuristic` | Why context windows fill up, 3 memory tiers, embeddings & vector cosine intuition, chunking & hybrid RAG, memory compression & pruning |
| 09 | Teams of Agents | Orchestration & Native SparkScript | 4 | `inspiring` | Single vs multi-agent tradeoffs, Router/Chain/Orchestrator-Worker/Evaluator-Optimizer/Parallel patterns, compiling `agent`/`tool`/`team`/`guard` right into SparkScript |
| 10 | Trust & Launch | Guardrails, Evals & Grand Finale | 4 | `inspiring` | Failure modes (loops, injection, runaway cost), hard budgets & human checkpoints, eval suites & trace debugging, full end-to-end SparkScript multi-agent showcase, closing |

---

## 4. Narration Style Rules (CRITICAL FOR SMOOTH TTS & SUBTITLES)
- Write **pure spoken English** — NO markdown (`**`, `*`, `#`), NO code fences, NO bracketed stage directions (`[pause]`, `(chuckles)`), NO weird Unicode symbols that trip up TTS.
- Spell tricky symbols phonetically only when awkward in speech, otherwise write natural phrases (say "equals equals" instead of `==`, "plus" instead of `+`, "arrow" instead of `->`, "dot spark" instead of `.spark`, "A S T" or "abstract syntax tree", "M C P" or "Model Context Protocol", "R A G" or "rag").
- Keep sentences crisp, rhythmic, varied in length — warm, engaging, lucid, never dry textbook drone! Use vivid analogies (kitchen recipes, LEGO sorting, origami, orchestra conductors, detective notebooks).
- Every chapter should open naturally (connecting from the previous chapter) and end with a smooth forward bridge into the next chapter (except Chapter 10, which closes cinematically).
- **Word count check**: each chapter JSON MUST contain **880–960 spoken words** total across all scenes' `"narration"` strings!
