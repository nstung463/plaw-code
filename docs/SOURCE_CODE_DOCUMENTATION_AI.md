# plaw-code AI System Documentation

## Table of Contents

1. [AI Architecture Overview](#ai-architecture-overview)
2. [Core Agent System](#core-agent-system)
3. [Conversation History Management](#conversation-history-management)
4. [Interface and Session Lifecycle](#interface-and-session-lifecycle)
5. [Model Client and API Communication](#model-client-and-api-communication)
6. [Turn Execution and Prompt Construction](#turn-execution-and-prompt-construction)
7. [Tool Use Mechanism](#tool-use-mechanism)
8. [Memories System](#memories-system)
9. [Speculative Execution and Fast Mode](#speculative-execution-and-fast-mode)
10. [System Prompt Engineering](#system-prompt-engineering)

---

## AI Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INPUT                                   │
│                    (Terminal / API / SDK)                            │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    REPL / PromptInput                                │
│              (Input capture, slash commands)                          │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    QUERY ENGINE (query.ts)                           │
│              (Main turn execution loop)                               │
└─────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
┌───────────────┐          ┌───────────────┐          ┌───────────────┐
│ System Prompt │          │   Messages    │          │  Tool Context │
│ Construction  │          │   History     │          │   (Tools)     │
│ systemPrompt │          │               │          │               │
└───────────────┘          └───────────────┘          └───────────────┘
        │                           │                           │
        └───────────────────────────┼───────────────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    API CLIENT (claude.ts)                            │
│              (Model selection, streaming, retries)                     │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    ANTHROPIC API                                     │
│              (claude-3-5-sonnet, opus, haiku)                        │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
            ┌───────────────┐              ┌───────────────┐
            │ Text Response │              │  Tool Calls   │
            └───────────────┘              └───────────────┘
                                                │
                                                ▼
                                    ┌───────────────────────┐
                                    │  Tool Orchestration   │
                                    │  (StreamingExecutor)  │
                                    └───────────────────────┘
                                                │
                                    ┌───────────┴───────────┐
                                    ▼                       ▼
                            ┌───────────────┐      ┌───────────────┐
                            │ Read Tools    │      │ Write Tools   │
                            │ (Parallel)   │      │ (Serial)      │
                            └───────────────┘      └───────────────┘
                                                │
                                                ▼
                                    ┌───────────────────────┐
                                    │   Tool Results →      │
                                    │   Next Turn Context   │
                                    └───────────────────────┘
```

---

## Core Agent System

### Overview

plaw-code's Agent System is a framework for spawning autonomous sub-agents with specialized prompts, tool permissions, and execution contexts.

### Directory Structure

```
src/tools/AgentTool/
├── loadAgentsDir.ts          # Agent loading and definition types
├── runAgent.ts               # Core agent execution engine
├── builtInAgents.ts          # Built-in agent registry
├── built-in/                 # Individual built-in agent implementations
│   ├── exploreAgent.ts       # Fast codebase exploration
│   ├── planAgent.ts          # Software architecture planning
│   ├── generalPurposeAgent.ts # Multi-step research tasks
│   ├── verificationAgent.ts  # Verify implementation correctness
│   ├── claudeCodeGuideAgent.ts # Help with plaw-code
│   └── statuslineSetup.ts    # Configure status line
├── AgentTool.tsx             # Main tool UI and entry point
├── forkSubagent.ts           # Fork subagent feature
├── resumeAgent.ts            # Agent resumption logic
├── agentToolUtils.ts         # Tool resolution and lifecycle
├── agentMemory.ts            # Persistent memory system
└── prompt.ts                 # Agent tool prompt generation
```

### Agent Type Hierarchy

```typescript
// Base type with common fields
type BaseAgentDefinition = {
  agentType: string           // Unique identifier
  whenToUse: string           // Description for agent selection
  tools?: string[]            // Allowed tools (wildcard '*' for all)
  disallowedTools?: string[]   // Explicitly denied tools
  skills?: string[]           // Skills to preload
  mcpServers?: AgentMcpServerSpec[]  // MCP server requirements
  hooks?: HooksSettings       // Session hooks
  color?: AgentColorName      // UI color
  model?: string              // Model override ('inherit', 'haiku', 'sonnet', 'opus')
  effort?: EffortValue        // Effort level hint
  permissionMode?: PermissionMode  // Permission restrictions
  maxTurns?: number           // Max turns before stopping
  background?: boolean        // Always run async
  initialPrompt?: string      // Prepended to first user turn
  memory?: AgentMemoryScope    // 'user', 'project', 'local'
  isolation?: 'worktree' | 'remote'  // Git worktree or remote CCR
  omitClaudeMd?: boolean      // Skip CLAUDE.md context
}

// Built-in agents (dynamic prompts)
type BuiltInAgentDefinition = BaseAgentDefinition & {
  source: 'built-in'
  getSystemPrompt: (params) => string  // Dynamic prompt generation
}

// Custom agents (from files/settings/plugins)
type CustomAgentDefinition = BaseAgentDefinition & {
  source: SettingSource
  getSystemPrompt: () => string
}
```

### Built-in Agents

| Agent | Purpose | Tools | Model | Special |
|-------|---------|-------|-------|---------|
| **Explore** | Fast codebase exploration | Read-only | `haiku` (external) | `omitClaudeMd: true`, READ-ONLY |
| **Plan** | Software architecture planning | Read-only | `inherit` | `omitClaudeMd: true`, READ-ONLY |
| **general-purpose** | Multi-step research tasks | `['*']` | (default) | Wildcard tools |
| **verification** | Verify implementation correctness | Read-only + temp | `inherit` | Background, adversarial testing |
| **plaw-code-guide** | Help with plaw-code/SDK/API | Limited set | `haiku` | Dynamic context |
| **statusline-setup** | Configure status line | `Read`, `Edit` | `sonnet` | Settings file modification |

### Agent Execution Flow

```
AgentTool.call()
    │
    ├─► Agent Selection (subagent_type or default)
    │
    ├─► MCP Server Requirements Check
    │
    ├─► Fork vs Normal Path
    │       │
    │       ├─► Fork: Inherits parent system prompt, uses buildForkedMessages()
    │       │
    │       └─► Normal: Builds agent's own system prompt
    │
    ├─► Async vs Sync Execution
    │       │
    │       ├─► Async: registerAsyncAgent → runAsyncAgentLifecycle
    │       │
    │       └─► Sync: registerAgentForeground → yields messages
    │
    └─► Main query loop: for await (message of query({...}))
```

### Custom Agents from Markdown

```yaml
---
name: my-agent
description: Use this agent for X task
tools: ['Read', 'Bash', 'Edit']
model: sonnet
effort: high
permissionMode: dontAsk
---

System prompt goes here...
```

---

## Conversation History Management

### Message Type System

| Type | Description |
|------|-------------|
| `UserMessage` | Human input with content, metadata (isMeta, isVirtual, isCompactSummary) |
| `AssistantMessage` | AI responses with content blocks, usage stats |
| `SystemMessage` | System notifications (api_error, stop_hook_summary, compact_boundary) |
| `ProgressMessage` | Ephemeral UI updates for tool execution |
| `AttachmentMessage` | Hook outputs and additional context attachments |

### Message Creation

```typescript
// User message
createUserMessage({
  content,           // string or ContentBlockParam[]
  isMeta,            // metadata message (not directly user input)
  isVirtual,         // display-only message
  isCompactSummary,   // summary from compaction
  toolUseResult,      // tool result attachment
  origin,             // provenance
})

// Assistant message
createAssistantMessage({
  content: ContentBlock[],
  usage: { inputTokens, outputTokens, cacheCreation, cacheRead }
})
```

### Session Storage

**Storage Location:**
```
~/.claude/projects/<sanitized-project-path>/<sessionId>.jsonl
```

**Format:** JSONL (JSON Lines) - one JSON object per line

**Write Flow:**
```
insertMessageChain() → appendEntry() → enqueueWrite() → drainWriteQueue()
```
- Entries buffered and batched (100ms intervals)
- Per-file write queues with chunking (max 100MB)

### Message Normalization

`normalizeMessagesForAPI()` handles:
1. **Reorder Attachments**: Bubbles attachments until hitting tool results
2. **Filter Virtual Messages**: Removes `isVirtual` messages
3. **Strip Error Content**: Removes problematic content blocks (PDFs, images)
4. **Merge Consecutive Messages**: Merges consecutive user/assistant messages
5. **Handle Special Cases**: `local_command` → user message, tool reference siblings

### Compaction System

**Trigger Types:**
- Manual: `/compact` command
- Auto: Token limit approaching

**Boundary Messages:**
- `SystemCompactBoundaryMessage` - Created at compaction point
- `SystemMicrocompactBoundaryMessage` - Smaller granular compaction

---

## Interface and Session Lifecycle

### Session Storage Location

```
~/.claude/projects/<sanitized-project-path>/<sessionId>.jsonl
```

**Subagent transcripts:**
```
~/.claude/projects/<project>/<sessionId>/subagents/agent-<agentId>.jsonl
```

### Session Creation Flow

1. **Session ID Generation**: `regenerateSessionId()` generates UUID
2. **Lazy Materialization**: File created on first user/assistant message
3. **Write Queue System**: Batched writes every 100ms

### CLI Resume Options

| Option | Behavior |
|--------|----------|
| `--continue` | Resumes most recent session, adopts its ID |
| `--resume <sessionId>` | Resumes specific session by ID |
| `--fork-session` | Creates NEW session, copies messages from source |

### Session State Machine

```typescript
type SessionState = 'idle' | 'running' | 'requires_action'
```

### Session Metadata

Cached in `Project` class:
- `currentSessionTitle`, `currentSessionTag`
- `currentSessionAgentName`, `currentSessionAgentColor`
- `currentSessionMode`, `currentSessionWorktree`

---

## Model Client and API Communication

### API Client Architecture

```
src/services/api/
├── claude.ts           # Main API client (queryModel, streaming)
├── client.ts           # Client factory (Anthropic, Bedrock, Vertex, Foundry)
├── withRetry.ts        # Retry logic with backoff
├── errors.ts           # Error classification
├── logging.ts          # API query/response logging
└── errors.ts           # Error handling
```

### Provider Support

| Provider | Environment Variable |
|----------|---------------------|
| First Party Anthropic | (default) |
| AWS Bedrock | `CLAUDE_CODE_USE_BEDROCK` |
| Vertex AI | `CLAUDE_CODE_USE_VERTEX` |
| Azure Foundry | `CLAUDE_CODE_USE_FOUNDRY` |

### Streaming Implementation

```typescript
for await (const part of stream) {
  switch (part.type) {
    case 'message_start':
      // Initialize partialMessage, track TTFT
      break
    case 'content_block_start':
      // Initialize content block
      break
    case 'content_block_delta':
      // Accumulate text/thinking/input_json deltas
      break
    case 'content_block_stop':
      // Yield completed assistant message
      break
    case 'message_delta':
      // Update usage, stop_reason, cost
      break
    case 'message_stop':
      // Stream complete
      break
  }
}
```

### Error Handling

```typescript
classifyAPIError(error) → 
  | 'aborted'
  | 'api_timeout'
  | 'rate_limit'
  | 'server_overload'    // 529 errors
  | 'prompt_too_long'
  | 'invalid_model'
  | 'auth_error'
  | 'connection_error'
```

### Retry Logic

| Parameter | Value |
|-----------|-------|
| `DEFAULT_MAX_RETRIES` | 10 |
| `BASE_DELAY_MS` | 500 |
| `MAX_DELAY_MS` | 32000 |
| `MAX_529_RETRIES` | 3 (for model fallback) |

### Model Defaults

| User Type | Default Model |
|-----------|--------------|
| Max subscribers | Opus 4.6 |
| Team Premium | Opus 4.6 |
| Pro/Enterprise/PAYG | Sonnet 4.6 |
| Haiku (fast queries) | Haiku 4.5 |

### Prompt Caching

```typescript
getCacheControl({ scope, querySource }) → {
  type: 'ephemeral',
  ttl?: '1h',         // 1-hour TTL for eligible users
  scope?: 'global'    // Global cache scope
}
```

---

## Turn Execution and Prompt Construction

### Main Query Loop (`src/query.ts`)

```typescript
async function* query(params: QueryParams) {
  const state = {
    messages: [],              // Conversation history
    toolUseContext: {},        // Tools + permissions
    turnCount: 0,
    autoCompactTracking: {},
  }
  
  while (true) {
    // 1. Pre-processing (compact, snip, collapse)
    // 2. API call: deps.callModel() streams responses
    // 3. Tool execution if model requested
    // 4. Continue or complete
  }
}
```

### System Prompt Priority

```typescript
buildEffectiveSystemPrompt()
    │
    ├─► Priority 0: Override system prompt (loop mode) - REPLACES
    ├─► Priority 1: Coordinator system prompt
    ├─► Priority 2: Agent system prompt (REPLACES or APPENDS in proactive)
    ├─► Priority 3: Custom system prompt (--system-prompt flag)
    └─► Priority 4: Default system prompt
```

### Context Assembly Per Turn

```typescript
// API call construction
deps.callModel({
  messages: prependUserContext(messagesForQuery, userContext),
  systemPrompt: fullSystemPrompt,
  thinkingConfig: toolUseContext.options.thinkingConfig,
  tools: toolUseContext.options.tools,
})

// messagesForQuery processing
1. applyToolResultBudget       // Per-message budget
2. snipCompactIfNeeded         // HISTORY_SNIP feature
3. microcompact                // Micro-compaction
4. applyCollapsesIfNeeded      // Context collapse
5. autocompact                 // Full auto-compaction
```

### Tool Result Accumulation

```typescript
// Tool results collected as UserMessages
toolResults.push(createUserMessage({
  content: [{ type: 'tool_result', content: resultText, tool_use_id }],
  toolUseResult: resultText,
  sourceToolAssistantUUID: assistantMessage.uuid,
}))

// Next turn's context
state = {
  messages: [...messagesForQuery, ...assistantMessages, ...toolResults],
  // ...
}
```

---

## Tool Use Mechanism

### Tool Type Hierarchy

```typescript
export type Tool<Input, Output, P> = {
  name: string
  inputSchema: Input              // Zod schema
  call(args, context, canUseTool, parentMessage, onProgress): Promise<ToolResult<Output>>
  description(input, options): Promise<string>
  isConcurrencySafe(input): boolean  // Can run in parallel?
  isReadOnly(input): boolean
  interruptBehavior?(): 'cancel' | 'block'
}
```

### Tool Execution Flow

```
runTools()
    │
    ├─► Partition by isConcurrencySafe
    │       │
    │       ├─► Concurrent-safe → runToolsConcurrently() (max 10 parallel)
    │       │
    │       └─► Non-concurrent → runToolsSerially()
    │
    └─► runToolUse() for each tool
            │
            ├─► Input Validation (Zod)
            ├─► Tool-specific validation
            ├─► Pre-tool hooks (PreToolUse)
            ├─► Permission check (allow/deny/ask)
            ├─► Tool execution (tool.call())
            ├─► Post-tool hooks (PostToolUse)
            └─► Result mapping to API format
```

### Concurrency Model

```
┌─────────────────────────────────────────────────────────┐
│                    runTools()                           │
│  Partition by isConcurrencySafe                        │
└─────────────────────────────────────────────────────────┘
                          │
        ┌─────────────────┴─────────────────┐
        ▼                                   ▼
┌───────────────────┐             ┌───────────────────────┐
│ Concurrent Batch  │             │ Serial Batch         │
│ (Read, Glob,      │             │ (Bash, Edit, Write)   │
│  Grep, etc.)      │             │                      │
│ Max: 10 parallel  │             │ One at a time         │
└───────────────────┘             └───────────────────────┘
```

### Streaming Tool Executor

```typescript
class StreamingToolExecutor {
  addTool(block: ToolUseBlock, assistantMessage: AssistantMessage): void
  *getCompletedResults(): Generator<MessageUpdate, void>
}

type ToolStatus = 'queued' | 'executing' | 'completed' | 'yielded'
```

### Available Tools

| Tool | Class | Purpose | Concurrency |
|------|-------|---------|-------------|
| Bash | `BashTool` | Execute shell commands | Serial |
| Read | `FileReadTool` | Read files | Parallel |
| Write | `FileWriteTool` | Write files | Serial |
| Edit | `FileEditTool` | Diff-based edits | Serial |
| Glob | `GlobTool` | Find files by pattern | Parallel |
| Grep | `GrepTool` | Search contents | Parallel |
| View | `ViewTool` | Syntax-highlighted view | Parallel |
| Agent | `AgentTool` | Spawn sub-agents | N/A |

---

## Memories System

### Memory Storage

**Directory Structure:**
```
~/.claude/projects/<project>/memory/
├── MEMORY.md              # Main index (max 200 lines, 25KB)
├── user_role.md           # User preferences
├── project_state.md       # Project-specific info
└── ...
```

### Four Memory Types

| Type | Purpose | What to Save |
|------|---------|-------------|
| **user** | User's role, goals, preferences | Role, responsibilities, working style |
| **feedback** | User corrections/confirmations | What to avoid/keep doing |
| **project** | Non-derivably project state | Deadlines, decisions, who's doing what |
| **reference** | External systems pointers | Linear, Slack, dashboards |

### Memory File Format

```markdown
---
name: {{memory name}}
description: {{one-line description}}
type: {{user, feedback, project, or reference}}
---

Memory content with **Why:** and **How to apply:** structure.
```

### Memory Creation Methods

**1. Main Agent Direct Write:**
- User asks to remember something
- User gives feedback/corrections
- Agent learns important context

**2. Background Extraction Agent:**
```typescript
// Runs at end of each query loop
runForkedAgent() // Perfect fork sharing prompt cache
  → Analyzes recent messages
  → Creates/updates memory files
  → Updates MEMORY.md index
```

### Memory Usage in Prompts

```typescript
// In system prompt
systemPromptSection('memory', () => loadMemoryPrompt())

// loadMemoryPrompt() returns:
// 1. Behavioral guidance for memory types
// 2. MEMORY.md content (truncated to 200 lines/25KB)
// 3. Search instructions
```

### Query-Time Recall

```typescript
findRelevantMemories()
    │
    ├─► scanMemoryFiles() → frontmatter (name, description, mtime)
    │
    └─► Sonnet side-query selects top 5 memories
            │
            └─► Surfaced as 'relevant_memories' attachment
```

---

## Speculative Execution and Fast Mode

### Speculation (Prompt-based Pre-execution)

**Location:** `src/services/PromptSuggestion/speculation.ts`

**How it works:**
1. **Suggestion Generation**: Forked agent predicts user intent
2. **Speculative Execution**: Pre-executes predicted response in background
3. **Overlay Filesystem**: `/tmp/speculation/<pid>/<id>` isolates modifications
4. **Completion Boundary**: Stops at `'complete'`, `'bash'`, `'edit'`, `'denied_tool'`

**Tool Restrictions During Speculation:**
- **Allowed**: Read, Glob, Grep, ToolSearch, LSP, TaskGet, TaskList
- **Read-only bash**: `ls`, `cat`, etc.
- **Blocked**: File edits (unless `mode === 'acceptEdits'`), state-modifying bash

**Acceptance Flow:**
```
User accepts suggestion
    │
    ▼
Overlay files copied back to main filesystem
Speculated messages injected into conversation
Time saved recorded in speculationSessionTimeSavedMs
```

### Fast Mode (API-level Enhancement)

**Location:** `src/utils/fastMode.ts`

**Characteristics:**
- Uses `opus[1m]` (Opus 4.6 with 1M context)
- Passed via `extra_usage_priority: 'fast'`
- Requires: Paid subscription + org enabled + extra usage billing

**Cooldown Handling:**
- 429 rate limit → 30-minute cooldown
- Falls back to normal speed during cooldown
- Auto-re-enables when cooldown expires

### Key Differences

| Aspect | Speculation | Fast Mode |
|--------|-------------|-----------|
| **Level** | Client-side prediction | API-level feature |
| **Mechanism** | Pre-executes predicted responses | Uses faster model tier |
| **Trigger** | User intent prediction | User preference + org settings |
| **Isolation** | Overlay filesystem | N/A |
| **Tool restrictions** | Limited to read-only | Full tools |

---

## System Prompt Engineering

### Prompt Construction (`src/utils/systemPrompt.ts`)

```typescript
buildEffectiveSystemPrompt()
    │
    ├─► Override (loop mode) - REPLACES everything
    ├─► Coordinator prompt (coordinator mode)
    ├─► Agent prompt (if mainThreadAgentDefinition)
    │       ├─► Proactive mode: APPENDS to default
    │       └─► Otherwise: REPLACES default
    ├─► Custom prompt (--system-prompt flag)
    ├─► Default prompt
    └─► appendSystemPrompt (always at end, unless override)
```

### Default System Prompt Sections (`src/constants/prompts.ts`)

**Static Sections (cacheable):**
1. **Introduction** (`getSimpleIntroSection`)
2. **System Section** (`getSimpleSystemSection`): Tools, permissions, hooks
3. **Doing Tasks** (`getSimpleDoingTasksSection`): Task handling, code style
4. **Actions Section** (`getActionsSection`): Careful execution guidelines
5. **Using Your Tools** (`getUsingYourToolsSection`): Tool-specific guidance
6. **Tone and Style** (`getSimpleToneAndStyleSection`): Conciseness, emoji rules

**Dynamic Sections (recomputed on /clear or /compact):**
- Session-specific guidance (skills, agent tool, explore agents)
- Memory prompt (from `memdir`)
- Environment info (CWD, git status, platform, OS)
- Language preferences
- Output style configuration
- MCP server instructions
- Scratchpad directory instructions

### Cache Boundary

```typescript
export const SYSTEM_PROMPT_DYNAMIC_BOUNDARY = '__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__'
```

Content **before** this marker can be cached globally; content **after** is user/session-specific.

### Agent-Specific Prompts

**Explore Agent:**
```typescript
getSystemPrompt: () => `You are a file search specialist...
=== CRITICAL: READ-ONLY MODE - NO FILE MODIFICATIONS ===`
```

**General Purpose Agent:**
```typescript
const SHARED_PREFIX = `You are an agent for plaw-code...`
const SHARED_GUIDELINES = `Your strengths:
- Searching for code, configurations, and patterns...
Guidelines:
- For file searches: search broadly...`
```

---

## Key Files Summary

| File | Purpose |
|------|---------|
| `src/query.ts` | Main turn execution loop |
| `src/utils/systemPrompt.ts` | System prompt construction |
| `src/constants/prompts.ts` | Default prompt content |
| `src/services/api/claude.ts` | API client and streaming |
| `src/services/tools/toolExecution.ts` | Tool execution core |
| `src/services/tools/toolOrchestration.ts` | Tool batching |
| `src/services/tools/StreamingToolExecutor.ts` | Streaming tool executor |
| `src/tools/AgentTool/AgentTool.tsx` | Agent tool entry |
| `src/tools/AgentTool/runAgent.ts` | Agent execution engine |
| `src/tools/AgentTool/loadAgentsDir.ts` | Agent loading |
| `src/utils/messages.ts` | Message types and creation |
| `src/utils/sessionStorage.ts` | Session persistence |
| `src/memdir/memdir.ts` | Memory system |
| `src/services/PromptSuggestion/speculation.ts` | Speculative execution |
| `src/utils/fastMode.ts` | Fast mode |

---

## Appendix: API Request Structure

```typescript
{
  model: 'claude-sonnet-4-6-20250514',
  messages: [
    { role: 'user', content: [...] },
    { role: 'assistant', content: [...] },
    { role: 'user', content: [{ type: 'tool_result', ... }] },
  ],
  system: [
    { type: 'text', text: '...' },
    { type: 'cache_control', index: 0 },
  ],
  tools: [...],
  betas: ['prompt-caching-2024-07-31'],
  metadata: { user_id, session_id, agent_id },
  max_tokens: 8192,
  thinking: { type: 'enabled', budget_tokens: 10000 },
  temperature: 1,
  stream: true,
}
```

---

## Appendix: Tool Result Format

```typescript
{
  type: 'user',
  message: {
    role: 'user',
    content: [{
      type: 'tool_result',
      content: '...tool output...',
      tool_use_id: 'toolu_xxx',
      is_error: false,
    }]
  },
  sourceToolAssistantUUID: 'msg_xxx',
  toolUseResult: '...',
}
```

---

*Documentation generated from plaw-code source code exploration - AI Systems*
