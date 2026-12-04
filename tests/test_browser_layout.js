"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { chromium } = require("playwright");

async function main() {
  const root = path.resolve(__dirname, "..");
  const fixture = path.join(__dirname, "fixtures", "gemini-connector.html");
  const overlay = path.join(root, "gemini-extension", "overlay.css");
  const browser = await chromium.launch({ channel: "chrome", headless: true });

  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    await page.goto(pathToFileURL(fixture).href);
    await page.addStyleTag({ content: fs.readFileSync(overlay, "utf8") });
    const metrics = await page.evaluate(async () => {
      const root = document.querySelector("#zs-root");
      const bar = document.querySelector("#zs-bar");
      const button = document.querySelector("#zs-action");
      const composer = document.querySelector("input-area-v2");
      const buttonRect = button.getBoundingClientRect();
      const hit = document.elementFromPoint(
        buttonRect.left + buttonRect.width / 2,
        buttonRect.top + buttonRect.height / 2
      );
      let domMovesIn1s = 0;
      let composerMutations = 0;
      const observer = new MutationObserver((records) => {
        for (const record of records) {
          if (record.target === composer || composer.contains(record.target)) {
            composerMutations++;
          }
          for (const node of [...record.addedNodes, ...record.removedNodes]) {
            if (node === root || (node.nodeType === 1 && node.contains(root))) {
              domMovesIn1s++;
            }
          }
        }
      });
      observer.observe(document.body, { childList: true, subtree: true });
      const interval = setInterval(() => {
        const pulse = document.createElement("span");
        composer.appendChild(pulse);
        pulse.remove();
      }, 50);
      await new Promise((resolve) => setTimeout(resolve, 1000));
      clearInterval(interval);
      observer.disconnect();

      return {
        rootPosition: getComputedStyle(root).position,
        rootZIndex: getComputedStyle(root).zIndex,
        rootPointerEvents: getComputedStyle(root).pointerEvents,
        barPosition: getComputedStyle(bar).position,
        barAboveComposer: bar.getBoundingClientRect().bottom < composer.getBoundingClientRect().top,
        hitInsideBar: !!(hit && hit.closest("#zs-bar")),
        domMovesIn1s,
        composerMutations,
      };
    });

    assert.strictEqual(metrics.rootPosition, "fixed");
    assert.strictEqual(metrics.rootZIndex, "2147483647");
    assert.strictEqual(metrics.rootPointerEvents, "none");
    assert.strictEqual(metrics.barPosition, "fixed");
    assert.strictEqual(metrics.barAboveComposer, true);
    assert.strictEqual(metrics.hitInsideBar, true);
    assert.strictEqual(metrics.domMovesIn1s, 0);
    assert(metrics.composerMutations > 0, "fixture should exercise composer mutations");
    console.log("PASS browser layout fixture:", JSON.stringify(metrics));
    await page.close();
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
