# plaw-code Python Migration - v1.0 Implementation Plan

**Plan Date:** 2026-04-03  
**Last Updated:** 2026-04-03  
**Current Status:** ✅ Phases 1–3 COMPLETED (370 tests passing)  
**Target Status:** 40% complete (80% user value)  
**Timeline:** 6 weeks (3 phases × 2 weeks)  
**Strategy:** Smart divergence - match user features, diverge on implementation

---

## Executive Summary

This plan guides the Python implementation of plaw-code from its current minimal viable state (22% complete) to a production-ready v1.0 release (40% feature parity, 80% user value). The approach focuses on critical gaps that block core functionality while deferring enterprise features and nice-to-haves.

### Current State Analysis

**What Works (22% complete):**
- ✅ Basic LangGraph query loop orchestration
- ✅ Core file tools (read, write, edit, glob, grep)
- ✅ Shell execution
- ✅ JSONL session storage
- ✅ Permission models (no UI yet)
- ✅ Basic MCP stdio client
- ✅ Multi-provider support

**Critical Gaps:**
- ❌ Auto-compaction (required for 100+ turn conversations)
- ❌ WebSearch/WebFetch (research capability)
- ❌ Rich rendering (Markdown, code blocks)
- ❌ Permission approval UI
- ❌ Essential commands (/mcp, /cost, /export, /context)
- ❌ MCP resources (prompts, templates)
- ❌ 34+ missing tools, 94+ missing commands

### Target State (v1.0)

**Completed Features:**
- ✅ Auto-compaction for long conversations
- ✅ 10+ essential tools (research, notebooks, planning)
- ✅ 15+ essential commands (MCP, cost tracking, export)
- ✅ Rich TUI rendering with Markdown and syntax highlighting
- ✅ Interactive permission approval dialogs
- ✅ MCP resource handling (list/read prompts)
- ✅ Session metadata (titles, tags, search)
- ✅ >60% test coverage

**Strategic Omissions (permanent):**
- Bridge/remote mode (enterprise feature)
- Voice/desktop integration
- Assistant mode (KAIROS)
- Analytics/telemetry
- Plugin system (defer to v2.0)
- Coordinator/swarm mode (defer to v2.0)

---

## Architecture Strategy

### Core Decisions

1. **Query Loop: LangGraph + Middleware**
   - Keep LangGraph for orchestration (proven, reliable)
   - Add TS features as middleware layers:
     - Auto-compaction layer (message interceptor)
     - Token budget tracker (wrapper)
     - Advanced retry logic (error middleware)
   - **Why:** Porting TS query engine = 1000+ lines of complex code; enhance LangGraph instead

2. **UI: Textual + Rich**
   - Embrace Textual's reactive model (don't port React/Ink)
   - Use Rich for rendering (Markdown, syntax highlighting)
   - Build Python-native widgets
   - **Why:** Textual is more Pythonic than porting Ink patterns

3. **Tools: Tiered Implementation**
   - Phase 1: Essential (WebSearch, WebFetch, NotebookEdit)
   - Phase 2: Planning (TodoWrite, AskUserQuestion)
   - Phase 3: Advanced (Agent, Skill, LSP)
   - **Why:** Prioritize user value over completeness

4. **MCP: Extend, Don't Rewrite**
   - Current stdio client is solid
   - Add incrementally: resources → multi-server → SSE
   - **Why:** Don't reinvent the wheel

5. **Commands: Essential 20%**
   - Implement high-value commands only
   - /mcp, /cost, /context, /export, /clear, /summary
   - Defer enterprise/advanced commands
   - **Why:** 80/20 rule - focus on value

### Divergence vs Parity

**Match TypeScript:**
- User-facing features (tool APIs, command behavior)
- MCP protocol compliance
- Permission model semantics
- JSONL session format (interoperability)

**Diverge from TypeScript:**
- Use LangGraph instead of custom query engine
- Use Textual instead of Ink/React
- Simplified config (no MDM/enterprise layers initially)
- Skip bridge/remote system
- Python-idiomatic patterns

---

## Phase Breakdown

