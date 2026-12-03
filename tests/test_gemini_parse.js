"use strict";

const fs = require("fs");
const path = require("path");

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
    "SKIP Gemini provider assertions: no tests/fixtures/gemini-*.html fixture. " +
    "Add a saved DOM containing user-query, model-response with separate " +
    "message-content/model-thoughts, the .ql-editor composer, and #zs-root."
  );
  process.exit(0);
}

throw new Error(
  `Found ${fixtures[0]}, but provider DOM assertions are not implemented yet; ` +
  "complete them against the saved fixture before treating this test as passed."
);
