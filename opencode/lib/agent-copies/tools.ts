/** The tools a session in a copy has, by the names OpenCode calls them. */
export const TOOLS: ReadonlySet<string> = new Set([
  // Files, which the sandbox opens (file-tools.ts), and commands.
  "read",
  "write",
  "edit",
  "patch",
  "shell",
  // The session's own work, which reaches nothing outside it.
  "subagent",
  "skill",
  "todowrite",
  "question",
  // Public pages (web.ts), and the program that calls them and those below.
  "webfetch",
  "websearch",
  "execute",
  // Documentation and public code.
  "context7_resolve-library-id",
  "context7_query-docs",
  "deepwiki_read_wiki_structure",
  "deepwiki_read_wiki_contents",
  "deepwiki_ask_wiki_question",
  "grep_searchGitHub",
  // GitHub, for reading: nothing is sent from a copy.
  "github_issue_read",
  "github_pr_read",
  "github_stack_read",
  "github_project_read",
  "github_repo_read",
  "github_label_read",
  "github_milestone_read",
  "github_ruleset_read",
  "github_release_read",
  "github_workflow_read",
  "github_run_read",
])

/** What the model is told of any other tool. */
export const otherTool = (name: string): string =>
  name.startsWith("git_")
    ? `${name} is not available in an agent's copy of a repository: use git in the shell.`
    : `${name} is not available in an agent's copy of a repository, whose sessions have only the tools that keep to its sandbox.`

/** What a tool's executor is given and gives, as far as the plugin goes. */
export type ToolContext = {
  sessionID: string
  agent: string
  messageID: string
  id: string
  signal: AbortSignal
}

export type ToolResult = {
  output?: unknown
  content?: string | readonly unknown[]
  metadata?: Record<string, unknown>
}

export type Execute = (
  input: Record<string, unknown>,
  context: ToolContext,
) => Promise<ToolResult>