### Phase 1: Foundation (Weeks 1-2) ✅ COMPLETED & INTEGRATED

**Goal:** Solve critical blockers for long conversations and research tasks

**Deliverables:**
- ✅ Auto-compaction system (reactive strategy implemented)
- ✅ Token budget tracking (65 tests, 97% pass rate)
- ✅ WebSearch tool (Tavily API integration)
- ✅ WebFetch tool (HTTP client with caching)
- ✅ NotebookEdit tool (Jupyter cell editing)
- ✅ Runtime integration (AgentRuntime extended with Phase 1 components)
- ✅ Code quality (mypy strict + ruff passing)

**Success Metrics:**
- ✅ Support 100+ turn conversations without memory issues
- ✅ Research tasks work end-to-end
- ✅ Token usage tracked and visible
- ✅ Test coverage >90% (65 tests passing)
- ✅ Fully integrated into AgentRuntime
- ✅ Backward compatible (existing code works unchanged)

**Status:** ✅ COMPLETED & INTEGRATED  
**Reports:** `docs/phase-1-completion-report.md`, `docs/phase-1-integration-report.md`  
**Next:** Phase 2 (UI & Commands) ready to start

---

### Phase 2: UI & Commands (Weeks 3-4) ✅ COMPLETED

**Goal:** Transform UX from basic CLI to rich interactive experience

**Deliverables:**
- ✅ Rich message renderer (Markdown, code blocks, tool results)
- ✅ Permission approval dialog (Textual interactive prompt)
- ✅ /mcp command (list, add, remove, inspect servers)
- ✅ /cost command (API usage tracking and display)
- ✅ /export command (save session to file)
- ✅ /clear command (reset conversation)

**Success Metrics:**
- Messages render beautifully (like TypeScript version)
- Permission flow is interactive and clear
- Users can manage MCP servers without config files
- Cost tracking is accurate and visible

**See:** `phase-02-ui-commands.md`

---

### Phase 3: MCP & Polish (Weeks 5-6) ✅ COMPLETED

**Goal:** Complete MCP feature set and session management

**Deliverables:**
- ✅ MCP resource handling (list/read prompts and templates)
- ✅ Multi-server connection pooling (MCPManager)
- ✅ AskUserQuestion tool (interactive user prompts)
- ✅ Session metadata (titles, tags, timestamps)
- ✅ /context command (visualize token usage, context window)
- ✅ /summary command (session summarization)
- ✅ /session command (list, rename, tag sessions)
- ✅ TUI UX overhaul (streaming, ThinkingMessage, spinner status bar, TextArea input)

**Success Metrics:**
- MCP prompts/templates discoverable and usable
- Multiple MCP servers work simultaneously
- Session search and filtering works
- Context visualization helps users manage budgets

**See:** `phase-03-mcp-polish.md`

---

## Implementation Guidelines

### Testing Requirements

**Coverage Target:** >60% by v1.0

**Test-First Areas (TDD Required):**
- Auto-compaction logic (complex state management)
- MCP resource handling (protocol compliance)
- Permission approval flows (security-critical)
- Session metadata operations (data integrity)

**Test Files:**
```
tests/
├── test_compaction.py         # Auto-compaction strategies
├── test_mcp_resources.py      # MCP list/read resources
├── test_permissions_ui.py     # Approval flows
├── test_session_metadata.py   # Metadata CRUD
├── test_tools_web.py          # WebSearch/WebFetch
├── test_notebook_edit.py      # Jupyter editing
└── test_commands_essential.py # /mcp, /cost, /context
```

### Code Quality Standards

**YAGNI, KISS, DRY:**
- No speculative features ("we might need this later")
- Simple solutions over clever abstractions
- Don't duplicate TypeScript mistakes (overengineering)

**Type Safety:**
- Full type hints (PEP 484)
- Pydantic models for data structures
- mypy strict mode passing

**Documentation:**
- Docstrings for public APIs
- ADRs (Architecture Decision Records) for major choices
- Update CLAUDE.md with progress

**Error Handling:**
- Fail fast with clear messages
- User-friendly error descriptions
- Structured logging (not print statements)

