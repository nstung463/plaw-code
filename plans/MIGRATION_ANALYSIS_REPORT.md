# plaw-code TypeScript → Python Migration Analysis

**Report Date:** 2026-04-03  
**Analysis Scope:** Full codebase comparison between leaked TypeScript sources and Python implementation  
**TypeScript Source:** ~1,884 files, ~9,527 lines in core files  
**Python Target:** ~50 files, ~5,665 lines total

---

## Executive Summary

### Overall Migration Completion: **~22%**

The Python implementation represents a **minimal viable architecture** rather than a feature-complete port. The migration has successfully established core architectural patterns (query loop, tool registry, permissions, MCP client) but lacks the vast majority of TypeScript features, tools, commands, UI components, and enterprise capabilities.

### Critical Findings

1. **Architecture Divergence**: Python uses LangGraph/LangChain while TypeScript has a custom query engine - fundamentally different approaches
2. **Massive Feature Gap**: TS has 40+ tools, 100+ commands, advanced UI; Python has 6 tools, 6 commands, basic TUI
3. **Missing Enterprise Features**: No bridge/remote mode, no plugin system, no skills, no coordinator, no assistant mode
4. **Strong Foundation**: Core concepts (permissions, tools, MCP, history) are well-designed but minimally implemented
5. **No UI Parity**: TypeScript uses Ink (React for terminals) with complex components; Python has basic Textual stubs

---

## Detailed Subsystem Analysis

### 1. Core Query Loop & Engine

**Status:** 🟡 **Partial** (40%)  
**TypeScript Files:**
- `query.ts` (1,680 lines) - Complex state machine with auto-compaction, token budgets, retry logic
- `QueryEngine.ts` (1,180 lines) - Session management, snip/compact boundaries, message replay
- `main.tsx` (808 lines) - Entry point, CLI parsing, headless vs interactive routing

**Python Files:**
- `src/core/query_loop.py` (95 lines) - Simple LangGraph stream wrapper
- `src/core/query_engine.py` (63 lines) - Thin facade over AgentRuntime
- `src/core/agent_runtime.py` (~200 lines) - LangGraph integration
- `src/cli/main.py` - Typer-based CLI

**Gap Analysis:**

| Feature | TypeScript | Python | Status |
|---------|-----------|--------|--------|
| Multi-turn conversation | ✅ Generator-based state machine | ✅ LangGraph recursion | ✅ |
| Retry logic & fallback | ✅ Sophisticated error categorization | 🟡 Basic retry | 🟡 |
| Auto-compaction | ✅ Multiple strategies (reactive, snip, microcompact) | ❌ Missing | ❌ |
| Token budget tracking | ✅ Per-turn budget + continuation | ❌ Missing | ❌ |
| Streaming execution | ✅ StreamingToolExecutor | 🟡 Basic streaming | 🟡 |
| Thinking blocks | ✅ Extended thinking support | ❌ Missing | ❌ |
| Message replay/snip | ✅ History snip boundaries | ❌ Missing | ❌ |
| SDK integration | ✅ Headless SDK mode | ❌ Missing | ❌ |
| Task budgets | ✅ API task_budget parameter | ❌ Missing | ❌ |

**Critical Missing Pieces:**
- Auto-compaction system (vital for long conversations)
- Token budget management
- Advanced error recovery (prompt_too_long, max_output_tokens)
- SDK/headless integration
- Thinking protocol support
- History snipping for memory efficiency

**Fidelity:** 40% - Core loop exists but lacks sophistication

---

### 2. Tool System

**Status:** 🟡 **Partial** (15%)  
**TypeScript:** 40+ tools in `tools/` directory  
**Python:** 6 tools in `src/tools/`

