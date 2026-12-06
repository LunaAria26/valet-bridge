// SPDX-License-Identifier: GPL-3.0-or-later
const SUPPORTED_HOSTS = ["gemini.google.com"];
const DEFAULT_AI_URL = "https://gemini.google.com/app";
const TARGET_STORAGE_KEY = "zsSelectedMcpTarget";
let targetBadgeGeneration = 0;


function renderTargetBadge(target) {
  document.getElementById("target-badge").textContent =
    target === "word" ? "Microsoft Word" : "VS Code";
}

function refreshTargetBadge() {
  const generation = targetBadgeGeneration;
  chrome.storage.local.get(TARGET_STORAGE_KEY, (stored) => {
    if (chrome.runtime.lastError) {
      console.error("[Valet Bridge] Could not load selected MCP target:", chrome.runtime.lastError);
      return;
    }
    if (generation !== targetBadgeGeneration) return;
    renderTargetBadge(stored && stored[TARGET_STORAGE_KEY]);
  });
}

function render(s) {
  const state = document.getElementById("state");
  const tools = document.getElementById("tools");
  const servers = document.getElementById("servers");
  const list = s.servers || [];
  const up = list.filter((x) => x.alive).length;
  const ok = s.connected && (s.mcpAlive || up > 0 || s.tools > 0);
  const dot = document.getElementById("dot");
  dot.className = "dot " + (!s.connected ? "bad" : ok ? "ok" : "warn");
  state.textContent = !s.connected
    ? "Bridge offline"
    : ok
      ? "Connected"
      : "MCP server not ready";
  const ver = document.getElementById("ver");
  const extVer = chrome.runtime.getManifest().version;
  ver.textContent = !s.connected ? `ext v${extVer}`
    : s.bridgeVersion ? `ext v${extVer} · bridge v${s.bridgeVersion}`
    : `ext v${extVer} · bridge old`;
  tools.textContent = s.connected ? `${s.tools || 0} tools` : "Open the Valet tray app";
  servers.textContent = s.connected
    ? list.map((x) => `${x.alive ? "●" : "○"} ${x.id} (${x.alive ? x.tools + " tools" : "down"})`).join("\n")
    : "";
}

function refresh() {
  chrome.runtime.sendMessage({ type: "status" }, (s) => s && render(s));
}

document.getElementById("reconnect").addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "reconnect" }, () => setTimeout(refresh, 600));
});
document.getElementById("restart").addEventListener("click", (e) => {
  const button = e.currentTarget;
  const label = button.querySelector("span");
  label.textContent = "Restarting…";
  button.setAttribute("aria-label", "Restarting the MCP server");
  chrome.runtime.sendMessage({ type: "restart_mcp" }, () => {
    label.textContent = "Restart";
    button.setAttribute("aria-label", "Restart the MCP server");
    setTimeout(refresh, 600);
  });
});
document.getElementById("resume").addEventListener("click", (e) => {
  // Resume the command the active AI tab is still sitting on. After a page
  // reload the reply is on screen but no loop is running, and the auto-resume
  // watchdog refuses it (stale "fresh turn" clock) - this asks explicitly.
  const button = e.currentTarget;
  const label = button.querySelector("span");
  const originalLabel = label.textContent;
  label.textContent = "Resuming…";
  button.setAttribute("aria-label", "Resuming the pending command in Gemini");
  chrome.tabs.query({}, (tabs) => {
    const active = tabs.find((t) => t.active && t.url && SUPPORTED_HOSTS.some((h) => t.url.includes(h)));
    const anySupported = active || tabs.find((t) => t.url && SUPPORTED_HOSTS.some((h) => t.url.includes(h)));
    if (!anySupported) {
      label.textContent = originalLabel;
      button.setAttribute("aria-label", "Resume the pending command in Gemini");
      return;
    }
    chrome.tabs.sendMessage(anySupported.id, { type: "zs-resume", force: true }, (r) => {
      label.textContent = r && r.ok ? "Resumed" : "Resume";
      button.setAttribute("aria-label", r && r.ok ? "Command resumed" : "Resume the pending command in Gemini");
      setTimeout(() => {
        label.textContent = originalLabel;
        button.setAttribute("aria-label", "Resume the pending command in Gemini");
      }, 1800);
    });
  });
});
document.getElementById("settings").addEventListener("click", () => {
  // Tries the in-page panel on an already-open supported AI tab first, so
  // opening it doesn't require a conversation to already be started there.
  chrome.tabs.query({}, (tabs) => {
    const active = tabs.find((t) => t.active && t.url && SUPPORTED_HOSTS.some((h) => t.url.includes(h)));
    const anySupported = active || tabs.find((t) => t.url && SUPPORTED_HOSTS.some((h) => t.url.includes(h)));
    if (anySupported) {
      chrome.tabs.sendMessage(anySupported.id, { type: "zs-open-menu" });
      chrome.tabs.update(anySupported.id, { active: true });
    } else {
      chrome.tabs.create({ url: DEFAULT_AI_URL });
    }
  });
});

const PERSONA_STORAGE_KEY = "zsPersonaEnabled";
const PERSONA_CUSTOM_STORAGE_KEY = "zsPersonaCustom";
let personaEnabled = true;
let personaCustomText = "";
let personaDraftDirty = false;
const personaInput = document.getElementById("persona-custom-input");
const personaCount = document.getElementById("persona-custom-count");
const personaSaveStatus = document.getElementById("persona-save-status");