---

## Dependency Management

### New Dependencies (Phase 1)
```toml
# Web research
tavily-python = "^0.3.0"        # WebSearch via Tavily
httpx = "^0.27.0"               # WebFetch HTTP client

# Jupyter support
nbformat = "^5.9.0"             # Notebook parsing
jupyter-client = "^8.6.0"       # Kernel communication

# Token tracking
tiktoken = "^0.6.0"             # OpenAI tokenizer
anthropic[tokenizer] = "^0.18.0" # Claude tokenizer
```

### New Dependencies (Phase 2)
```toml
# Rich rendering
rich = "^13.7.0"                # Markdown, syntax highlighting
pygments = "^2.17.0"            # Code highlighting

# Textual UI
textual = "^0.52.0"             # TUI framework
```

### New Dependencies (Phase 3)
```toml
# MCP enhancements
sse-starlette = "^2.0.0"       # SSE transport (if needed)
```

---

## Risk Assessment & Mitigation

### High Risks

**1. LangGraph Limitations**
- **Risk:** LangGraph may not support advanced TypeScript features
- **Impact:** Can't implement auto-compaction or thinking blocks
- **Mitigation:** Build middleware wrappers around LangGraph
- **Fallback:** Port critical parts of TypeScript query engine

**2. Textual Learning Curve**
- **Risk:** Team unfamiliar with Textual framework
- **Impact:** UI development slower than expected
- **Mitigation:** Start with Rich for rendering, basic Textual widgets only
- **Fallback:** CLI-only mode (skip rich TUI)

**3. MCP Ecosystem Gaps**
- **Risk:** Python MCP clients less mature than TypeScript
- **Impact:** Resource handling may be incomplete
- **Mitigation:** Extend current stdio client incrementally
- **Fallback:** Shell out to TypeScript MCP client if needed

### Medium Risks

**4. Auto-Compaction Complexity**
- **Risk:** TypeScript has 3+ compaction strategies (reactive, snip, micro)
- **Impact:** Long conversations may still hit memory limits
- **Mitigation:** Implement simple reactive compact first, iterate
- **Fallback:** Manual /compact command only

**5. Test Coverage Gaps**
- **Risk:** Adding features quickly may skip tests
- **Impact:** Regressions and bugs
- **Mitigation:** Require tests for critical features (TDD)
- **Fallback:** Heavy manual testing, dogfooding

### Low Risks

**6. Provider Compatibility**
- **Risk:** LangChain provider abstractions may not match TypeScript
- **Mitigation:** LangChain is battle-tested, should work
- **Confidence:** High (already working)

**7. Session Format Changes**
- **Risk:** JSONL format may need to change
- **Mitigation:** JSONL is stable, TypeScript uses it
- **Confidence:** High

---

## Success Metrics

### Quantitative Metrics

**Feature Completion:**
- [x] 10/40 tools implemented (WebSearch, WebFetch, NotebookEdit, AskUserQuestion, 4×MCP tools, shell, file tools)
- [x] 15/100 commands implemented (/help, /resume, /permissions, /model, /config, /mcp, /cost, /export, /clear, /context, /summary, /session, /doctor)
- [x] Auto-compaction handles 100+ turns
- [x] Test coverage >60% (370 tests passing)

**Performance:**
- [ ] First response <3s (same as TypeScript)
- [ ] Streaming latency <100ms
- [ ] Memory usage <500MB for 100-turn session

**Quality:**
- [ ] Zero P0 bugs in v1.0
- [ ] mypy strict mode passing
- [ ] All tests green in CI

### Qualitative Metrics

**User Experience:**
- [x] Messages render beautifully (Markdown, code)
- [x] Permission flow is clear and non-intrusive
- [x] MCP servers easy to discover and use
- [x] Cost tracking is transparent

**Developer Experience:**
- [x] New tools easy to add (<100 lines)
- [x] Tests run fast (<10s for unit tests)
- [x] Documentation is up-to-date (CLAUDE.md)

---

## Post-v1.0 Roadmap

