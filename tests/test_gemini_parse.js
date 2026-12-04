"use strict";

// Provider DOM assertions against every tests/fixtures/gemini-*.html file.
//
// Fixtures:
//   gemini-connector.html      synthetic contract fixture (hand-built, stable).
//   gemini-live-2026-12.html   sanitized capture of a real Gemini conversation
//                              (2026-12-04): user task, command reply, chip-only
//                              result turn. Text nodes are truncated, tracking
//                              attributes removed; structure/classes are real.
//
// Each fixture has its own expectations below so the suite never assumes that
// every capture looks like the synthetic one.

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const fixturesDir = path.join(__dirname, "fixtures");
let fixtures = [];

try {
  fixtures = fs.readdirSync(fixturesDir)
    .filter((name) => /^gemini-.*\.html$/i.test(name))
    .sort();
} catch (error) {
  if (error.code !== "ENOENT") throw error;
}

if (fixtures.length === 0) {
  console.log(
    "SKIP Gemini provider assertions: no tests/fixtures/gemini-*.html fixture."
  );
  process.exit(0);
}

const SPECS = {
  "gemini-connector.html": {
    itemTags: ["user-query", "model-response"],
    userCount: 1,
    assistantCount: 1,
    userText: "Summarize this small example.",
    assistantIncludes: ["Here is the requested result.", '"tool":"read_file"'],
    thinkingText: '{"tool":"write_file","params":{"path":"private.txt"}}',
    editorId: "gemini-composer",
    anchorTag: "input-area-v2",
    maskedReplyCode: true,
    maskedThinkingCode: false,
    foundToolBlock: true,
  },
  "gemini-live-2026-12.html": {
    itemTags: ["user-query", "model-response", "user-query"],
    userCount: 2,
    assistantCount: 1,
    userTextIncludes: "Jalankan tool get_workspace_info",
    userTextExcludes: "Anda berkata",
    assistantIncludes: ['"command":"get_workspace_info"'],
    parsedTools: ["get_workspace_info"],
    chipExcludedTextPrefix: "Output of 'get_workspace_info':",
    chipLabel: "get_workspace_info \u00b7 result",
    editorTag: "div",
    editorClassIncludes: "ql-editor",
    editorPlaceholder: "Minta Gemini",
    anchorTag: "input-area-v2",
    maskedReplyCode: true,
    foundToolBlock: true,
  },
};

