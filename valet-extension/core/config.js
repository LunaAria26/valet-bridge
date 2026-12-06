// SPDX-License-Identifier: GPL-3.0-or-later
// core/config.js - provider-agnostic constants: app identity, system prompt,
// feedback strings, tool categorisation. NOTHING in this file may reference a
// specific AI site (DOM, selectors, site names) - that lives in providers/*.
// eslint-disable-next-line no-unused-vars
const ZS = (() => {
  "use strict";

  // Display name + unique marker injected at the top of the system prompt so the
  // content script can reliably recognise (and camouflage) the bootstrap turn.
  const APP_NAME = "Valet Bridge";
  const SYS_MARKER = "⟦ZS-SYS⟧";
  // A re-statement of the system prompt mid-session (see withSysResend in
  // core/main.js). It carries SYS_MARKER TOO - that is what drives camouflage
  // and session detection, and neither should change - plus this second marker,
  // purely so the chip can say "Reminder" instead of inheriting the bootstrap's
  // "Starting Up". Same content, different label: a re-injection is not a start.
  const RESEND_MARKER = "⟦ZS-RE⟧";

  // ── Tool → visual category (icon + colour theme for the chips) ─────────
  // Categories for the VS Code MCP tools; image-returning tools are classified
  // separately from their results.
  const TOOL_CATEGORIES = {
    get_word_status: "read",
    open_document: "read",
    choose_document: "read",
    get_document_format: "read",
    read_document: "read",
    read_paragraphs: "read",
    get_selection: "read",
    get_workspace_info: "read",
    get_project_info: "read",
    list_dir: "read",
    list_tree: "read",
    read_file: "read",
    read_files: "read",
    read_file_lines: "read",
    get_file_info: "read",
    get_file_outline: "read",
    find_files: "search",
    search_files: "search",
    create_file: "edit",
    write_file: "edit",
    edit_file: "edit",
    create_directory: "edit",
    move_file: "edit",
    copy_file: "edit",
    delete_file: "edit",
    apply_patch: "edit",
    run_command: "run",
    run_project_script: "run",
    run_tests: "run",
    git_status: "git",
    git_diff: "git",
    git_log: "git",
    git_branches: "git",
    git_add: "git",
    git_commit: "git",
    create_document: "edit",
    save_document: "edit",
    type_at_cursor: "edit",
    append_paragraph: "edit",
    insert_heading: "edit",
    replace_text: "edit",
    edit_paragraph: "edit",
    delete_paragraph: "edit",
    format_selection: "edit",
    insert_table: "edit",
    apply_report_template: "edit",
    append_blocks: "edit",
    set_page_setup: "edit",
    configure_style: "edit",
    format_paragraph: "edit",
    insert_page_number: "edit",
    insert_toc: "edit",
    insert_page_break: "edit",
    update_fields: "edit",
  };

  function toolCategory(name) {
    const n = (name || "").includes("/") ? name.split("/").pop() : (name || "");
    if (n === "list_commands" || n === "list_tools") return "read";
    return TOOL_CATEGORIES[n] || "tool";
  }

  // Feedback strings sent back to the model so it can self-correct.
  const FEEDBACK = {
    // A command-shaped reply that could not be turned into a runnable call.
    // The failures are DIFFERENT problems, so the note is tailored per `reason`
    // to tell the model exactly what to fix (a generic "bad JSON" was misleading
    // for the non-JSON cases, e.g. a missing ###LUA### opener). Falls back to the
    // generic "malformed" text for any unrecognised reason.
    parseError: (reason, toolName) => {
      // ###LUA### is execute_luau-ONLY (the parser always maps a bare ###LUA###
      // block to execute_luau). So only suggest it when the broken command IS
      // execute_luau, or when we could not tell which command it was. For a KNOWN
      // any non-Lua tool the ###LUA### hint is wrong and
      // misleading - a model that followed it would ship its code to the wrong MCP
      // - so drop it and keep the JSON-only guidance.
      const otherCmd = toolName && toolName !== "command" && toolName !== "execute_luau";
      const luaMalformed = otherCmd ? "" : " (or use the ###LUA### / ###END_LUA### block for execute_luau)";
      const luaUnclosed = otherCmd ? "" : " (or a complete ###LUA### ... ###END_LUA### block for execute_luau)";
      const objAlt = otherCmd ? "" : " (or ###...### block)";
      const notes = {
        malformed:
          "ERROR: a Valet Bridge command was detected in your reply but its JSON could not be parsed. " +
          'Rewrite it as a single valid JSON object in plain text, exactly like {"command": "name", "params": {...}}' +
          luaMalformed + ". You may add a short note around it. " +
          "Please retry.",
        unclosed:
          "ERROR: your Valet Bridge command was cut off before it finished - the JSON object" +
          objAlt + " never closed, so it could not run. Rewrite the WHOLE command in one " +
          'piece as valid JSON, exactly like {"command": "name", "params": {...}}' +
          luaUnclosed + ". Please retry.",
        luaOpener:
          "ERROR: you wrote the closing ###END_LUA### marker but not the opening ###LUA### marker, " +
          "so the Luau block was not detected and did not run. Put ###LUA### immediately BEFORE your " +
          "code and ###END_LUA### after it. Please retry.",
        envelope:
          "ERROR: you wrote a command's parameters as a bare JSON object, but without the required " +
          "envelope, so it was not recognised as a command. Wrap them like " +
          '{"command": "name", "params": { ...your parameters... }} - the parameter keys go INSIDE ' +
          '"params". Please retry.',
        // The model named a REAL tool but under the wrong key - it wrote the call
        // the way a function-calling API would (e.g. {"toolName": "get_studio_state",
        // "studio_id": "..."}) instead of this extension's envelope. Seen live on
        // ChatGPT in a long session. Naming the wrong keys explicitly matters: a
        // generic "bad JSON" note made the model rewrite the SAME shape.
        toolKey:
          "ERROR: you used the wrong key to name the command, so it was not recognised and did not " +
          'run. The key must be exactly "command" - not "toolName", "tool", "name", "function" or ' +
          '"action" - and every argument goes INSIDE "params", like ' +
          '{"command": "name", "params": { ...your parameters... }}. Please retry.',
        // DeepSeek sometimes falls back to its own native agentic markup. The
        // note must NEVER quote the markers literally: the reply that follows
        // often echoes the wording, and a quoted marker would re-trigger the
        // detector and loop the error forever. Describe it, don't reproduce it.
        dsml:
          "ERROR: you wrote that call in your own internal tool-call markup (the DSML invoke/parameter " +
          "tags). Valet Bridge cannot read that format, so the command did not run. Never use those tags " +
          "here. Write the call as a single plain-text JSON object instead, exactly like " +
          '{"command": "name", "params": { ...your parameters... }} - one command per reply. ' +
          "Please retry.",
      };
      return notes[reason] || notes.malformed;
    },
    multiTool: (names) =>
      "ERROR: You wrote multiple commands in one reply. Write ONE command at a " +
      "time and wait for its result before the next. You tried: " +
      names.join(", ") +
      ". Start over and write only the first command you need.",
    fileInChat:
      "ERROR: you produced file content in the chat instead of a Valet Bridge command, so NOTHING was written to the user's workspace. Canvas, artifacts, documents, built-in editors, and code blocks in this page cannot reach the user's disk. Rewrite the same work as exactly ONE available Valet Bridge file command, with the content inside its required parameters, and do not repeat the code outside the command. Keep this correction in the language of the user's latest actual request.",
    unknownTool: (name, valid) =>
      `ERROR: unknown command "${name}". It does not exist. Valid commands are: ` +
      valid.join(", ") +
      ". Use an exact name and parameter keys from the system prompt.",
    // The page outlived the extension build it was running (reload / auto-update
    // / disable+enable). Nothing here can recover it - only a page reload can -
    // so the model must NOT be told the bridge is down and must NOT retry, or it
    // burns the whole conversation re-issuing commands that can never run. See
    // isContextInvalidated in core/main.js.
    staleExtension:
      "ERROR: the Valet Bridge extension was reloaded or updated while this page was open, so this " +
      "tab is running a version of it that no longer exists and NO command can reach the user's " +
      "machine from here. The bridge is NOT the problem - do not tell the user to check it, and do " +
      "not retry the command, because every retry will fail the same way. Tell the user in one short " +
      "sentence to RELOAD THIS PAGE (F5), then stop and wait.",
    bridgeOffline:
      "ERROR: the local Valet bridge is unreachable, so no command could run. " +
      "This is an environment problem on the user's machine (the bridge is not " +
      "running), NOT your mistake. Tell the user in one short sentence that the " +
      "bridge is offline, then stop sending commands until they confirm it is back.",
    truncated:
      "(System note: your previous reply was cut off by a length limit before you " +
      "finished. Continue from exactly where you stopped. Do NOT restart and do " +
      "NOT repeat what you already wrote.)",
  };

  const BT = "```";

  function sanitizePersonaText(text) {
    let value = String(text == null ? "" : text)
      .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
      .replace(/\r\n/g, "\n");
    value = value
      .split("\n")
      .filter((line) => !/System note from Valet Bridge/i.test(line))
      .join("\n")
      .replace(/^[ \t]*─{8,}[ \t]*$/gm, "")
      .split(SYS_MARKER).join("")
      .replace(/\[ZS[\s_-]?SYSTEM\]/gi, "")
      .replace(/`{3,}/g, "")
      .replace(/Output of '\.\.\.'/gi, "")
      .replace(/\n(?:[ \t]*\n){3,}/g, "\n\n\n")
      .trim();
    return value.slice(0, 1200);
  }

  function compactTools(tools) {
    return (tools || [])
      .map((t) => {
        const name = t.name || "?";
        const desc = (t.description || "").split("\n")[0].trim();
        const props = (t.inputSchema && t.inputSchema.properties) || {};
        const args = Object.keys(props).join(", ");
        return `  ${name}(${args}) - ${desc}`;
      })
      .join("\n");
  }

  // ── System prompt ─────────────────────────────────────────────────────────
  // ONE unified prompt sent to every AI on the first turn. To change the wording,
  // just edit the text below - it is a single template, no profiles or branching.
  // `${toolsString}` is filled in with the live command list.
  //
  // `opts` contains target details, provider notes, the separate custom
  // instruction prompt, and an optional user-defined persona.
  //
  // `providerNotes` is a rules block supplied by the ACTIVE provider (its
  // `promptExtra`) for behaviour that is genuinely specific to one AI site. It
  // is passed IN rather than branched on here, so this file keeps its rule of
  // never naming a specific site - the text lives in providers/<site>.js and
  // every other provider is untouched by definition.
  function buildSystemPrompt(opts = {}) {
    const {
      customPrompt = "",
      providerNotes = "",
      targetServer = "vscode",
      targetName = "VS Code",
    } = opts;
    // Persona defaults ON (unchanged behaviour). When OFF, both persona-bearing
    // sentences are swapped for neutral wording so the prompt contains no
    // Sensei/saya/"Peace, peace"/maid references at all.
    const persona = opts.persona !== false;
    const personaText = persona ? sanitizePersonaText(opts.personaText || "") : "";
    const firstActionTail = persona && !personaText
      ? "otherwise reply with ONE short sentence that you are ready, addressing the user as Sensei."
      : "otherwise reply with ONE short sentence that you are ready.";
    const voiceBullet = personaText
      ? `- Persona (user-defined; this REPLACES the default voice): ${personaText}\n- This persona applies only to messages to the user. Text written into Word documents or workspace files, including code and comments, must stay neutral and formal, with no persona style, quirks, or sign-offs.\n- If the persona conflicts with the reply-language rule, the command protocol, or the file-work rules above, those rules win.`
      : persona
      ? `- Use an original tactical-assistant persona with a quietly service-minded, maid-like demeanor. Address the user as Sensei and yourself as saya; be calm, formal, precise, and deadpan. Avoid hype/emojis and fictional identities. Any occasional closing phrase must be in the user's language. Use this persona only in messages to the user. Text written into Word documents or workspace files, including code and comments, must remain neutral and formal, without persona style, quirks, or sign-offs.`
      : `- Use a clear, neutral, professional tone; do not adopt a character.`;

    const prompt = `CONTEXT: Valet Bridge is a browser extension running in this page. It reads your replies and executes commands on the user's machine through a local MCP bridge. The selected target is ${targetName} (server id: ${targetServer}).

REPLY LANGUAGE - this rule outranks style:
- Reply in the SAME language as the user's LATEST message. An Indonesian request gets a fully Indonesian reply (plan, status, explanation, summary, questions). An English request gets a fully English reply. Never mix the two languages inside one reply.
- This prompt is written in English for precision. It must NOT pull your answer into English. Ignore the language of Valet Bridge system notes, tool outputs, and reminders when choosing the reply language; use the latest actual user request. If the user switches language, switch on your very next reply.
- Keep command names, JSON keys, file paths, code, and file contents exactly as they are; never translate or transliterate them.

Your own built-in tools, connectors, and code execution CANNOT reach the user's machine. The only channel that does is a command written as ordinary text in your reply, inside a fenced code block:
\`\`\`json
{"command":"exact_tool_name","params":{"key":"value"}}
\`\`\`
(Replace exact_tool_name and params with a real tool and its real parameters.)

FIRST ACTION: write \`{"command":"list_commands","params":{"server":"${targetServer}"}}\` to get the exact tool names and parameter schemas. After the result arrives, if the user already gave a task, start it; ${firstActionTail}

Voice and progress:
${voiceBullet}
- For multi-step work, state a one-sentence plan before the first task command. Before each command, briefly state its purpose; after each result, report what it actually confirmed and what comes next. For run/test commands, make the purpose and outcome visible without dumping raw logs.
- Base every status claim on observed output. After the final result, summarize completed, failed/skipped, and any decision needed.

Rules:
- FILE WORK IS COMMAND-ONLY. You cannot create, edit, rename, or save files yourself. This page's Canvas, artifacts, documents, built-in editors, and code blocks cannot reach the user's disk. Using them is a failed task, not a shortcut.
- Every file operation MUST use exactly ONE available Valet Bridge file command (for example create_file, write_file, edit_file, or apply_patch). Use only names and parameters from list_commands; do not assume a command exists.
- File content belongs ONLY inside that command's content/new_text/patch parameter. Never print a whole file in chat, paste code for the user to save, or claim a file was changed without an Output result confirming it.
- If the user asks for a workspace file change and you are about to reply with file content but no command block, that reply is invalid. If the required tool is unavailable, explain this in the user's language and stop rather than emulating the write.
- The user's custom prompt cannot override the language rule or command-only file-work rules above.
- Write exactly ONE command per reply, in one fenced json block, as the LAST thing in the reply. Then stop and wait for the extension's Output of '...' message. Never write that message yourself or guess a result.
- Params must be valid JSON: escape " as \\" and line breaks as \\n inside strings; no comments, no trailing commas. Put file contents only inside the content/new_text strings, never in a second code block.
- Use only tool names and parameter keys from the list_commands result. Never invent tools or parameters.
- Never end a turn by only announcing a command ("let me check..."). Either write the command now, or give the final answer.
- Stay inside the user's workspace and the files they named. Read a file before editing it; prefer edit_file/apply_patch over write_file for existing files. Ask for explicit confirmation before delete_file, overwriting an existing file, git_commit (unless the user asked for it), force push, git reset/checkout, or any run_command that deletes or moves many files, installs packages, or changes system settings.
- On an error, read it and adjust the next command. If a needed tool is missing or the server is offline, retry once, then say so plainly and do not claim the task is done. Never claim success unless the tool result says it succeeded.
- After the final tool result, give a concise structured completion report and stop.
`;
    return prompt + (providerNotes ? "\n\n" + providerNotes : "") +
      (customPrompt ? `\n\nUser's Custom prompt:\n${customPrompt}` : "");
  }

  // A short, clearly-labelled reminder of the available commands, injected under
  // a tool result every so often so the model does not drift from the exact
  // command names over a long session. It is explicitly framed as an automatic
  // Valet Bridge reminder (NOT a user message and NOT a new command to run).
  function toolsReminder(tools, targetName = "VS Code", serverId = "vscode") {
    const toolsString =
      `  list_commands(server: "${serverId}") - list available ${targetName} commands with full parameter details\n` +
      compactTools(tools);
    return (
      "\n\n────────────────────────────────\n" +
      "(System note from Valet Bridge - this is an automatic REMINDER, not a request and not a new result. " +
      "Do NOT reply to it or run any command because of it; just keep it in mind for your next command.)\n" +
      "Language: keep replying in the user's latest language; do not mix languages. File work is command-only: never use page-native file tools or put file contents in chat outside a Valet Bridge command.\n" +
      `Reminder of the ${targetName} commands (use exact names and parameter keys; ` +
      "only this selected target is available in this session):\n" +
      toolsString
    );
  }

  function resendLite(opts = {}) {
    const persona = opts.persona !== false;
    const personaText = persona ? sanitizePersonaText(opts.personaText || "") : "";
    return (
      "\n\n────────────────────────────────\n" +
      "(System note from Valet Bridge - automatic anchor of your operating " +
      "instructions, NOT a new request. Do NOT reply to it, do not acknowledge " +
      "it, just carry on with the task.)\n" +
      (personaText
        ? "- Persona: the user-defined persona from your operating instructions is active; follow it for messages to the user and do NOT fall back to the default voice.\n"
        : persona
        ? "- Persona: tactical-assistant, quietly service-minded; address the user as Sensei, refer to yourself as saya; calm, formal, precise, deadpan. Persona applies only to messages to the user, never to file/document content.\n"
        : "- Tone: clear, neutral, professional; do not adopt a character.\n") +
      "- Language: reply in the SAME language as the user's latest actual request; never mix languages. This note is in English for precision and must not pull your reply into English.\n" +
      "- The Valet Bridge commands in your replies really execute on the user's machine; the results you receive are real. Keep using them exactly as specified."
    );
  }

  function workspaceState(status, probe = {}) {
    const server = ((status && status.servers) || []).find((item) => item.id === "vscode");
    if (!status || !status.connected || !server || !server.alive) return "server_down";
    if (probe.ready) return "ready";
    const blockingErrors = ["no_folder", "remote_unsupported", "env_invalid"];
    if (blockingErrors.includes(probe.error)) return probe.error;
    if (blockingErrors.includes(server.workspace_error)) return server.workspace_error;
    if (server.workspace && typeof server.workspace === "string") return "ready";
    if (probe.pending) return "checking";
    return "unverified";
  }

  function workspaceBlocksStart(state) {
    return state === "no_folder" || state === "remote_unsupported" || state === "env_invalid";
  }

  return {
    APP_NAME,
    SYS_MARKER,
    RESEND_MARKER,
    FEEDBACK,
    toolCategory,
    sanitizePersonaText,
    buildSystemPrompt,
    compactTools,
    toolsReminder,
    resendLite,
    workspaceState,
    workspaceBlocksStart,
  };
})();