**TypeScript Tools (40+):**
```
Core: Bash, PowerShell, FileRead, FileWrite, FileEdit, Glob, Grep, NotebookEdit
Advanced: Agent, Skill, Brief, WebSearch, WebFetch, LSP, ToolSearch
MCP: ListMcpResources, ReadMcpResource, MCPAuth
Planning: EnterPlanMode, ExitPlanMode, EnterWorktree, ExitWorktree, TodoWrite
Tasks: TaskCreate, TaskGet, TaskUpdate, TaskList, TaskStop, TaskOutput
Teams: TeamCreate, TeamDelete, SendMessage
Scheduling: ScheduleCron, RemoteTrigger, Sleep, Monitor
Other: AskUserQuestion, Config, SyntheticOutput, VerifyPlanExecution
```

**Python Tools (6):**
```
src/tools/shell_command.py    → BashTool equivalent
src/tools/file_read.py         → FileReadTool equivalent
src/tools/file_write.py        → FileWriteTool equivalent
src/tools/file_edit.py         → FileEditTool equivalent
src/tools/glob_search.py       → GlobTool equivalent
src/tools/grep_search.py       → GrepTool equivalent
```

**Gap Analysis:**

| Category | TS Count | Python Count | Coverage |
|----------|----------|--------------|----------|
| File operations | 4 | 4 | ✅ 100% |
| Search tools | 2 | 2 | ✅ 100% |
| Shell execution | 2 (Bash + PowerShell) | 1 | 🟡 50% |
| Web tools | 2 (Search + Fetch) | 0 | ❌ 0% |
| Agent/Skill tools | 2 | 0 | ❌ 0% |
| MCP tools | 3 | 0 | ❌ 0% |
| Planning tools | 6 | 0 | ❌ 0% |
| Task management | 6 | 0 | ❌ 0% |
| Team/Swarm tools | 3 | 0 | ❌ 0% |
| Advanced tools | 10+ | 0 | ❌ 0% |

**Critical Missing:**
- **WebSearch/WebFetch** - Essential for research tasks
- **Agent/Skill tools** - Subagent orchestration
- **Planning tools** - TodoWrite, plan mode, worktree
- **NotebookEdit** - Jupyter support
- **LSP** - Language Server Protocol integration
- **AskUserQuestion** - Interactive user prompts

**Fidelity:** 15% (6/40 tools, only basic file/shell operations)

---

### 3. Command System

**Status:** 🟡 **Partial** (5%)  
**TypeScript:** 100+ slash commands in `commands/` directory  
**Python:** 6 commands in `src/commands/`

**TypeScript Commands (100+):**
```
Core: help, init, resume, model, config, permissions, clear, exit
Session: session, resume, rename, share, summary, export, rewind
Tools: agent, skill, plugin, mcp, memory, hooks, files
Planning: plan, ultraplan, branch, tasks, brief
Collaboration: agents, teleport, team, peers, buddy, fork
Integration: chrome, desktop, mobile, voice, ide
Developer: doctor, version, status, context, diff, cost, usage
Enterprise: bridge, remote-setup, login, logout, privacy-settings
Advanced: thinkback, compact, fast, effort, advisor, sandbox-toggle
Meta: feedback, review, security-review, install-github-app
```

**Python Commands (6):**
```
src/commands/help.py          → /help
src/commands/doctor.py        → /doctor
src/commands/resume.py        → /resume
src/commands/permissions.py   → /permissions
src/commands/model.py         → /model
src/commands/config.py        → /config
```

**Gap Analysis:**

| Category | TS Commands | Python Commands | Coverage |
|----------|-------------|-----------------|----------|
| Core meta | ~10 | 4 | 🟡 40% |
| Session management | ~8 | 1 | ❌ 12% |
| Configuration | ~6 | 3 | 🟡 50% |
| Tools/plugins | ~10 | 0 | ❌ 0% |
| Planning/tasks | ~8 | 0 | ❌ 0% |
| Collaboration | ~8 | 0 | ❌ 0% |
| Integration | ~10 | 0 | ❌ 0% |
| Developer tools | ~15 | 1 | ❌ 7% |
| Enterprise | ~10 | 0 | ❌ 0% |
| Advanced | ~20 | 0 | ❌ 0% |

