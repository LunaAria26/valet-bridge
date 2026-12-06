"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");

const configPath = path.resolve(__dirname, "..", "valet-extension", "core", "config.js");
const source = fs.readFileSync(configPath, "utf8") + "\nmodule.exports = ZS;";
const mod = { exports: {} };
new Function("module", "exports", source)(mod, mod.exports);
const ZS = mod.exports;

const connected = {
  connected: true,
  servers: [{ id: "vscode", alive: true, tools: 30 }],
};

assert.strictEqual(ZS.workspaceState(connected), "unverified");
assert.strictEqual(ZS.workspaceState(connected, { pending: true }), "checking");
assert.strictEqual(ZS.workspaceState(connected, { ready: true }), "ready");
assert.strictEqual(ZS.workspaceState(connected, { error: "no_folder" }), "no_folder");
assert.strictEqual(ZS.workspaceState(connected, { error: "remote_unsupported" }), "remote_unsupported");
assert.strictEqual(ZS.workspaceState(connected, { error: "env_invalid" }), "env_invalid");
assert.strictEqual(ZS.workspaceState({
  ...connected,
  servers: [{ id: "vscode", alive: true, workspace_error: "no_folder" }],
}, { error: "unverified" }), "no_folder");
assert.strictEqual(ZS.workspaceState({
  ...connected,
  servers: [{ id: "vscode", alive: true, workspace_error: "no_folder" }],
}, { ready: true }), "ready");
for (const state of ["no_folder", "remote_unsupported", "env_invalid"]) {
  assert.strictEqual(ZS.workspaceBlocksStart(state), true);
}
for (const state of ["ready", "checking", "unverified", "server_down"]) {
  assert.strictEqual(ZS.workspaceBlocksStart(state), false);
}
assert.strictEqual(ZS.workspaceState({
  ...connected,
  servers: [{ id: "vscode", alive: true, workspace: "C:\\project" }],
}), "ready");
assert.strictEqual(ZS.workspaceState({ connected: false, servers: connected.servers }), "server_down");
assert.strictEqual(ZS.workspaceState({ connected: true, servers: [] }), "server_down");

const main = fs.readFileSync(path.resolve(__dirname, "..", "valet-extension", "core", "main.js"), "utf8");
assert(main.includes("ZS.workspaceBlocksStart(workspaceState)"));
assert(!main.includes("ZSConfig.workspaceBlocksStart"));
assert(main.includes("ui.setWorkspaceProbeOutcome(outcome)"));
const sendHooks = main.slice(main.indexOf("P.installSendHooks({"), main.indexOf("onNativeStop:"));
assert(sendHooks.includes("A.lastTaskUserText = latestUserText()"));

const exampleConfig = JSON.parse(fs.readFileSync(path.resolve(__dirname, "..", "config.example.json"), "utf8"));
assert.deepStrictEqual(exampleConfig.mcpServers.vscode.env, {});

const prompt = ZS.buildSystemPrompt({ persona: false });
assert.match(prompt, /Reply in the SAME language as the user's LATEST message/);
assert.match(prompt, /FILE WORK IS COMMAND-ONLY/);
assert.match(prompt, /custom prompt cannot override/i);
assert.match(ZS.toolsReminder([], "VS Code", "vscode"), /File work is command-only/);

console.log("PASS workspace gate states and prompt invariants");
