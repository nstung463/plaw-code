# plaw-code Source Code Documentation

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Entry Point & Startup Flow](#entry-point--startup-flow)
3. [State Management System](#state-management-system)
4. [Command System](#command-system)
5. [REPL System](#repl-system)
6. [Query Engine](#query-engine)
7. [MCP (Model Context Protocol) System](#mcp-model-context-protocol-system)
8. [Plugin System](#plugin-system)
9. [Configuration System](#configuration-system)
10. [Key Files Summary](#key-files-summary)
11. [Data Flow Summary](#data-flow-summary)

---

## Architecture Overview

plaw-code is an AI-powered coding CLI assistant built with TypeScript/React using the **Ink** library (React for terminals). It's a complex application with ~100+ internal commands, a plugin system, MCP (Model Context Protocol) integration, and extensive configuration management.

```
┌─────────────────────────────────────────────────────────────────────┐
│                         main.tsx                                     │
│                    (Entry Point / CLI)                               │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     init() / preAction                              │
│              (Bootstrap: config, env, telemetry)                     │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
        ┌───────────────────────┐    ┌────────────────────────┐
        │   HEADLESS (-p)       │    │   INTERACTIVE (REPL)   │
        │   runHeadless()       │    │   launchRepl()         │
        │   (print.ts)          │    │   (REPL.tsx)           │
        └───────────────────────┘    └────────────────────────┘
                                              │
                          ┌───────────────────┼───────────────────┐
                          ▼                   ▼                   ▼
                    ┌──────────┐      ┌──────────────┐     ┌───────────┐
                    │ Commands │      │   Query      │     │   State   │
                    │ System   │      │   Engine     │     │  (Store)  │
                    │ commands.ts     │   query.ts   │     │ AppState  │
                    └──────────┘      └──────────────┘     └───────────┘
                                              │
                          ┌───────────────────┼───────────────────┐
                          ▼                   ▼                   ▼
                    ┌──────────┐      ┌──────────────┐     ┌───────────┐
                    │  Tools   │      │    MCP        │     │  Config   │
                    │ tools.ts │      │   System      │     │  config   │
                    └──────────┘      └──────────────┘     └───────────┘
```

---

## Entry Point & Startup Flow

### main() Function (src/main.tsx, line 585)

The entry point performs **security checks** and **early routing**:

```typescript
export async function main() {
  // 1. SECURITY: Prevent Windows PATH hijacking
  process.env.NoDefaultCurrentDirectoryInExePath = '1'
  
  // 2. Handle special URL schemes (cc://, cc+unix://)
  if (feature('DIRECT_CONNECT')) { /* rewrite argv */ }
  
  // 3. Handle deep link URIs (--handle-uri)
  if (feature('LODESTONE')) { /* protocol handler */ }
  
  // 4. Handle special modes
  // - claude assistant [sessionId]
  // - claude ssh <host> [dir]
  
  // 5. Determine interaction mode
  const isNonInteractive = hasPrintFlag || hasInitOnlyFlag || !process.stdout.isTTY
  
  // 6. Call run() to build CLI
  await run()
}
```

### run() Function (src/main.tsx, line 884)

Uses **Commander.js** to build the CLI with a `preAction` hook:

```typescript
async function run() {
  const program = new CommanderCommand()
  
  // preAction runs BEFORE any command executes
  program.hook('preAction', async (thisCommand) => {
    // 1. Wait for MDM/keychain prefetch
    await Promise.all([ensureMdmSettingsLoaded(), ensureKeychainPrefetchCompleted()])
    
    // 2. Core initialization
    await init()  // Config, env, logging, telemetry, proxy, API preconnect
    
    // 3. Run migrations
    runMigrations()
    
    // 4. Load remote managed settings
    void loadRemoteManagedSettings()
  })
  
  // Define all CLI options...
  // -p/--print, --model, --continue, --resume, --mcp-config, etc.
  
  // Handle action (prompt + options)
  program.action(async (prompt, options) => {
    // BRANCH: HEADLESS vs INTERACTIVE
  })
}
```

### init() Function (src/entrypoints/init.ts)

Critical bootstrap sequence:

```typescript
async function init() {
  enableConfigs()                                    // Validate config system
  applySafeConfigEnvironmentVariables()             // Safe env vars only
  applyExtraCACertsFromConfig()                     // TLS certs
  setupGracefulShutdown()                           // Exit handlers
  initializeTelemetryAfterTrust()                   // Event logging
  initializeGrowthBook()                            // Feature flags
  populateOAuthAccountInfoIfNeeded()                 // Auth
  detectCurrentRepository()                         // Git repo
  initializeRemoteManagedSettingsLoadingPromise()   // Enterprise
  initializePolicyLimitsLoadingPromise()            // Rate limits
  configureGlobalMTLS()                            // Proxy
  configureGlobalAgents()                          // Agent proxy
  preconnectAnthropicApi()                         // TCP+TLS handshake
}
```

### Headless vs Interactive Mode

| Aspect | `-p/--print` (Headless) | Interactive |
|--------|-------------------------|-------------|
| Trust dialog | **Skipped** | Shown |
| React/UI | **Not rendered** | Ink React tree |
| Session persistence | Optional (--no-session-persistence) | Enabled by default |
| MCP connections | Awaited synchronously | Async (non-blocking) |
| Output format | text/json/stream-json | TUI only |
| Background prefetches | `startDeferredPrefetches()` | Fire-and-forget |
| Plugin sync | `await initializeVersionedPlugins()` | Async |
| Input | `getInputPrompt()` from stdin/args | REPL loop |
| Exit | `runHeadless()` returns | User quits REPL |

---

## State Management System

### Store Implementation (src/state/store.ts)

A **minimalist reactive store** using the Observer pattern:

```typescript
type Store<T> = {
  getState: () => T                           // Read current state
  setState: (updater: (prev: T) => T) => void // Immutable update
  subscribe: (listener: Listener) => () => void // Returns unsubscribe
}
```

**Key Design Decisions:**

| Aspect | Implementation |
|--------|----------------|
| **State Storage** | Private variable `state` holding current value |
| **Listeners** | `Set<Listener>` - automatically prevents duplicate subscriptions |
| **Immutability** | Uses functional updates - `setState` receives a function that transforms prev state |
| **Equality Check** | `Object.is(next, prev)` prevents re-renders if state reference is unchanged |
| **Side Effects** | Optional `onChange` callback fires **after** state change but **before** listeners |
| **Subscription Return** | Unsubscribe function via `listeners.delete(listener)` |

### AppState Structure (src/state/AppStateStore.ts)

The `AppState` is a **massive type with ~100+ fields**:

```typescript
export type AppState = {
  // UI State
  settings: SettingsJson
  expandedView: 'none' | 'tasks' | 'teammates'
  footerSelection: FooterItem | null
  
  // Model & Agent
  mainLoopModel: ModelSetting
  agentDefinitions: AgentDefinitionsResult
  
  // Task Management  
  tasks: { [taskId: string]: TaskState }
  foregroundedTaskId?: string
  
  // MCP (Model Context Protocol)
  mcp: {
    clients: MCPServerConnection[]
    tools: Tool[]
    commands: Command[]
    resources: Record<string, ServerResource[]>
  }
  
  // Plugins
  plugins: {
    enabled: LoadedPlugin[]
    disabled: LoadedPlugin[]
    errors: PluginError[]
  }
  
  // Remote Sessions (CCR)
  replBridgeEnabled: boolean
  replBridgeConnected: boolean
  remoteConnectionStatus: 'connecting' | 'connected' | 'reconnecting' | 'disconnected'
  
  // Team Context
  teamContext?: {
    teamName: string
    teammates: { [teammateId: string]: { name: string; color?: string } }
  }
  
  // ... 100+ more fields
}
```

### State Change Handler (src/state/onChangeAppState.ts)

Side-effect handler for external synchronization:

```typescript
onChangeAppState({ oldState, newState }) {
  // When toolPermissionContext.mode changes:
  // → Notify CCR of permission mode change
  // → Notify SDK of permission mode change
  
  // When mainLoopModel changes:
  // → Persist to settings
  
  // When expandedView changes:
  // → Persist showExpandedTodos/showSpinnerTree to config
}
```

### State Update Flow

```
Component calls appStateStore.setState(prev => ({...prev, field: newValue}))
    │
    ▼
Store computes new state via updater function
    │
    ▼
Equality check: Object.is(next, prev)?
    │
    ├─► TRUE: Update stops (no re-render)
    │
    └─► FALSE: Continue
              │
              ▼
        Side effects run: onChangeAppState({newState, oldState})
              │
              ▼
        Listeners notified: all subscribers called
              │
              ▼
        UI re-renders: components using getState() or subscribe update
```

---

## Command System

### Command Type Union (src/types/command.ts)

```typescript
type Command = CommandBase & (PromptCommand | LocalCommand | LocalJSXCommand)
```

### CommandBase (shared by all commands)

| Field | Type | Description |
|-------|------|-------------|
| `name` | `string` | Unique command identifier |
| `aliases?` | `string[]` | Alternative names (e.g., `['reset', 'new']` for `clear`) |
| `description` | `string` | Human-readable description shown in help |
| `hasUserSpecifiedDescription?` | `boolean` | Whether user provided the description |
| `isEnabled?` | `() => boolean` | Feature flag / conditional enablement |
| `isHidden?` | `boolean` | Hide from typeahead/help |
| `availability?` | `CommandAvailability[]` | Auth requirement (`'claude-ai'` or `'console'`) |
| `argumentHint?` | `string` | Hint text for command arguments |
| `whenToUse?` | `string` | Usage scenarios documentation |
| `loadedFrom?` | `string` | Source location (`'skills'`, `'plugin'`, `'bundled'`, etc.) |
| `disableModelInvocation?` | `boolean` | Prevent model from invoking this |
| `userInvocable?` | `boolean` | Whether users can type `/skill-name` |
| `immediate?` | `boolean` | Execute without waiting for stop point |
| `kind?` | `'workflow'` | Distinguishes workflow-backed commands |

### Three Command Types

**1. `prompt` Command** - Expands to text sent to AI:
```typescript
{
  type: 'prompt'
  progressMessage: string
  contentLength: number
  source: SettingSource | 'builtin' | 'mcp' | 'plugin' | 'bundled'
  getPromptForCommand(args, context): Promise<ContentBlockParam[]>
  // Example: /review, /commit, /skills
}
```

**2. `local` Command** - Simple local execution:
```typescript
{
  type: 'local'
  supportsNonInteractive: boolean
  load(): Promise<{ call: (args, context) => Promise<LocalCommandResult> }>
  // Returns: { type: 'text', value: string } | { type: 'compact', ... } | { type: 'skip' }
  // Example: /clear, /compact, /exit
}
```

**3. `local-jsx` Command** - Renders React/Ink UI:
```typescript
{
  type: 'local-jsx'
  load(): Promise<{ call: (onDone, context, args) => Promise<React.ReactNode> }>
  // Example: /help, /config, /doctor
}
```

### Command Discovery Flow

```
getCommands(cwd)
    │
    ├─► loadAllCommands(cwd) [memoized]
    │       │
    │       ├─► Bundled skills (src/skills/bundledSkills.ts)
    │       ├─► Built-in plugin skills
    │       ├─► Skill directory commands (src/skills/loadSkillsDir.ts)
    │       ├─► Workflow commands (src/tools/WorkflowTool/)
    │       ├─► Plugin commands (src/utils/plugins/loadPluginCommands.ts)
    │       └─► Static COMMANDS() list
    │
    └─► Filter by:
            meetsAvailabilityRequirement()  // Auth check (claude-ai, console)
            isCommandEnabled()              // Feature flags
```

### Command Execution Patterns

**For `local-jsx` commands (like `help`):**
```typescript
// 1. User types /help in the REPL
// 2. Command is found via findCommand(name, commands)
// 3. Implementation is lazy-loaded:
const impl = await immediateCommand.load()
// 4. The call function is invoked with context and onDone callback:
const jsx = await impl.call(onDone, context, commandArgs)
// 5. The returned JSX is rendered in the UI
// 6. When done, onDone() is called to clean up
```

**For `local` commands (like `clear`):**
```typescript
// 1. Command is found
// 2. Implementation is lazy-loaded
const impl = await cmd.load()
// 3. Call returns a LocalCommandResult
const result = await impl.call(args, context)
if (result.type === 'text') {
  // Display result.value as notification
}
```

### Key Design Patterns

1. **Lazy Loading**: Commands use `load()` to defer importing heavy dependencies until actually invoked
2. **Memoization**: `COMMANDS()` and `loadAllCommands()` are memoized to avoid repeated loading
3. **Feature Flags**: Many commands are conditionally included via `feature()` checks
4. **Availability Gates**: Auth requirements (`'claude-ai'`, `'console'`) filter commands before display
5. **Immediate Commands**: Commands with `immediate: true` bypass the normal queue and execute during streaming

---

## REPL System

### Entry Point (src/replLauncher.tsx)

```typescript
async function launchRepl(root, appProps, replProps, renderAndRun) {
  const { App } = await import('./components/App.js')
  const { REPL } = await import('./screens/REPL.js')
  await renderAndRun(root, <App {...appProps}><REPL {...replProps} /></App>)
}
```

### Input Capture Chain

```
Terminal Keystrokes
    │
    ▼
src/ink/hooks/use-input.ts (raw mode, EventEmitter)
    │ Enables raw mode on terminal, listens to stdin via EventEmitter
    │ Parses keypresses into InputEvent objects
    │
    ▼
src/components/TextInput.tsx (cursor, history)
    │ Wraps BaseTextInput, manages text value and cursor position
    │ Handles submit (Enter) and history navigation (up/down arrows)
    │
    ▼
src/components/PromptInput/PromptInput.tsx (submit, slash commands)
    │ Manages inputValue state (what user types)
    │ Handles onSubmit callback when Enter is pressed
    │ Processes slash commands (/exit, /help, etc.)
    │ Handles paste operations and image attachments
    │ Manages Vim mode, history search, and typeahead
    │
    ▼
handlePromptSubmit() → executeUserInput() → query()
```

### Slash Command Processing

```typescript
// PromptInput.tsx detects "/" prefix
onSubmit(input => {
  if (input.startsWith('/')) {
    // Parse command name and args
    const { commandName, args } = parseSlashCommand(input)
    
    // Find in command registry
    const command = findCommand(commandName, commands)
    
    // Execute based on type
    if (command.type === 'local-jsx') {
      const impl = await command.load()
      return impl.call(onDone, context, args)  // Returns JSX
    }
  }
})
```

### Key REPL Components

| File | Purpose |
|------|---------|
| `src/replLauncher.tsx` | Entry point that launches REPL with App wrapper |
| `src/screens/REPL.tsx` | Main REPL component, state management, input handling |
| `src/components/PromptInput/PromptInput.tsx` | User input component with history, autocomplete |
| `src/components/TextInput.tsx` | Text input with cursor management |
| `src/ink/hooks/use-input.ts` | Low-level terminal input capture |
| `src/ink/ink.tsx` | Ink rendering engine (React reconciler for terminals) |
| `src/ink/components/App.tsx` | Root Ink component handling stdin/stdout |
| `src/utils/handlePromptSubmit.ts` | Input processing before query execution |
| `src/utils/processUserInput/processUserInput.ts` | Command parsing and processing |
| `src/components/Messages.tsx` | Transcript message rendering |

---

## Query Engine

### Main Query Loop (src/query.ts)

```typescript
async function* query(params: QueryParams) {
  const state = {
    messages: [],              // Conversation history
    toolUseContext: {},        // Tools + permissions
    turnCount: 0,
    autoCompactTracking: {},   // Context compaction state
  }
  
  while (true) {
    // 1. Pre-processing
    //    - Auto-compact if context too large
    //    - Collapse old messages
    //    - Run UserPromptSubmit hooks
    
    // 2. Call AI API
    for await (const event of deps.callModel(messages, systemPrompt)) {
      if (event.type === 'assistant') {
        yield event  // Stream to UI
      }
      
      if (event.type === 'content_block' && event.tool_use) {
        // Queue tool for execution
        streamingToolExecutor.addTool(event.tool_use)
      }
    }
    
    // 3. Execute tools
    for await (const result of streamingToolExecutor) {
      state.messages.push(createToolResultMessage(result))
      yield result
    }
    
    // 4. Continue or complete
    if (shouldContinue(state)) {
      continue
    } else {
      break
    }
  }
}
```

### Tool Execution Architecture

```
Tool call detected
    │
    ▼
StreamingToolExecutor queues tool
    │
    ├─► Concurrency-safe tools (Read, Glob, Grep)
    │         │
    │         ▼
    │    Run in PARALLEL (batch)
    │    - Tools that don't modify state
    │
    └─► Non-concurrency-safe tools (Bash, Edit, Write)
              │
              ▼
         Run SERIALLY
              │
              ▼
         yield tool_result to API
```

### Tool Definitions (src/tools.ts)

All tools are defined as classes implementing the `Tool` interface:

| Tool | Class | Purpose |
|------|-------|---------|
| Bash | `BashTool` | Execute shell commands |
| Read | `FileReadTool` | Read files with path expansion |
| Write | `FileWriteTool` | Write content to files |
| Edit | `FileEditTool` | Use diff algorithm for precise edits |
| Glob | `GlobTool` | Find files by pattern |
| Grep | `GrepTool` | Search file contents |
| View | `ViewTool` | View file with syntax highlighting |

Each tool implements:
- `inputSchema`: Zod schema for validation
- `describe()`: Tool description for the model
- `call()`: Actual execution
- `isConcurrencySafe`: Whether tool can run in parallel

### Message Types

| Type | Description |
|------|-------------|
| `UserMessage` | User input with content blocks |
| `AssistantMessage` | Model responses with content blocks |
| `SystemMessage` | System-level messages |
| `AttachmentMessage` | File changes, notifications |
| `ProgressMessage` | Long-running operation progress |

### Compaction System

plaw-code manages context window through several mechanisms:

1. **Auto-compact**: When context exceeds token limits, older messages are summarized
2. **Micro-compact**: Per-message budget enforcement
3. **Context collapse**: Collapses older messages into a summary
4. **Snip**: Removes irrelevant content based on relevance scoring

---

## MCP (Model Context Protocol) System

### MCP Server Configuration

Servers can be configured at **multiple scopes with different precedence**:

| Scope | Location | Description |
|-------|----------|-------------|
| `enterprise` | `managed-mcp.json` | Organization-managed servers (exclusive control) |
| `user` | `~/.claude/settings.json` | Available in all projects |
| `project` | `.mcp.json` | Shared via version control |
| `local` | Project settings | Private to current project |
| `dynamic` | Plugin-provided | From enabled plugins |
| `claudeai` | claude.ai connectors | From Claude.ai service |

### Transport Types

```typescript
// stdio - Local process (command execution)
{
  type: 'stdio',
  command: string,  // e.g., "npx", "/usr/local/bin/mcp-server"
  args: string[],
  env: Record<string, string>
}

// SSE - Server-Sent Events over HTTP
{
  type: 'sse',
  url: string,
  headers?: Record<string, string>,
  oauth?: OAuthConfig
}

// HTTP - Streamable HTTP
{
  type: 'http',
  url: string,
  headers?: Record<string, string>,
  oauth?: OAuthConfig
}

// WebSocket
{
  type: 'ws',
  url: string,
  headers?: Record<string, string>
}

// SDK - Internal SDK-managed servers
{
  type: 'sdk',
  name: string
}

// claude.ai Proxy - Claude.ai hosted connectors
{
  type: 'claudeai-proxy',
  url: string,
  id: string
}
```

### MCP Tool Naming Convention

MCP tools are named with a prefix: `mcp__<serverName>__<toolName>`

```
Server: github
Tool: add_comment
─────────────────
Full name: mcp__github__add_comment
```

### Connection Lifecycle

```
useManageMCPConnections()
    │
    ├─► Load configs from all scopes
    │
    ├─► Mark servers as pending
    │
    └─► connectToServer() for each
            │
            ├─► StdioClientTransport (stdio)
            │       └─► Spawns subprocess, communicates via stdin/stdout
            │
            ├─► SSEClientTransport (HTTP/SSE)
            │       └─► HTTP with Server-Sent Events
            │
            ├─► StreamableHTTPClientTransport
            │       └─► HTTP with streaming support
            │
            └─► WebSocketClientTransport
                    └─► WebSocket connection
            
            Each transport:
            ├─► Establishes connection
            ├─► Fetches tools/list
            ├─► Fetches resources/list
            └─► Starts notification listener
```

### Connection States

```typescript
type MCPServerConnection =
  | ConnectedMCPServer     // Successfully connected
  | FailedMCPServer        // Connection failed
  | NeedsAuthMCPServer     // Requires authentication
  | PendingMCPServer       // Attempting to connect
  | DisabledMCPServer      // Disabled by user
```

### Official vs Custom Servers

**Official MCP Servers:**
- Fetched from Anthropic's registry: `https://api.anthropic.com/mcp-registry/v0/servers?version=latest&visibility=commercial`
- Checked via `isOfficialMcpUrl()`

**Custom Servers:**
- User-defined with various transport types
- stdio for local commands
- Remote (SSE/HTTP/WS) for network endpoints

---

## Plugin System

### Plugin Discovery Sources (Priority Order)

1. **Session-only** (`--plugin-dir` flag) - Highest priority
   - Specified via CLI at startup
   - Loaded directly from filesystem paths
   - Identified with `@inline` marketplace suffix

2. **Marketplace** (configured in `settings.json`)
   - Format: `plugin-name@marketplace-name`
   - Sources: GitHub, Git URLs, NPM, Local directories

3. **Built-in** (`src/plugins/bundled/`) - Lowest priority
   - Ships with CLI
   - Users can enable/disable via `/plugin` UI

### Plugin Manifest

```json
{
  "name": "my-plugin",
  "version": "1.0.0",
  "description": "What it does",
  "author": { "name": "...", "email": "...", "url": "..." },
  "keywords": ["tag1", "tag2"],
  "dependencies": ["other-plugin@marketplace"],
  
  "commands": "./commands/*.md",
  "agents": ["./agents/*.md"],
  "skills": "./skills",
  "outputStyles": ["./output-styles"],
  "hooks": "./hooks.json",
  "mcpServers": { ... },
  "lspServers": { ... },
  "settings": { "agent": { ... } },
  "userConfig": { ... },
  "channels": [ ... ]
}
```

### Plugin Capabilities

Plugins can provide **7 component types**:

| Type | Description | Location |
|------|-------------|----------|
| Commands | Slash commands | `commands/` |
| Agents | Custom AI agent definitions | `agents/` |
| Skills | Reusable skill directories | `skills/` |
| Hooks | Event-driven interceptors | `hooks/hooks.json` |
| Output Styles | Custom output formatting | `output-styles/` |
| MCP Servers | External tool providers | manifest |
| LSP Servers | Language Server Protocol | manifest |

### Hook System

Hooks are event-driven interceptors:

**Available Hook Events:**

| Event | Trigger |
|-------|---------|
| `PreToolUse` | Before a tool is called |
| `PostToolUse` | After a tool succeeds |
| `PostToolUseFailure` | After a tool fails |
| `UserPromptSubmit` | When user submits input |
| `SessionStart` | Session begins |
| `SessionEnd` | Session ends |
| `PermissionRequest` | Permission needed |
| `Stop` | Generation stops |
| `SubagentStart` | Subagent begins |
| `SubagentStop` | Subagent ends |
| `PreCompact` | Before context compaction |
| `PostCompact` | After context compaction |
| `TaskCreated` | Task created |
| `TaskCompleted` | Task completes |
| `Elicitation` | User input needed |
| `ConfigChange` | Configuration changed |
| `Setup` | Always emitted |

**Hook Types:**

| Type | Description |
|------|-------------|
| `command` | Run shell commands |
| `prompt` | Evaluate with LLM |
| `http` | POST to URL |
| `agent` | Agentic verification |

### Plugin Loading Flow

```
loadAllPlugins() / loadAllPluginsCacheOnly()
    │
    ├─► loadPluginsFromMarketplaces()
    │       │
    │       ├─► Parse enabledPlugins from settings
    │       ├─► Load known marketplaces config
    │       ├─► Pre-load marketplace catalogs (batch I/O)
    │       └─► For each plugin:
    │           ├─► Find in marketplace catalog
    │           ├─► Check enterprise policy
    │           ├─► Download/cache plugin
    │           └─► Create LoadedPlugin via createPluginFromPath()
    │
    ├─► loadSessionOnlyPlugins() (from --plugin-dir)
    │
    └─► getBuiltinPlugins() (built-in plugins)
```

---

## Configuration System

### Config Storage

```
~/.claude.json (GlobalConfig)
├── User settings (theme, verbose, editorMode)
├── Account info (oauthAccount, userID)
├── Feature caches (cachedStatsigGates, cachedGrowthBookFeatures)
├── numStartups, installMethod, firstStartTime
└── projects: {
       "/path/to/project": ProjectConfig {
         allowedTools: [],
         hasTrustDialogAccepted: true,
         mcpServers: {...},
         ...
       }
     }

settings.json (Settings)
├── allowedTools: [...]
├── mcpServers: {...}
├── hooks: {...}
├── agent: {...}
└── [other user settings]
```

### Settings Source Priority

```
userSettings < projectSettings < localSettings < flagSettings < policySettings
```

Settings are merged with:
- Deep merge for objects
- Arrays are concatenated and deduplicated
- Later sources override earlier ones

### Global Config Functions

```typescript
// Reading
getGlobalConfig()           // ~/.claude.json
getCurrentProjectConfig()   // projects[currentPath]
getSettings()              // settings.json

// Writing
saveGlobalConfig(updater)   // Atomic write with lock
saveCurrentProjectConfig()  // Updates project config
updateSettingsForSource()   // Settings per source
```

### Trust Dialog Mechanism

**When it shows:**
1. In `showSetupScreens()` - always in interactive sessions
2. Skipped in `-p` non-interactive mode
3. Fast-path: skipped if `checkHasTrustDialogAccepted()` returns true

**Trust Check Logic:**

```typescript
checkHasTrustDialogAccepted()
    │
    ├─► Session trust (home directory, in-memory)
    │
    ├─► Project config at git root
    │
    └─► Walk up parent directories
        // Trust is per-directory AND inherits to children
```

**On Acceptance:**
```typescript
if (isHomeDir) {
  // Home directory: session-only trust (not persisted)
  setSessionTrustAccepted(true)
} else {
  // Normal directory: persist to project config
  saveCurrentProjectConfig(current => ({
    ...current,
    hasTrustDialogAccepted: true
  }))
}
```

### Config Caching & Safety

**Global Config Cache:**
```typescript
let globalConfigCache: { config: GlobalConfig | null; mtime: number }

// Write-through on save
function writeThroughGlobalConfigCache(config): void {
  globalConfigCache = { config, mtime: Date.now() }
}
```

**File Watcher for Freshness:**
- Polls every 1 second for external changes
- Re-reads if mtime changed
- Skips re-read if cache is newer

**Locking Mechanism:**
- Uses lockfile for atomic file locking
- Prevents corruption from concurrent instances
- Creates `~/.claude/backups/` backups before writing

---

## Key Files Summary

| File | Purpose |
|------|---------|
| `src/main.tsx` | Entry point, CLI parsing, mode routing |
| `src/commands.ts` | Command registry and discovery |
| `src/query.ts` | AI query loop and tool orchestration |
| `src/tools.ts` | Tool definitions (Bash, Read, Write, Edit, etc.) |
| `src/state/store.ts` | Minimal reactive state store |
| `src/state/AppStateStore.ts` | Application state type definition |
| `src/state/onChangeAppState.ts` | State change side-effect handler |
| `src/screens/REPL.tsx` | Main REPL UI component |
| `src/components/PromptInput/` | User input handling |
| `src/replLauncher.tsx` | REPL launch wrapper |
| `src/utils/config.ts` | Configuration management |
| `src/utils/settings/settings.ts` | Settings with multi-source merge |
| `src/services/mcp/` | MCP protocol implementation |
| `src/services/mcp/client.ts` | MCP client and tool execution |
| `src/services/mcp/config.ts` | MCP server configuration |
| `src/plugins/` | Plugin system |
| `src/plugins/builtinPlugins.ts` | Built-in plugin definitions |
| `src/entrypoints/init.ts` | Core bootstrap |

---

## Data Flow Summary

```
User types in REPL
        │
        ▼
PromptInput detects Enter
        │
        ▼
handlePromptSubmit() → processUserInput()
        │
        ├─► Slash command → findCommand() → execute local-jsx
        │
        └─► Text → createUserMessage() → query()
                                          │
                                          ▼
                                  ┌───────────────┐
                                  │  Query Loop   │
                                  │  while(true)   │
                                  └───────────────┘
                                          │
                    ┌─────────────────────┼─────────────────────┐
                    ▼                     ▼                     ▼
              ┌──────────┐        ┌────────────┐        ┌──────────┐
              │Pre-process│       │callModel() │        │Tool Exec │
              │(compact)  │        │(Anthropic) │        │(Streaming│
              └──────────┘        └────────────┘        │Executor) │
                                      │                 └──────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
              text delta        tool_use block      tool_result
                    │                 │                 │
                    └─────────────────┼─────────────────┘
                                      ▼
                              yield to UI
                                      │
                                      ▼
                              Messages.tsx renders
```

---

## Architectural Patterns

### 1. Modular Architecture
- **Commands**: Separate modules per command (help, clear, config, etc.)
- **Tools**: Individual tool classes with consistent interface
- **Plugins**: Extensible system for adding capabilities
- **Services**: MCP, analytics, API clients

### 2. Reactive State Management
- Simple but effective Observer pattern
- Centralized state with subscriptions
- Immutable updates with equality checking
- Side-effect handlers for external synchronization

### 3. Security Features
- **Trust dialog**: Workspace security boundary
- **Permission modes**: Control tool access (auto, manual, plan)
- **Sandboxing**: Command isolation options
- **Config locking**: Prevents concurrent corruption

### 4. Extensibility
- **Plugin system**: Multiple component types (commands, skills, hooks)
- **MCP integration**: External tool providers
- **Skill loading**: Dynamic discovery from directories

### 5. Enterprise Features
- **Remote managed settings**: Organization policies
- **Rate limiting**: Policy-based limits
- **CCR (Cross-Channel Routing)**: Remote session support
- **Telemetry**: Analytics and feature flags

---

## Appendix: CLI Options Reference

| Option | Description |
|--------|-------------|
| `-p, --print` | Print response and exit (headless mode) |
| `--bare` | Minimal mode, sets `CLAUDE_CODE_SIMPLE=1` |
| `--init` | Initialize new project |
| `--model <model>` | Specify AI model |
| `--agent <name>` | Use specific agent |
| `--effort <level>` | Set effort level (low, medium, high) |
| `--continue` | Continue last session |
| `--resume <id>` | Resume specific session |
| `--fork-session` | Fork current session |
| `--worktree <path>` | Use git worktree |
| `--mcp-config <file>` | Load MCP servers from file |
| `--plugin-dir <path>` | Add plugin directory |
| `--settings <file\|json>` | Load settings from file or JSON |
| `--setting-sources <sources>` | Limit settings sources |
| `--sdk-url <url>` | Remote SDK endpoint |
| `--session-id <id>` | Specify session ID |
| `--output-format <format>` | Output format (text, json, stream-json) |

---

*Documentation generated from plaw-code source code exploration*
