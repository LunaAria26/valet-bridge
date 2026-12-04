"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const extension = path.join(root, "gemini-extension");
const read = (file) => fs.readFileSync(file, "utf8");
const check = (condition, message) => {
  if (!condition) throw new Error(message);
};

const manifest = JSON.parse(read(path.join(extension, "manifest.json")));
check(manifest.manifest_version === 3, "manifest_version must be 3");
check(manifest.name === "Gemini Connector", "manifest name must be Gemini Connector");
check(manifest.version === "0.1.0", "extension version must remain 0.1.0");
check(!manifest.browser_specific_settings, "Gecko settings must not be present");
check(!manifest.background.scripts, "Chromium service worker must be the only background entry");
check(
  manifest.content_scripts.length === 1 &&
    manifest.content_scripts[0].matches.length === 1 &&
    manifest.content_scripts[0].matches[0] === "https://gemini.google.com/*",
  "content script must target only Gemini"
);
check(
  manifest.content_security_policy.extension_pages.includes("18613"),
  "manifest CSP must use bridge port 18613"
);

const referencedFiles = [
  manifest.background.service_worker,
  manifest.action.default_popup,
  ...manifest.content_scripts.flatMap((entry) => [...entry.js, ...entry.css]),
  ...Object.values(manifest.icons),
  ...Object.values(manifest.action.default_icon),
];
for (const relativePath of new Set(referencedFiles)) {
  check(fs.existsSync(path.join(extension, relativePath)), `manifest path missing: ${relativePath}`);
}

for (const size of [16, 32, 48, 128]) {
  const iconPath = path.join(extension, "icons", `icon-${size}.png`);
  const icon = fs.readFileSync(iconPath);
  check(icon.length < 20 * 1024, `${path.basename(iconPath)} must be under 20 KB`);
  check(icon.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])), `${path.basename(iconPath)} is not PNG`);
  check(icon.readUInt32BE(16) === size && icon.readUInt32BE(20) === size, `${path.basename(iconPath)} must be ${size}x${size}`);
}
for (const name of ["logo.svg", "mark.svg"]) {
  check(fs.existsSync(path.join(extension, "icons", name)), `missing icon source: ${name}`);
}

const background = read(path.join(extension, "background.js"));
check(/\bconst\s+PORT\s*=\s*18613\b/.test(background), "background must use port 18613");

const textFiles = [];
function collectTextFiles(directory) {
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const file = path.join(directory, entry.name);
    if (entry.isDirectory()) collectTextFiles(file);
    else if (!/\.(?:png|ico|exe|dll)$/i.test(entry.name)) textFiles.push(file);
  }
}
collectTextFiles(extension);
const forbidden = /\b(?:roblox|luau|effectcraft|figcraft|blender|sketchfab)\b/i;
const documentedLegacyFiles = new Set([
  "core/config.js", // F2.3 legacy prompt branch is blocked; VS Code prompt is checked below.
  "core/parser.js", // Legacy command-shape parsing remains protected from redesign edits.
  "core/main.js", // Historical provider-path comments remain; active Gemini menu is checked below.
]);
for (const file of textFiles) {
  const relativePath = path.relative(extension, file).split(path.sep).join("/");
  if (documentedLegacyFiles.has(relativePath)) continue;
  check(!forbidden.test(read(file)), `legacy provider/target wording outside documented files: ${relativePath}`);
}
for (const port of ["17613", "17614"]) {
  for (const file of textFiles) {
    const relativePath = path.relative(extension, file).split(path.sep).join("/");
    check(!read(file).includes(port), `obsolete bridge port ${port} found in ${relativePath}`);
  }
}