**Critical Missing:**
- **Session commands** - /rename, /share, /export, /summary
- **/mcp** - MCP server management
- **/agent, /skill** - Subagent/skill configuration
- **/plan, /tasks** - Planning and task orchestration
- **/cost, /usage** - API cost tracking
- **/context, /diff** - Context visualization
- **/bridge, /teleport** - Remote/enterprise features
- **/compact** - Manual history compaction

**Fidelity:** 5% (6/100+ commands)

---

### 4. UI/TUI System

**Status:** ❌ **Missing** (5%)  
**TypeScript:** Ink (React for terminals), 50+ components  
**Python:** Basic Textual stubs

**TypeScript UI Structure:**
```
screens/           → Full-screen views (REPL, settings, dialogs)
components/        → 80+ React components
  - REPL.tsx (main interface)
  - TextInput.tsx (command input)
  - MessageList.tsx (conversation view)
  - ToolResultMessage.tsx (tool execution display)
  - CompactSummary.tsx (history compaction UI)
  - CoordinatorAgentStatus.tsx (swarm visualization)
  - ContextVisualization.tsx (token usage graphs)
  - AutoUpdater.tsx (update flow)
  - BridgeDialog.tsx (remote connection)
  - 70+ more...
ink/              → Terminal primitives (Box, Text, input handling)
```

**Python TUI Structure:**
```
src/tui/
  tui_app.py         → Basic Textual app (250 lines)
  tui_commands.py    → Stub command handlers (100 lines)
  tui_input_processor.py → Basic input (80 lines)
  widgets/           → Empty directory
  themes/            → Basic theme stubs
```

**Gap Analysis:**

| Feature | TypeScript | Python | Status |
|---------|-----------|--------|--------|
| Main interface | ✅ Rich REPL with React | 🟡 Basic Textual app | 🟡 |
| Message rendering | ✅ Formatted, collapsible | ❌ Placeholder | ❌ |
| Tool result display | ✅ Rich formatting, expandable | ❌ Missing | ❌ |
| Interactive dialogs | ✅ 20+ dialogs | ❌ Missing | ❌ |
| Progress indicators | ✅ Real-time updates | ❌ Missing | ❌ |
| Context visualization | ✅ Token graphs, budget | ❌ Missing | ❌ |
| Status bar | ✅ Model, mode, permissions | ❌ Missing | ❌ |
| Keyboard shortcuts | ✅ Extensive bindings | ❌ Missing | ❌ |
| Themes | ✅ Dark/light + custom | 🟡 Stub only | ❌ |
| Auto-updater UI | ✅ Update flow | ❌ Missing | ❌ |

**Critical Missing:**
- Rich message rendering (Markdown, code blocks, tool results)
- Interactive dialogs (permissions, config, MCP setup)
- Real-time progress and streaming indicators
- Context budget visualization
- Agent swarm status displays
- Keyboard shortcut system
- Theme system implementation

**Fidelity:** 5% - Basic Textual stub vs full Ink React UI

---

### 5. MCP (Model Context Protocol) System

**Status:** 🟡 **Partial** (30%)  
**TypeScript Files:**
- `services/mcp/client.ts` - Full MCP client with connection pooling
- `services/mcp/config.ts` - Multi-source config (global, project, enterprise)
- `services/mcp/types.ts` - Comprehensive type definitions
- `plugins/` - Plugin system overlaps with MCP

**Python Files:**
- `src/mcp/client.py` - Basic stdio MCP client (200 lines)
- `src/mcp/config.py` - Simple config loader (100 lines)
- `src/mcp/tool_bridge.py` - MCP tool wrapper (50 lines)

**Gap Analysis:**

| Feature | TypeScript | Python | Status |
|---------|-----------|--------|--------|
| Stdio transport | ✅ Full implementation | ✅ Basic implementation | 🟡 |
| SSE transport | ✅ Server-sent events | ❌ Missing | ❌ |
| WebSocket transport | ✅ Supported | ❌ Missing | ❌ |
| Connection pooling | ✅ Multi-server management | ❌ Single server | ❌ |
| Config sources | ✅ Global + project + enterprise | 🟡 Basic file loading | 🟡 |
| Resource handling | ✅ List + read resources | ❌ Missing | ❌ |
| Tool bridging | ✅ Full integration | 🟡 Basic wrapper | 🟡 |
| Authentication | ✅ OAuth + API key | ❌ Missing | ❌ |
| Error recovery | ✅ Retry + fallback | 🟡 Basic | 🟡 |
| Hot reload | ✅ Reload servers at runtime | ❌ Missing | ❌ |

