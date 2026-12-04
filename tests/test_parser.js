"use strict";

// Pure parser tests (no browser, no DOM). These cover the command formats we
// have seen live and the failure modes recorded in STATUS.md:
//   - fence-less JSON in a Gemini code block (2026-12-04 live capture)
//   - ```json fenced envelopes
//   - triple backticks INSIDE a string value (D2 open question: file content)
//   - raw control characters inside string values (live Gemini multi_edit)
//   - legacy {tool, arguments} schema
//   - ###MCP_TOOL### envelopes
//   - cut-off commands that are safe to salvage vs. unsafe to salvage
//   - injected-feedback detection must not fire on parse-error notes

const assert = require("assert");
const fs = require("fs");
const path = require("path");

const parserPath = path.resolve(__dirname, "..", "gemini-extension", "core", "parser.js");
const source = fs.readFileSync(parserPath, "utf8") + "\nmodule.exports = ZSParse;";
const mod = { exports: {} };
new Function("module", "exports", source)(mod, mod.exports);
const P = mod.exports;

const cases = [];

function test(name, fn) {
  cases.push({ name, fn });
}

test("paramless command (list_commands) is parsed", () => {
  const calls = P.parseToolCalls('{"command":"list_commands"}');
  assert.deepStrictEqual(calls, [{ tool: "list_commands", arguments: {} }]);
});

test("fence-less JSON from a live Gemini code block is parsed", () => {
  const text = 'Saya akan memeriksa.\nJSON{"command":"get_workspace_info","params":{}}';
  const calls = P.parseToolCalls(text);
  assert.deepStrictEqual(calls, [{ tool: "get_workspace_info", arguments: {} }]);
});

test("```json fenced envelope is parsed", () => {
  const text = '```json\n{"command":"read_file","params":{"path":"a.txt"}}\n```';
  const calls = P.parseToolCalls(text);
  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].tool, "read_file");
  assert.strictEqual(calls[0].arguments.path, "a.txt");
});

test("triple backticks INSIDE a string value survive (write_file content)", () => {
  const body = JSON.stringify({
    command: "write_file",
    params: { path: "doc.md", content: "```js\nconsole.log(1);\n```\n" },
  });
  const text = "```json\n" + body + "\n```";
  const calls = P.parseToolCalls(text);
  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].tool, "write_file");
  assert.strictEqual(calls[0].arguments.content, "```js\nconsole.log(1);\n```\n");
});

test("raw newline/tab inside a string value is repaired", () => {
  const text = '{"command":"write_file","params":{"path":"a.md","content":"line1\n\tline2"}}';
  const calls = P.parseToolCalls(text);
  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].arguments.content, "line1\n\tline2");
});

test("braces inside a string value do not break brace matching", () => {
  const text = '{"command":"write_file","params":{"path":"x.js","content":"function f(){ return {a:1}; }"}}';
  const calls = P.parseToolCalls(text);
  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].arguments.content, "function f(){ return {a:1}; }");
});

test("legacy {tool, arguments} schema is normalized", () => {
  const calls = P.parseToolCalls('{"tool":"read_file","arguments":{"path":"b.txt"}}');
  assert.deepStrictEqual(calls, [{ tool: "read_file", arguments: { path: "b.txt" } }]);
});

test("###MCP_TOOL### envelope is parsed", () => {
  const text = '###MCP_TOOL###\n{"command":"git_status","params":{}}\n###END_MCP_TOOL###';
  const calls = P.parseToolCalls(text);
  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].tool, "git_status");
});

test("Lua markers default to Edit and reject former Roblox datamodel suffixes", () => {
  const bare = P.parseToolCalls("###LUA###\nreturn true\n###END_LUA###");
  assert.deepStrictEqual(bare, [{
    tool: "execute_luau",
    arguments: { code: "return true", datamodel_type: "Edit" },
  }]);
  const suffixed = P.parseToolCalls("###LUA:Server###\nreturn true\n###END_LUA###");
  assert.deepStrictEqual(suffixed, []);
});

test("cut-off command missing one closer is salvaged", () => {
  const text = '{"command":"multi_edit","params":{"edits":[{"path":"a.js","new_text":"x"}]}';
  const call = P.salvageCutOff(text);
  assert(call, "expected salvage");
  assert.strictEqual(call.tool, "multi_edit");
});

test("cut-off mid-string is NOT salvaged", () => {
  const text = '{"command":"write_file","params":{"path":"a.md","content":"half a sen';
  assert.strictEqual(P.salvageCutOff(text), null);
});

test("injected feedback shapes are detected", () => {
  assert.strictEqual(P.isInjectedFeedback("Output of 'list_dir':\n[]"), true);
  assert.strictEqual(P.isInjectedFeedback("ERROR: server not available"), true);
  assert.strictEqual(P.isInjectedFeedback("(System note: be brief)"), true);
  assert.strictEqual(P.isInjectedFeedback("Here is how to write {\"command\":\"x\"}"), false);
});

test("parse-error note quoting a command is not treated as feedback", () => {
  const note = "Your reply could not be parsed. Send exactly {\"command\":\"read_file\"} and nothing else.";
  assert.strictEqual(P.isInjectedFeedback(note), false);
});

test("DSML markup has command shape but no tool signature", () => {
  const text = '<|DSML|>tool_calls>\n<|DSML|>invoke name="read_file">\n</|DSML|>tool_calls>';
  assert.strictEqual(P.hasCommandShape(text), true);
  assert.strictEqual(P.hasToolSignature(text), false);
});

test("open (still streaming) command block is detected", () => {
  assert.strictEqual(P.hasOpenToolBlock('{"command":"multi_edit","params":{"edits":['), true);
  assert.strictEqual(P.hasOpenToolBlock('{"command":"multi_edit","params":{"edits":[]}}'), false);
});

test("toolNameFromText reads a partially streamed name", () => {
  assert.strictEqual(P.toolNameFromText('{"command":"get_work'), "get_work");
  assert.strictEqual(P.toolNameFromText('{"command":'), "command");
});

let failed = 0;
for (const { name, fn } of cases) {
  try {
    fn();
  } catch (error) {
    failed += 1;
    console.error(`FAIL ${name}\n${error.message}`);
  }
}

if (failed) {
  console.error(`${failed} parser test(s) failed`);
  process.exit(1);
}

console.log(`PASS parser edge cases (${cases.length} assertions)`);
