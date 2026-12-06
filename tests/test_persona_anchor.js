"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..");
const configSource = fs.readFileSync(
  path.join(root, "valet-extension", "core", "config.js"),
  "utf8"
) + "\nglobalThis.__ZS = ZS;";
const configContext = {};
vm.runInNewContext(configSource, configContext, { timeout: 1000 });
const anchor = configContext.__ZS.resendLite();

assert(anchor.includes("as Sensei"));
assert(anchor.includes("saya"));
assert(anchor.includes("SAME language"));
assert(anchor.includes("commands in your replies really execute"));
assert(!/"command"\s*:/.test(anchor));

const neutralAnchor = configContext.__ZS.resendLite({ persona: false });
assert(!/\b(?:Sensei|saya|maid)\b/i.test(neutralAnchor));

const providerSource = fs.readFileSync(
  path.join(root, "valet-extension", "providers", "gemini.js"),
  "utf8"
);
assert.match(providerSource, /\bresendSystemEvery:\s*12\b/);
assert.match(providerSource, /\bsendCharBudget:\s*SEND_MAX_CHARS\s*-\s*2000\b/);

const mainSource = fs.readFileSync(
  path.join(root, "valet-extension", "core", "main.js"),
  "utf8"
);
const anchorIndex = mainSource.indexOf("toSend += ZS.resendLite(");
const fullResendIndex = mainSource.indexOf("toSend = withSysResend(toSend)", anchorIndex);
assert(anchorIndex !== -1, "tool result must append the compact persona anchor");
assert(fullResendIndex > anchorIndex, "compact anchor must precede the full resend rider");
assert(mainSource.includes('diag("loop.start", { base, sys: RESEND_SYS_EVERY })'));

console.log("PASS persona resend anchor invariants");