**Critical Missing:**
- Multiple transport types (SSE, WebSocket)
- Multi-server connection pooling
- MCP resource handling (prompts, templates)
- OAuth/authentication flows
- Enterprise MCP config merging
- Hot reload capabilities
- `/mcp` command interface

**Fidelity:** 30% - Core stdio client works but lacks features

---

### 6. Permission System

**Status:** 🟡 **Partial** (50%)  
**TypeScript Files:**
- `utils/permissions/` - Extensive permission framework
- `PERMISSION_MODES` - Manual, auto, bypass modes

**Python Files:**
- `src/permissions/models.py` - Core permission models
- `src/permissions/adapter.py` - Approval adapters
- `src/permissions/policy.py` - Permission policies
- `src/permissions/rule_parser.py` - Rule parsing

**Gap Analysis:**

| Feature | TypeScript | Python | Status |
|---------|-----------|--------|--------|
| Permission modes | ✅ Manual/auto/bypass | ✅ Implemented | ✅ |
| Rule-based policies | ✅ Filesystem, network, etc | 🟡 Basic structure | 🟡 |
| Approval adapters | ✅ Interactive prompts | 🟡 NoOp adapter only | 🟡 |
| Persistence | ✅ Config storage | 🟡 JSON storage | ✅ |
| Sandbox mode | ✅ Restricted filesystem | ❌ Missing | ❌ |
| Auto-mode gates | ✅ Feature-gated access | ❌ Missing | ❌ |
| Permission UI | ✅ Interactive dialogs | ❌ Missing | ❌ |

**Critical Missing:**
- Interactive approval prompts (UI integration)
- Sandbox/restricted mode
- Auto-mode eligibility gates
- Advanced rule matching (glob patterns, network)

**Fidelity:** 50% - Models exist but need UI and advanced features

---

### 7. Session & History Management

**Status:** 🟡 **Partial** (40%)  
**TypeScript Files:**
- `history.ts` - Session storage with JSONL
- `assistant/sessionHistory.ts` - Assistant mode history
- `utils/sessionStorage.ts` - Session CRUD operations

**Python Files:**
- `src/session/history_store.py` - JSONL-based storage (40 lines)

**Gap Analysis:**

| Feature | TypeScript | Python | Status |
|---------|-----------|--------|--------|
| JSONL storage | ✅ Per-session files | ✅ Implemented | ✅ |
| Session metadata | ✅ Title, tags, timestamp | ❌ Missing | ❌ |
| Session search | ✅ By title, tags, date | ❌ Missing | ❌ |
| Session resume | ✅ Full context restore | 🟡 Basic load | 🟡 |
| Content replacement | ✅ Snip boundaries | ❌ Missing | ❌ |
| Backfill/migration | ✅ Session upgrades | ❌ Missing | ❌ |
| Teleport (shared sessions) | ✅ Remote sessions | ❌ Missing | ❌ |

**Critical Missing:**
- Session metadata (titles, tags, timestamps)
- Search/filter capabilities
- Teleport/remote session sharing
- Session migration/backfill

**Fidelity:** 40% - Basic JSONL works but lacks metadata

---

### 8. Bridge & Remote System

**Status:** ❌ **Missing** (0%)  
**TypeScript:** Entire `bridge/` directory (32 files, ~500KB)

**Features in TypeScript:**
- Remote control server (daemon mode)
- JWT authentication
- WebSocket + SSE transports
- Session teleportation (share across machines)
- Bridge UI and status
- Trusted device management
- Capacity wake (resource management)
- Remote session runner

**Python:** None implemented

**Fidelity:** 0% - Enterprise/remote features not started

---

### 9. Plugin & Skill System

