"use strict";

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

async function main() {
  const providerPath = path.join(root, "gemini-extension", "providers", "gemini.js");
  const providerSource = fs.readFileSync(providerPath, "utf8") +
    "\nglobalThis.__ZSProvider = ZSProvider;";
  const browser = await chromium.launch({ channel: "chrome", headless: true });

  try {
    for (const fixture of fixtures) {
      const page = await browser.newPage();
      await page.goto(pathToFileURL(path.join(fixturesDir, fixture)).href);
      await page.addScriptTag({ content: providerSource });
      const result = await page.evaluate(() => {
        const provider = globalThis.__ZSProvider;
        const items = provider.allItems();
        const assistant = items.find((item) => provider.isAssistantItem(item));
        const user = items.find((item) => provider.isUserItem(item));
        const spot = provider.findToolBlockSpot(assistant);
        return {
          itemTags: items.map((item) => item.tagName.toLowerCase()),
          userText: provider.itemText(user).trim(),
          assistantText: provider.itemText(assistant).trim(),
          thinkingText: provider.readAssistant().thinking,
          userCount: provider.userCount(),
          assistantCount: provider.assistantCount(),
          editorId: provider.getEditor() && provider.getEditor().id,
          anchorTag: provider.barAnchor() && provider.barAnchor().tagName.toLowerCase(),
          maskedReplyCode: !!assistant.querySelector("message-content code-block.zs-tool-hide"),
          maskedThinkingCode: !!assistant.querySelector("model-thoughts code-block.zs-tool-hide"),
          foundToolBlock: !!spot,
        };
      });

      assert.deepStrictEqual(result.itemTags, ["user-query", "model-response"], fixture);
      assert.strictEqual(result.userText, "Summarize this small example.", fixture);
      assert(result.assistantText.includes("Here is the requested result."), fixture);
      assert(result.assistantText.includes('"tool":"read_file"'), fixture);
      assert.strictEqual(result.thinkingText, '{"tool":"write_file","params":{"path":"private.txt"}}', fixture);
      assert.strictEqual(result.userCount, 1, fixture);
      assert.strictEqual(result.assistantCount, 1, fixture);
      assert.strictEqual(result.editorId, "gemini-composer", "provider must ignore its own editor");
      assert.strictEqual(result.anchorTag, "input-area-v2", fixture);
      assert.strictEqual(result.maskedReplyCode, true, fixture);
      assert.strictEqual(result.maskedThinkingCode, false, fixture);
      assert.strictEqual(result.foundToolBlock, true, fixture);
      await page.close();
    }
  } finally {
    await browser.close();
  }

  console.log(`PASS Gemini provider DOM assertions (${fixtures.length} sanitized fixture${fixtures.length === 1 ? "" : "s"})`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