function updatePersonaCount() {
  if (personaCount && personaInput) {
    personaCount.textContent = `${personaInput.value.length}/1200`;
  }
}

function renderPersona() {
  const on = personaEnabled !== false;
  const btn = document.getElementById("persona-toggle");
  const label = document.getElementById("persona-label");
  if (!btn) return;
  btn.setAttribute("aria-pressed", on ? "true" : "false");
  btn.setAttribute("aria-label", on ? "Persona mode on; applies to new chats" : "Persona mode off; applies to new chats");
  if (label) label.textContent = on ? (personaCustomText ? "Persona: On (custom)" : "Persona: On") : "Persona: Off";
}

function renderPersonaCustom(text) {
  personaCustomText = ZS.sanitizePersonaText(text);
  if (personaInput && !personaDraftDirty) {
    personaInput.value = personaCustomText;
    updatePersonaCount();
  }
  renderPersona();
}

function setPersonaStatus(message, isError = false) {
  if (!personaSaveStatus) return;
  personaSaveStatus.textContent = message;
  personaSaveStatus.setAttribute("aria-invalid", isError ? "true" : "false");
}

function savePersonaCustom(text) {
  const cleanText = ZS.sanitizePersonaText(text);
  try {
    chrome.storage.local.set({ [PERSONA_CUSTOM_STORAGE_KEY]: cleanText }, () => {
      if (chrome.runtime.lastError) {
        console.error("[Valet Bridge] Could not save custom persona:", chrome.runtime.lastError);
        setPersonaStatus("Tidak dapat menyimpan persona.", true);
        return;
      }
      personaCustomText = cleanText;
      personaDraftDirty = false;
      if (personaInput) personaInput.value = cleanText;
      updatePersonaCount();
      renderPersona();
      setPersonaStatus("Persona tersimpan.");
    });
  } catch (error) {
    console.error("[Valet Bridge] Could not save custom persona:", error);
    setPersonaStatus("Tidak dapat menyimpan persona.", true);
  }
}

chrome.storage.local.get([PERSONA_STORAGE_KEY, PERSONA_CUSTOM_STORAGE_KEY], (r) => {
  if (chrome.runtime.lastError) {
    console.error("[Valet Bridge] Could not load persona settings:", chrome.runtime.lastError);
    setPersonaStatus("Tidak dapat memuat pengaturan persona.", true);
    return;
  }
  personaEnabled = r && r[PERSONA_STORAGE_KEY] !== false;
  renderPersonaCustom(r && r[PERSONA_CUSTOM_STORAGE_KEY]);
});
const personaToggleBtn = document.getElementById("persona-toggle");
if (personaToggleBtn) {
  personaToggleBtn.addEventListener("click", () => {
    chrome.storage.local.get(PERSONA_STORAGE_KEY, (r) => {
      if (chrome.runtime.lastError) {
        console.error("[Valet Bridge] Could not read persona setting:", chrome.runtime.lastError);
        setPersonaStatus("Tidak dapat membaca pengaturan persona.", true);
        return;
      }
      const next = !(r && r[PERSONA_STORAGE_KEY] !== false);
      chrome.storage.local.set({ [PERSONA_STORAGE_KEY]: next }, () => {
        if (chrome.runtime.lastError) {
          console.error("[Valet Bridge] Could not save persona setting:", chrome.runtime.lastError);
          setPersonaStatus("Tidak dapat menyimpan pengaturan persona.", true);
          return;
        }
        personaEnabled = next;
        renderPersona();
      });
    });
  });
}
if (personaInput) {
  personaInput.addEventListener("input", () => {
    personaDraftDirty = true;
    updatePersonaCount();
    setPersonaStatus("Perubahan belum disimpan.");
  });
}
const personaSaveBtn = document.getElementById("persona-save");
if (personaSaveBtn && personaInput) {
  personaSaveBtn.addEventListener("click", () => savePersonaCustom(personaInput.value));
}
const personaClearBtn = document.getElementById("persona-clear");
if (personaClearBtn) {
  personaClearBtn.addEventListener("click", () => savePersonaCustom(""));
}
const liveViewBtn = document.getElementById("live-view");
if (liveViewBtn) {
  liveViewBtn.addEventListener("click", () => {
    chrome.tabs.create({ url: "http://127.0.0.1:18614/" });
  });
}

chrome.runtime.onMessage.addListener((msg) => {
  if (msg && msg.type === "zs-status") render(msg);
});
chrome.storage.onChanged.addListener((changes, areaName) => {
  if (areaName === "local" && changes[TARGET_STORAGE_KEY]) {
    targetBadgeGeneration += 1;
    renderTargetBadge(changes[TARGET_STORAGE_KEY].newValue);
  }
  if (areaName === "local" && changes[PERSONA_STORAGE_KEY]) {
    personaEnabled = changes[PERSONA_STORAGE_KEY].newValue !== false;
    renderPersona();
  }
  if (areaName === "local" && changes[PERSONA_CUSTOM_STORAGE_KEY]) {
    renderPersonaCustom(changes[PERSONA_CUSTOM_STORAGE_KEY].newValue);
  }
});
refreshTargetBadge();
refresh();
setInterval(refresh, 2000);