**Status:** ❌ **Missing** (0%)  
**TypeScript Files:**
- `plugins/bundled/` - Bundled plugins
- `skills/bundled/` - Bundled skills
- `skills/loadSkillsDir.ts` - Dynamic skill loading (1,000+ lines)
- `utils/plugins/` - Plugin management utilities

**Features:**
- Dynamic plugin loading from directories
- Versioned plugin cache
- Skill discovery and indexing
- MCP-based skills
- Skill search integration
- Plugin CLI commands (`/plugin install`, etc.)

**Python:** None

**Fidelity:** 0% - No plugin or skill system

---

### 10. Coordinator & Agent Swarms

**Status:** ❌ **Missing** (0%)  
**TypeScript Files:**
- `coordinator/coordinatorMode.ts` - Multi-agent orchestration
- `tools/AgentTool/` - Subagent spawning
- `tools/TeamCreateTool/`, `TeamDeleteTool/` - Team management
- `tools/SendMessageTool/` - Inter-agent messaging

**Features:**
- Coordinator mode (orchestrate multiple agents)
- Agent swarms (parallel execution)
- Team creation and management
- Inter-agent communication
- Agent color management (UI)
- Teammate context and prompts

**Python:** Basic `src/agents/` stubs only

**Fidelity:** 0% - Swarm features not implemented

---

### 11. Provider System

**Status:** 🟡 **Partial** (60%)  
**TypeScript:** Multiple provider implementations  
**Python Files:**
- `src/providers/provider.py` - Provider factory (200 lines)
- `src/providers/base.py` - Base provider interface

**Gap Analysis:**

| Feature | TypeScript | Python | Status |
|---------|-----------|--------|--------|
| Anthropic provider | ✅ Full implementation | ✅ Basic via LangChain | ✅ |
| OpenAI provider | ✅ Full implementation | ✅ Via LangChain | ✅ |
| Gemini provider | ✅ Supported | ✅ Via LangChain | ✅ |
| Ollama provider | ✅ Supported | ✅ Via LangChain | ✅ |
| Azure provider | ✅ Supported | 🟡 Via LangChain | 🟡 |
| Bedrock provider | ✅ AWS Bedrock | ❌ Missing | ❌ |
| Custom endpoints | ✅ Configurable | 🟡 Limited | 🟡 |
| Model aliases | ✅ Pro, Opus, etc | ❌ Missing | ❌ |
| Model deprecation | ✅ Warning system | ❌ Missing | ❌ |

**Fidelity:** 60% - LangChain providers cover basics but lack customization

---

### 12. Configuration System

**Status:** 🟡 **Partial** (30%)  
**TypeScript:** Sophisticated multi-layer config  
**Python:** Basic config only

**TypeScript Features:**
- Global config (`~/.claude/config.json`)
- Project config (`.clauderc`, `CLAUDE.md`)
- Environment variables
- MDM/enterprise settings
- Remote managed settings
- Setting sources (`--setting-sources` flag)
- Config migrations
- Keychain integration (macOS)

**Python:** Simple config loading

**Fidelity:** 30% - Basic config works but lacks layers

---

### 13. State Management

**Status:** 🟡 **Partial** (20%)  
**TypeScript Files:**
- `state/AppStateStore.ts` - Reactive store (~100+ fields)
- `bootstrap/state.ts` - Global bootstrap state
- `state/onChangeAppState.ts` - State change listeners

**Python:** No central state system

**Gap:** TypeScript has comprehensive reactive state management; Python relies on object attributes

**Fidelity:** 20% - Basic app state exists but no reactive system

---

### 14. Advanced Features

**Status:** ❌ **Missing** (0%)

Missing features:
- **Assistant Mode** (KAIROS) - Background assistant
- **Voice Mode** - Speech interaction
- **Vim Mode** - Vim keybindings
- **Plan Mode** - Planning and execution phases
- **Context Visualization** - Token usage graphs
- **Cost Tracking** - API usage and cost calculation
- **Fast Mode** - Optimized for speed
- **Effort Settings** - Control thoroughness
- **Thinking Mode** - Extended thinking blocks
- **Proactive Mode** - Agent-initiated actions
- **Buddy System** - Companion character (Gravy)
- **Analytics** - GrowthBook, telemetry
- **Auto-updater** - Self-update mechanism
- **Desktop Integration** - Handoff to desktop app
- **Chrome Integration** - Browser extension
- **GitHub App** - Direct GitHub integration
- **Slack App** - Slack integration