const main = read(path.join(extension, "core", "main.js"));
for (const match of main.matchAll(/<button\b([^>]*)>/g)) {
  if (/class="zs-chip-head"/.test(match[1])) continue;
  check(/\baria-label=/.test(match[1]) && /\btitle=/.test(match[1]), "every in-page button needs aria-label and title");
}
check(/head\.setAttribute\("aria-label", accessibleLabel\)/.test(main) && /head\.title = accessibleLabel/.test(main), "tool chip buttons need accessible labels and titles");
check(/close\.setAttribute\("aria-label", "Close image preview"\)/.test(main) && /close\.title = "Close image preview"/.test(main), "image preview close button needs an accessible label and title");
for (const hook of ["zs-root", "zs-bar", "zs-action", "zs-state", "zs-dot"]) {
  const present = hook === "zs-root"
    ? /root\.id\s*=\s*["']zs-root["']/.test(main)
    : main.includes(`id="${hook}"`);
  check(present, `required in-page hook is missing: #${hook}`);
}
const menuStart = main.indexOf("function buildMenu()");
const menuEnd = main.indexOf("const open = ", menuStart);
check(menuStart !== -1 && menuEnd > menuStart, "could not locate Gemini menu markup");
check(
  !/\b(?:DeepSeek|ChatGPT|Claude|Kimi|Qwen|GLM|Roblox|Blender|Sketchfab)\b/i.test(main.slice(menuStart, menuEnd)),
  "Gemini menu must not list other providers or targets"
);

const popupHtml = read(path.join(extension, "popup.html"));
const popupJs = read(path.join(extension, "popup.js"));
for (const match of popupJs.matchAll(/getElementById\(["']([^"']+)["']\)/g)) {
  check(popupHtml.includes(`id="${match[1]}"`), `popup.html is missing #${match[1]}`);
}
for (const match of popupHtml.matchAll(/<button\b([^>]*)>/gi)) {
  check(/\baria-label=/.test(match[1]) && /\btitle=/.test(match[1]), "every popup button needs aria-label and title");
}
check(/id="state"[^>]*aria-live="polite"/.test(popupHtml), "popup connection state must be announced politely");
check(
  /@media\s*\(max-width:\s*240px\)[\s\S]*?\.actions\s*\{\s*grid-template-columns:\s*minmax\(0,\s*1fr\)/.test(popupHtml),
  "narrow popup must switch action buttons to a single column"
);

const overlay = read(path.join(extension, "overlay.css"));
const strippedCss = overlay.replace(/\/\*[\s\S]*?\*\//g, "");
check(
  (strippedCss.match(/\{/g) || []).length === (strippedCss.match(/\}/g) || []).length,
  "overlay.css has unbalanced braces"
);
const rootRule = overlay.match(/#zs-root\s*\{([^}]*)\}/);
check(rootRule && /z-index:\s*2147483647/.test(rootRule[1]), "#zs-root z-index must remain 2147483647");
check(/pointer-events:\s*none/.test(rootRule[1]), "#zs-root must not capture pointer events");
check(/\/\* DESIGN TOKENS \*\//.test(overlay), "overlay.css must define DESIGN TOKENS");
check(/@media\s*\(prefers-reduced-motion:\s*reduce\)/.test(overlay), "overlay.css must respect reduced motion");
const componentStart = overlay.indexOf("/* Gemini Connector component system */");
check(componentStart !== -1, "token-based component styles are missing");
check(
  !/(?:#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?)\s*\()/i.test(overlay.slice(componentStart)),
  "new component styles must use design tokens rather than literal colors"
);

function declarations(block) {
  return Object.fromEntries([...block.matchAll(/(--gc-[\w-]+)\s*:\s*([^;]+);/g)].map((match) => [match[1], match[2].trim()]));
}
const overlayTokens = overlay.match(/\/\* DESIGN TOKENS \*\/\s*:root\s*\{([^}]*)\}/);
const popupTokens = popupHtml.match(/\/\* DESIGN TOKENS[^*]*\*\/\s*:root\s*\{([^}]*)\}/);
check(overlayTokens && popupTokens, "design token blocks must exist in both surfaces");
assert.deepStrictEqual(declarations(popupTokens[1]), declarations(overlayTokens[1]), "popup and overlay base tokens must match");
check(/prefers-color-scheme:\s*light/.test(popupHtml), "popup must support the light color scheme");
const lightTokens = overlay.match(/@media\s*\(prefers-color-scheme:\s*light\)\s*\{\s*:root:not\(\.zs-light\)\s*\{([^}]*)\}/);
check(lightTokens, "overlay light-theme tokens are missing");
function luminance(hex) {
  const raw = hex.slice(1);
  const channels = raw.length === 3
    ? [...raw].map((channel) => parseInt(channel + channel, 16))
    : [0, 2, 4].map((index) => parseInt(raw.slice(index, index + 2), 16));
  const linear = channels.map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
}
function contrast(foreground, background) {
  const values = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (values[0] + 0.05) / (values[1] + 0.05);
}
for (const [theme, tokens] of [["dark", declarations(overlayTokens[1])], ["light", declarations(lightTokens[1])]]) {
  const pairs = [
    ["text", "surface"],
    ["text", "surface-raised"],
    ["text-muted", "surface-raised"],
    ["accent", "surface-raised"],
    ["ok", "surface-raised"],
    ["warn", "surface-raised"],
    ["danger", "danger-soft"],
    ["accent-ink", "accent"],
  ];
  for (const [foreground, background] of pairs) {
    const ratio = contrast(tokens[`--gc-${foreground}`], tokens[`--gc-${background}`]);
    check(ratio >= 4.5, `${theme} theme ${foreground}/${background} contrast is ${ratio.toFixed(2)}:1`);
  }
}

const configSource = read(path.join(extension, "core", "config.js")) + "\nglobalThis.__ZS = ZS;";
const configContext = {};
vm.runInNewContext(configSource, configContext, { timeout: 1000 });
const prompt = configContext.__ZS.buildSystemPrompt({ targetServer: "vscode", targetName: "VS Code" });
check(!forbidden.test(prompt), "active VS Code prompt must not contain legacy provider/target wording");
const promptWords = prompt.trim().split(/\s+/).length;
check(promptWords >= 400 && promptWords <= 470, `active prompt word count outside expected range: ${promptWords}`);
check(prompt.includes("Always address the user as Sensei"), "active prompt must use the requested address");
check(prompt.includes("refer to yourself as saya"), "active prompt must use the requested first person");
check(
  prompt.includes("after each result, report what it actually confirmed and what comes next"),
  "active prompt must require grounded progress updates between tool calls"
);
const commandMatch = prompt.match(/`(\{"command":"list_commands","params":\{"server":"vscode"\}\})`/);
check(commandMatch, "active prompt must include the exact list_commands example");
assert.deepStrictEqual(JSON.parse(commandMatch[1]), {
  command: "list_commands",
  params: { server: "vscode" },
});
const parserSource = read(path.join(extension, "core", "parser.js")) + "\nglobalThis.__ZSParse = ZSParse;";
const parserContext = {};
vm.runInNewContext(parserSource, parserContext, { timeout: 1000 });
const parsed = parserContext.__ZSParse.parseToolCalls(commandMatch[1]);
check(parsed.length === 1 && parsed[0].tool === "list_commands", "prompt JSON example must parse as one tool call");
assert.deepStrictEqual(JSON.parse(JSON.stringify(parsed[0].arguments)), { server: "vscode" });
const narratedResponse = `Sensei, saya akan memeriksa daftar command.\n\`\`\`json\n${commandMatch[1]}\n\`\`\``;
const narratedParsed = parserContext.__ZSParse.parseToolCalls(narratedResponse);
check(
  narratedParsed.length === 1 && narratedParsed[0].tool === "list_commands",
  "progress narration before a fenced command must not break parsing"
);

console.log(`PASS static guard: manifest, assets, hooks, tokens, prompt (${promptWords} words), and parser`);