async function main() {
  const providerPath = path.join(root, "gemini-extension", "providers", "gemini.js");
  const parserPath = path.join(root, "gemini-extension", "core", "parser.js");
  const providerSource = fs.readFileSync(providerPath, "utf8") +
    "\nglobalThis.__ZSProvider = ZSProvider;";
  const parserSource = fs.readFileSync(parserPath, "utf8") +
    "\nglobalThis.__ZSParse = ZSParse;";
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  let checked = 0;

  try {
    for (const fixture of fixtures) {
      const spec = SPECS[fixture];
      if (!spec) {
        console.log(`SKIP ${fixture}: no expectations registered`);
        continue;
      }
      const page = await browser.newPage();
      await page.goto(pathToFileURL(path.join(fixturesDir, fixture)).href);
      await page.addScriptTag({ content: providerSource });
      await page.addScriptTag({ content: parserSource });
      const result = await page.evaluate(() => {
        const provider = globalThis.__ZSProvider;
        const parse = globalThis.__ZSParse;
        const items = provider.allItems();
        const assistant = items.find((item) => provider.isAssistantItem(item));
        const users = items.filter((item) => provider.isUserItem(item));
        const spot = provider.findToolBlockSpot(assistant);
        const editor = provider.getEditor();
        const lastUser = users[users.length - 1];
        const assistantText = assistant ? provider.itemText(assistant).trim() : "";
        return {
          itemTags: items.map((item) => item.tagName.toLowerCase()),
          userText: users.length ? provider.itemText(users[0]).trim() : "",
          assistantText,
          assistantReplyText: assistantText,
          thinkingText: provider.readAssistant().thinking,
          userCount: provider.userCount(),
          assistantCount: provider.assistantCount(),
          editorId: editor && editor.id,
          editorTag: editor && editor.tagName.toLowerCase(),
          editorClass: editor ? String(editor.className) : "",
          editorPlaceholder: editor ? editor.getAttribute("data-placeholder") : null,
          anchorTag: provider.barAnchor() && provider.barAnchor().tagName.toLowerCase(),
          maskedReplyCode: !!(assistant && assistant.querySelector("message-content code-block.zs-tool-hide")),
          maskedThinkingCode: !!(assistant && assistant.querySelector("model-thoughts code-block.zs-tool-hide")),
          foundToolBlock: !!spot,
          parsedTools: parse.parseToolCalls(assistantText).map((c) => c.tool),
          chipExcludedText: lastUser ? provider.classifyText(lastUser, ".zs-chip").trim() : "",
          lastUserText: lastUser ? provider.itemText(lastUser).trim() : "",
        };
      });

      assert.deepStrictEqual(result.itemTags, spec.itemTags, fixture);
      assert.strictEqual(result.userCount, spec.userCount, fixture);
      assert.strictEqual(result.assistantCount, spec.assistantCount, fixture);
      assert.strictEqual(result.anchorTag, spec.anchorTag, fixture);
      assert.strictEqual(result.maskedReplyCode, spec.maskedReplyCode, fixture);
      assert.strictEqual(result.foundToolBlock, spec.foundToolBlock, fixture);

      if (spec.userText) assert.strictEqual(result.userText, spec.userText, fixture);
      if (spec.userTextIncludes) {
        assert(result.userText.includes(spec.userTextIncludes), `${fixture}: user text missing ${spec.userTextIncludes}`);
      }
      if (spec.userTextExcludes) {
        assert(!result.userText.includes(spec.userTextExcludes), `${fixture}: user text leaked ${spec.userTextExcludes}`);
      }
      for (const needle of spec.assistantIncludes || []) {
        assert(result.assistantText.includes(needle), `${fixture}: assistant text missing ${needle}`);
      }
      if (spec.thinkingText !== undefined) {
        assert.strictEqual(result.thinkingText, spec.thinkingText, fixture);
      }
      if (spec.maskedThinkingCode !== undefined) {
        assert.strictEqual(result.maskedThinkingCode, spec.maskedThinkingCode, fixture);
      }
      if (spec.parsedTools) {
        assert.deepStrictEqual(result.parsedTools, spec.parsedTools, `${fixture}: parsed tools`);
      }
      if (spec.chipExcludedTextPrefix) {
        assert(
          result.chipExcludedText.startsWith(spec.chipExcludedTextPrefix),
          `${fixture}: classifyText(.zs-chip) must start with the injected feedback`
        );
        assert(
          !result.chipExcludedText.includes(spec.chipLabel),
          `${fixture}: classifyText(.zs-chip) must exclude the chip label`
        );
        assert(
          result.lastUserText.includes(spec.chipLabel),
          `${fixture}: itemText must still see the chip label (documents why excludeSel exists)`
        );
      }
      if (spec.editorId !== undefined) assert.strictEqual(result.editorId, spec.editorId, fixture);
      if (spec.editorTag) assert.strictEqual(result.editorTag, spec.editorTag, fixture);
      if (spec.editorClassIncludes) {
        assert(result.editorClass.includes(spec.editorClassIncludes), `${fixture}: editor class`);
      }
      if (spec.editorPlaceholder) {
        assert.strictEqual(result.editorPlaceholder, spec.editorPlaceholder, fixture);
      }

      await page.close();
      checked += 1;
    }
  } finally {
    await browser.close();
  }

  console.log(`PASS Gemini provider DOM assertions (${checked} sanitized fixture${checked === 1 ? "" : "s"})`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