---

## Overall Completion Breakdown

Using the weighted calculation from the requirements:

| Subsystem | Weight | TS Lines | Python Lines | Feature % | Weighted % |
|-----------|--------|----------|--------------|-----------|------------|
| Core Loop & Engine | 30% | ~3,000 | ~350 | 40% | 12% |
| Tools | 20% | ~8,000 | ~800 | 15% | 3% |
| Commands | 15% | ~5,000 | ~500 | 5% | 0.75% |
| UI/TUI | 15% | ~15,000 | ~400 | 5% | 0.75% |
| MCP/Bridge | 10% | ~3,000 | ~350 | 30% | 3% |
| Session/State | 5% | ~1,500 | ~250 | 40% | 2% |
| Permissions | 5% | ~2,000 | ~400 | 50% | 2.5% |
| **TOTAL** | **100%** | ~37,500 | ~3,050 | - | **~24%** |

**Adjusted for quality/completeness:** **~22% complete**

---

## Priority Roadmap

### 🔴 Critical (Blocks Core Functionality)

1. **Auto-compaction system** - Required for long conversations
   - Implement reactive compact
   - Add snip boundaries
   - Token budget tracking

2. **Essential tools** - WebSearch, WebFetch, NotebookEdit
   - WebSearch via Tavily/Brave/Google
   - WebFetch for URL content
   - Jupyter notebook editing

3. **Message rendering** - Rich TUI output
   - Markdown formatting
   - Code block syntax highlighting
   - Tool result formatting

4. **Essential commands** - /mcp, /cost, /context
   - MCP server management UI
   - Cost/usage tracking
   - Context visualization

### 🟡 Important (Feature Parity)

5. **MCP enhancements**
   - Resource handling (prompts, templates)
   - Multi-server pooling
   - SSE/WebSocket transports

6. **Session management**
   - Session metadata (titles, tags)
   - Search and filter
   - Export functionality

7. **Planning tools**
   - TodoWrite tool
   - Plan mode (planning → execution phases)
   - Task management tools

8. **Interactive UI**
   - Permission approval dialogs
   - Configuration UI
   - Progress indicators

9. **Agent/Skill system**
   - Agent tool (subagent spawning)
   - Skill discovery and loading
   - Skill search integration

### 🟢 Nice-to-Have (Polish & Advanced)

10. **Advanced query features**
    - Thinking block support
    - Streaming tool execution
    - Task budgets (API parameter)

11. **Provider enhancements**
    - Model aliases (pro, opus, etc.)
    - Model deprecation warnings
    - Custom endpoint configuration

12. **Configuration layers**
    - Multi-source config merging
    - Environment variable integration
    - Config migrations

13. **Enterprise features**
    - Bridge/remote mode
    - Teleport (session sharing)
    - Enterprise settings

14. **Advanced features**
    - Plugin system
    - Coordinator/swarm mode
    - Voice/vim/assistant modes

---

## Architectural Recommendations

### 1. Core Loop: Stick with LangGraph or Port TS Query Engine?

**Current:** Python uses LangGraph for orchestration  
**TypeScript:** Custom generator-based state machine

**Recommendation:** **Hybrid approach**

- **Keep LangGraph** for basic orchestration (it works and is well-tested)
- **Add TS features** as middleware:
  - Auto-compaction layer (intercept messages)
  - Token budget tracking (wrapper around LangGraph)
  - Advanced retry logic (error handling middleware)

**Why:** Porting the entire TS query engine is 1000+ lines of complex logic. LangGraph provides reliability; enhance it rather than replace it.

### 2. UI: Textual vs Ink Port?

**Current:** Basic Textual stubs  
**TypeScript:** Full Ink (React) implementation