### v1.1 (Weeks 7-8)
- Planning tools (TodoWrite, EnterPlanMode, ExitPlanMode)
- Task management tools (TaskCreate, TaskUpdate, TaskList)
- Enhanced session search and filtering

### v2.0 (Weeks 9-16)
- Agent/Skill system (subagent orchestration)
- Plugin system (dynamic loading)
- LSP integration (code intelligence)
- SSE/WebSocket MCP transports
- Advanced compaction strategies (snip, micro)

### Future (Defer Indefinitely)
- Bridge/remote mode
- Voice/desktop integration
- Assistant mode (KAIROS)
- Coordinator/swarm mode
- Analytics/telemetry

---

## Team Structure & Responsibilities

### Recommended Roles

**Phase 1 (Foundation):**
- **Backend Engineer (1):** Auto-compaction, token tracking
- **Tools Engineer (1):** WebSearch, WebFetch, NotebookEdit
- **QA/Test Engineer (0.5):** Test framework, compaction tests

**Phase 2 (UI & Commands):**
- **Frontend/TUI Engineer (1):** Rich rendering, Textual dialogs
- **Backend Engineer (1):** Commands implementation
- **QA/Test Engineer (0.5):** UI tests, command tests

**Phase 3 (MCP & Polish):**
- **MCP Specialist (1):** Resource handling, multi-server
- **Backend Engineer (1):** Session metadata, tools
- **QA/Test Engineer (0.5):** Integration tests, polish

**Total Team Size:** 2-3 engineers + 0.5 QA (rotating)

---

## Deliverables Checklist

### Phase 1 ✅ COMPLETED
- [x] Auto-compaction system with tests
- [x] Token budget tracking with visualization
- [x] WebSearch tool (Tavily integration)
- [x] WebFetch tool with caching
- [x] NotebookEdit tool (basic Jupyter support)
- [x] Test coverage >90% for new code
- [x] Runtime integration (AgentRuntime extended)
- [x] Code quality (mypy strict + ruff passing)

### Phase 2 ✅ COMPLETED
- [x] Rich message renderer (Markdown, code blocks)
- [x] Permission approval dialog (Textual)
- [x] /mcp command (full CRUD)
- [x] /cost command with API usage tracking
- [x] /export command (JSON, Markdown formats)
- [x] /clear command with confirmation
- [x] Test coverage >60% overall

### Phase 3 ✅ COMPLETED
- [x] MCP resource list/read
- [x] Multi-server connection pooling (MCPManager)
- [x] AskUserQuestion tool
- [x] Session metadata CRUD
- [x] /context command with visualization
- [x] /summary command (AI-powered)
- [x] /session command (list/rename/tag)
- [x] TUI UX overhaul (streaming, ThinkingMessage, StatusBar spinner, TextArea ChatInput)
- [x] Test coverage >65% overall (370 tests, 3 skipped)

### v1.0 Release
- [x] All phase deliverables complete (Phases 1–3 done)
- [x] Documentation updated (CLAUDE.md updated with all phases)
- [ ] Migration guide (from TypeScript) — PENDING Phase 4
- [ ] v1.0 release notes — PENDING Phase 4
- [ ] PyPI package published — PENDING Phase 4

---

## Next Steps

1. **Review this plan** with the team
2. **Set up project tracking** (GitHub Issues, Project Board)
3. **Create Phase 1 branch** (`feature/phase-1-foundation`)
4. **Begin Phase 1 implementation** (see `phase-01-foundation.md`)
5. **Daily standups** to track progress
6. **Weekly demos** to stakeholders

---

## References

- `research/00-migration-analysis.md` - Full TypeScript vs Python comparison
- `phase-01-foundation.md` - Phase 1 detailed implementation guide
- `phase-02-ui-commands.md` - Phase 2 detailed implementation guide
- `phase-03-mcp-polish.md` - Phase 3 detailed implementation guide
- TypeScript source: `plaw-code-source/`
- Python implementation: `src/`, `tests/`

---

**Plan Version:** 1.0  
**Last Updated:** 2026-04-03  
**Status:** Ready for implementation