**Recommendation:** **Invest in Textual**

- Textual is Python-native and has strong momentum
- Rich (by same author) provides excellent rendering
- Don't port React/Ink patterns - embrace Textual's reactive model
- Focus on:
  - Rich message rendering with `rich.Markdown`
  - Interactive prompts with `textual.widgets`
  - Real-time updates with Textual's reactive system

**Why:** Porting Ink concepts won't work well. Textual is more Pythonic and already has the primitives needed.

### 3. Tools: One-by-one Port or Bulk Implementation?

**Recommendation:** **Tiered implementation**

**Phase 1 (Critical):**
- WebSearch, WebFetch (research capability)
- NotebookEdit (Jupyter support)
- AskUserQuestion (interactivity)

**Phase 2 (Planning):**
- TodoWrite (planning support)
- EnterPlanMode, ExitPlanMode

**Phase 3 (Advanced):**
- Agent, Skill tools
- LSP (code intelligence)
- Task management tools

**Why:** Prioritize user-facing value over completeness.

### 4. MCP: Extend Current vs Rewrite?

**Recommendation:** **Extend current implementation**

- Current stdio client is solid foundation
- Add features incrementally:
  1. Resource handling (list/read)
  2. Multi-server pooling
  3. SSE transport
  4. Authentication flows

**Why:** Don't reinvent the wheel - MCP spec is stable.

### 5. Permissions: UI Integration Strategy?

**Recommendation:** **Implement interactive approval first**

- Current models are good
- Priority: Build Textual approval dialog
- Then: Add sandbox mode
- Later: Auto-mode gates

**Why:** Without interactive approval, permission system is incomplete.

### 6. Commands: Essential vs Full Parity?

**Recommendation:** **Focus on essential 20%**

**Must-have commands:**
- `/mcp` - Server management
- `/cost` - Usage tracking
- `/context` - Context visualization
- `/export` - Save conversations
- `/clear` - Reset session
- `/summary` - Summarize session

**Defer:**
- Enterprise commands (bridge, teleport)
- Advanced modes (voice, vim, assistant)
- Analytics commands

**Why:** 80/20 rule - 20% of commands provide 80% of value.

### 7. State Management: Add Reactive Store?

**Recommendation:** **Not yet - wait for UI maturity**

- TypeScript needs reactive store for Ink/React
- Textual has its own reactive system
- Don't add unnecessary complexity

**When to add:** If headless SDK mode is needed (like TS)

### 8. Testing Strategy?

**Current:** 18 test files, basic coverage

**Recommendation:** **Test-drive new features**

- Add tests BEFORE implementing critical features
- Priority test areas:
  1. Auto-compaction logic
  2. MCP resource handling
  3. Permission approval flows
  4. Session metadata operations

**Why:** Compaction and permissions are complex - TDD will save time.

---

## Decision Points

### A. Should Python match TypeScript exactly or diverge?

**Recommendation:** **Diverge intelligently**

**Match TS:**
- Core user-facing features (tools, commands)
- MCP protocol implementation
- Permission model
- Session storage format (JSONL interop)

**Diverge:**
- Use LangGraph instead of custom query engine
- Use Textual instead of Ink
- Simplify config system (no MDM/enterprise initially)
- Skip bridge/remote (not needed without Desktop app)

### B. What features are truly essential for v1.0?

**MVP Feature Set (v1.0):**
1. ✅ Core query loop (done)
2. ✅ Basic tools: file ops, shell, search (done)
3. 🔄 Auto-compaction (in progress conceptually)
4. ❌ WebSearch/WebFetch (missing)
5. 🟡 Rich message rendering (partial)
6. ✅ Basic commands (done)
7. 🟡 Permission system (needs UI)
8. 🟡 MCP client (needs resources)
9. ✅ Session history (done)
10. ❌ Essential commands: /mcp, /cost, /export

**Target:** 10/10 features for v1.0

### C. What can be permanently skipped?

**Safe to skip permanently:**
- Assistant mode (KAIROS) - background agent
- Voice mode - speech interaction
- Desktop integration - requires separate app
- Bridge/remote - enterprise feature
- Buddy system (Gravy) - novelty
- Analytics/telemetry - not core
- Auto-updater - use package manager
- Vim mode - niche

**Total skippable:** ~30% of TS features

---

## Implementation Priorities (Next 6 Weeks)

### Week 1-2: Foundation Completion
- [ ] Implement auto-compaction (reactive compact)
- [ ] Add token budget tracking
- [ ] Implement WebSearch tool (Tavily or Brave API)
- [ ] Implement WebFetch tool
- [ ] Add NotebookEdit tool (basic Jupyter support)

### Week 3-4: UI & Commands
- [ ] Build rich message renderer (Markdown, code blocks)
- [ ] Implement permission approval dialog (Textual)
- [ ] Add /mcp command (list, add, remove servers)
- [ ] Add /cost command (track API usage)
- [ ] Add /export command (save session)
- [ ] Add /clear command (reset history)

### Week 5-6: MCP & Polish
- [ ] Implement MCP resource handling (list/read)
- [ ] Add MCP multi-server pooling
- [ ] Implement AskUserQuestion tool
- [ ] Add session metadata (titles, tags)
- [ ] Implement /context command (visualize usage)
- [ ] Add /summary command (session summary)

**Outcome:** v1.0 ready for release (~40% complete)

---

## Risk Assessment

### High Risks

1. **LangGraph limitations** - May not support advanced TS features
   - Mitigation: Build middleware/wrappers
   - Fallback: Port critical parts of TS query engine

2. **Textual learning curve** - Team may not be familiar
   - Mitigation: Focus on Rich for rendering, basic Textual widgets
   - Fallback: CLI-only mode (skip TUI)

3. **MCP ecosystem gaps** - Python MCP clients less mature
   - Mitigation: Use current stdio client, extend as needed
   - Fallback: Vendor TypeScript MCP client via bridge

### Medium Risks

4. **Auto-compaction complexity** - TS has 3+ strategies
   - Mitigation: Implement simple reactive compact first
   - Fallback: Manual compaction only

5. **Test coverage gaps** - May introduce regressions
   - Mitigation: Test-drive critical features
   - Fallback: Heavy manual testing

### Low Risks

6. **Provider compatibility** - LangChain abstracts well
7. **Session format** - JSONL is stable

---

## Success Metrics

**v1.0 Readiness:**
- [ ] 10 core tools implemented
- [ ] 15 essential commands implemented
- [ ] Auto-compaction working for 100+ turn conversations
- [ ] Rich TUI rendering (Markdown, code blocks)
- [ ] Interactive permission approvals
- [ ] MCP resource support (prompts, templates)
- [ ] Session metadata and search
- [ ] Test coverage >60%

**Feature Parity Target:** 40-50% (realistic for v1.0)

**User Value Target:** 80% (focus on high-value features)

---

## Conclusion

The Python migration has established a **solid architectural foundation** but needs **significant feature development** to reach parity. The current 22% completion reflects minimal viable implementations across subsystems.

**Key Takeaways:**

1. **Core is sound** - Query loop, tools, permissions, MCP basics work
2. **Features are missing** - 34/40 tools, 94/100 commands, advanced UI
3. **Architecture differs** - LangGraph vs custom, Textual vs Ink
4. **Smart divergence wins** - Don't port React patterns to Python
5. **Focus on value** - 20% of TS features provide 80% of user value

**Next Steps:**
1. Implement auto-compaction (critical for usability)
2. Add essential tools (WebSearch, WebFetch, NotebookEdit)
3. Build rich TUI rendering
4. Implement key commands (/mcp, /cost, /export)
5. Complete permission UI integration

**Timeline Estimate:**
- v1.0 (40% parity, 80% value): 6 weeks
- v2.0 (60% parity, 95% value): 12 weeks
- Full parity (90%+): 24+ weeks (not recommended - diminishing returns)

---

**Report Generated:** 2026-04-03  
**Analysis Scope:** Complete codebase mapping  
**Confidence Level:** High (based on comprehensive source review)
