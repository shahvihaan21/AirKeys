(() => {
  const $ = selector => document.querySelector(selector);
  const state = { platform: localStorage.getItem("airkeys.receiver") || "", userName: localStorage.getItem("airkeys.userName") || "", profiles: {}, busy: false, page: "overview", toastTimer: null, phoneOnly: false, phoneOnlyBusy: false, refreshing: false, pollTimer: null, devices: [] };
  const pages = ["overview", "devices", "features", "activity"];
  const symbols = { onscreen: "⌨", clipboard: "▤", voice: "◉", emoji: "☺" };
  function toast(message, error = false) {
    const el = $("#toast"); el.textContent = message; el.className = "toast show" + (error ? " error" : "");
    clearTimeout(state.toastTimer); state.toastTimer = setTimeout(() => el.className = "toast", 3600);
  }
  const postMethods = new Set(["start_service", "stop_service", "send_clipboard", "enable_phone_only_mode", "disable_phone_only_mode", "rename_device"]);
  async function api(name, payload = null) {
    const response = await fetch("/api/" + name, {
      method: postMethods.has(name) ? "POST" : "GET",
      headers: { "Accept": "application/json", ...(payload ? { "Content-Type": "application/json" } : {}) },
      body: payload ? JSON.stringify(payload) : undefined
    });
    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error("AirKeys returned an unreadable response. Refresh the Control Center and try again.");
    }
    if (!response.ok) throw new Error(data.message || "Server request failed (" + response.status + ")");
    return data;
  }
  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  }
  function updateGreeting() {
    const name = state.userName || "there";
    const workspace = document.querySelector(".side-label");
    if (workspace && workspace.tagName !== "LABEL") workspace.textContent = name.toUpperCase() + "'S WORKSPACE";
    if (state.page === "overview") $("#page-title").textContent = "Welcome back, " + name + " 👋";
  }
  function ensureUserName() {
    if (state.userName) { updateGreeting(); return Promise.resolve(); }
    const overlay = $("#name-onboarding");
    const form = $("#name-form");
    const input = $("#user-name");
    overlay.classList.remove("hidden");
    requestAnimationFrame(() => input.focus());
    return new Promise(resolve => {
      form.addEventListener("submit", event => {
        event.preventDefault();
        const name = input.value.trim().replace(/\s+/g, " ").slice(0, 32);
        if (!name) { input.focus(); return; }
        state.userName = name;
        localStorage.setItem("airkeys.userName", name);
        overlay.classList.add("hidden");
        updateGreeting();
        resolve();
      }, { once: true });
    });
  }
  function setPage(page) {
    if (!pages.includes(page)) return;
    state.page = page;
    pages.forEach(name => $("#" + name + "-page").classList.toggle("hidden", name !== page));
    document.querySelectorAll(".nav-item").forEach(button => {
      const active = button.dataset.page === page;
      button.classList.toggle("active", active);
      if (active) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    const labels = { overview: ["Welcome back, " + (state.userName || "there") + " 👋", "Your laptop keyboard, connected to another device."], devices: ["Device manager", "Monitor and rename phones connected to AirKeys simultaneously."], features: ["Features", "Platform-specific tools and practical guidance."], activity: ["Activity & diagnostics", "Live service logs and environment checks."] };
    $("#page-title").textContent = labels[page][0]; $("#page-subtitle").textContent = labels[page][1];
    if (page === "activity") loadLogs();
    if (page === "overview" || page === "devices") refreshStatus({ notify: false });
  }
  function chooseReceiver(platform) {
    state.platform = platform; localStorage.setItem("airkeys.receiver", platform);
    $("#receiver").value = platform; $("#receiver").disabled = false;
    $("#receiver-picker").classList.add("hidden");
    $("#features-heading").textContent = platform + " features";
    renderFeatures(); $("#metric-receiver").textContent = platform;
    setPage("overview");
  }
  function showPicker() {
    $("#receiver-picker").classList.remove("hidden");
    pages.forEach(name => $("#" + name + "-page").classList.add("hidden"));
    $("#page-title").textContent = "Choose your receiver"; $("#page-subtitle").textContent = "Select the device receiving keyboard input.";
    document.querySelectorAll(".nav-item").forEach(button => {
      button.classList.remove("active");
      button.removeAttribute("aria-current");
    });
  }
  function openModal(title, content) {
    $("#modal-title").textContent = title || "AirKeys help";
    $("#modal-content").textContent = content || "No additional instructions are available.";
    $("#modal").classList.remove("hidden");
  }
  function closeModal() { $("#modal").classList.add("hidden"); }
  function renderFeatures() {
    const features = state.profiles[state.platform] || [];
    $("#feature-grid").innerHTML = features.map(feature =>
      '<article class="feature-card panel"><span class="feature-symbol">' + (symbols[feature.id] || "•") +
      '</span><h4>' + escapeHtml(feature.title) + '</h4><p>' + escapeHtml(feature.description) +
      '</p><button class="button ' + (feature.id === "clipboard" ? "primary" : "secondary") +
      '" data-feature="' + escapeHtml(feature.id) + '">' + escapeHtml(feature.button) + '</button></article>'
    ).join("");
    $("#feature-grid").querySelectorAll("[data-feature]").forEach(button => button.addEventListener("click", () => {
      const feature = features.find(item => item.id === button.dataset.feature);
      if (!feature) return;
      if (feature.id === "clipboard") sendClipboard();
      else openModal(feature.help_title, feature.help_text);
    }));
  }
  function setBusy(busy, label = "") {
    state.busy = busy; $("#start-button").disabled = busy; $("#stop-button").disabled = busy;
    const phoneOnlyButton = $("#phone-only-toggle");
    if (phoneOnlyButton && busy) phoneOnlyButton.disabled = true;
    $("#operation-state").textContent = label;
  }
  function renderDevices(devices) {
    state.devices = Array.isArray(devices) ? devices : [];
    const count = state.devices.length;
    const countLabel = $("#device-count");
    if (countLabel) countLabel.textContent = count + " connected";
    const grid = $("#device-grid");
    if (!grid) return;
    if (!count) {
      grid.innerHTML = '<div class="device-empty panel"><strong>No phones connected yet</strong><p>Start AirKeys, then pair each phone with this laptop from that phone\'s Bluetooth settings. Keep AirKeys running while pairing additional phones.</p></div>';
      return;
    }
    grid.innerHTML = state.devices.map(device => {
      const id = String(device.id || "");
      const alias = String(device.alias || device.name || "Connected device");
      const tail = id.length > 42 ? "…" + id.slice(-38) : id;
      return '<article class="device-card panel"><div class="device-card-top"><span class="device-icon">⌁</span><span class="device-connected"><i></i> CONNECTED</span></div><div class="eyebrow">BLUETOOTH LE · HID</div><h4>' + escapeHtml(alias) + '</h4><p>' + escapeHtml(device.name || "Paired Bluetooth host") + '</p><code title="' + escapeHtml(id) + '">' + escapeHtml(tail) + '</code><button class="button secondary" data-rename-device="' + escapeHtml(id) + '">Rename device</button></article>';
    }).join("");
    grid.querySelectorAll("[data-rename-device]").forEach(button => button.addEventListener("click", async () => {
      const device = state.devices.find(item => item.id === button.dataset.renameDevice);
      if (!device) return;
      const alias = window.prompt("Choose a name for this device (1–32 characters):", device.alias || device.name || "Phone");
      if (alias === null) return;
      try {
        const result = await api("rename_device", { device_id: device.id, alias });
        toast(result.message || (result.ok ? "Device renamed." : "Could not rename device."), !result.ok);
        if (result.ok) await refreshStatus();
      } catch (error) { toast(error.message, true); }
    }));
  }

  async function refreshStatus({ notify = true } = {}) {
    if (state.refreshing) return;
    state.refreshing = true;
    try {
      const status = await api("get_status");
      renderDevices(status.devices || []);
      const connectedDevices = Array.isArray(status.devices) ? status.devices : [];
      const visualState = status.connected ? "connected" : status.running ? "running" : "offline";
      const heroCard = $("#hero-card");
      if (heroCard) heroCard.dataset.state = visualState;
      const oledStatus = $("#oled-status");
      if (oledStatus) oledStatus.textContent = status.connected ? "PAIRED" : status.running ? "ADV" : "OFF";
      const badge = $("#service-badge");
      badge.className = "status-badge " + visualState;
      badge.innerHTML = "<i></i> " + (status.connected ? "CONNECTED" : status.running ? "ADVERTISING" : "OFFLINE");
      $("#service-heading").textContent = status.connected ? (connectedDevices.length === 1 ? "Phone connected" : connectedDevices.length + " devices connected") : status.running ? "Waiting for receiver" : "AirKeys is stopped";
      $("#service-description").textContent = status.connected
        ? "Bluetooth HID is subscribed. Your laptop keyboard is broadcasting input to all connected devices."
        : status.running ? "AirKeys is advertising. Pair or reconnect your phone in Bluetooth settings."
        : "Start the service to advertise this laptop as a Bluetooth keyboard.";
      $("#start-button").disabled = state.busy || status.running;
      $("#stop-button").disabled = state.busy || !status.running;
      $("#metric-receiver").textContent = state.platform || "Not selected";
      $("#metric-connection").textContent = status.connected ? "Connected" : status.running ? "Advertising" : "Not running";
      const deviceAlias = connectedDevices.length === 1 ? connectedDevices[0].alias : connectedDevices.length > 1 ? connectedDevices.length + " devices" : "";
      $("#metric-device-alias").textContent = deviceAlias;
      $(".bluetooth-card").dataset.connected = String(!!status.connected);
      $("#metric-connection-detail").textContent = status.connected
        ? (deviceAlias ? "Bluetooth LE · " + deviceAlias : "BLE HID subscribed")
        : "BLE HID subscription";
      $("#metric-pid").textContent = status.pid ? "PID " + status.pid : "No active process";
      $("#metric-delivery").textContent = (status.reports_sent || 0) + " / " + (status.reports_failed || 0);
      state.phoneOnly = !!status.phone_only_enabled;
      const phoneOnlyButton = $("#phone-only-toggle");
      const phoneOnlyCard = $("#phone-only-card");
      if (phoneOnlyButton && phoneOnlyCard) {
        phoneOnlyCard.dataset.enabled = String(state.phoneOnly);
        phoneOnlyButton.textContent = state.phoneOnly ? "Disable mode" : "Enable mode";
        phoneOnlyButton.className = "button " + (state.phoneOnly ? "primary" : "secondary");
        phoneOnlyButton.disabled = state.busy || state.phoneOnlyBusy || !status.running || !status.connected || !status.phone_only_supported || (!state.phoneOnly && !status.forwarding);
        $("#phone-only-status").textContent = state.phoneOnly ? "ON · PHONE ONLY" : "OFF";
        $("#phone-only-description").textContent = state.phoneOnly
          ? "Windows apps are not receiving your physical keystrokes. AirKeys is forwarding them to your connected phone."
          : "Send typing to your connected device(s) without also typing into Windows apps.";
        $("#phone-only-hint").textContent = !status.phone_only_supported
          ? "This Windows session could not initialise the keyboard hook."
          : !status.connected ? "Connect your phone to enable this mode."
          : !status.forwarding && !state.phoneOnly ? "Resume BLE forwarding with F12 before enabling this mode."
          : "Emergency unlock: press F12. Disconnecting or stopping AirKeys restores laptop typing.";
      }
      $("#last-updated").textContent = "Updated " + new Date().toLocaleTimeString();
    } catch (error) {
      $("#last-updated").textContent = "Status unavailable";
      if (notify) toast(error.message, true);
    } finally {
      state.refreshing = false;
    }
  }
  async function serviceAction(method, label) {
    if (state.busy) return;
    setBusy(true, label);
    try {
      const result = await api(method);
      toast(result.message || (result.ok ? "Operation completed." : "Operation failed."), !result.ok);
    } catch (error) { toast(error.message, true); }
    finally { setBusy(false); await refreshStatus(); }
  }
  async function togglePhoneOnlyMode() {
    if (state.busy) return;
    const method = state.phoneOnly ? "disable_phone_only_mode" : "enable_phone_only_mode";
    state.phoneOnlyBusy = true;
    const button = $("#phone-only-toggle");
    if (button) button.disabled = true;
    try {
      const result = await api(method);
      toast(result.message || (result.ok ? "Phone-only Mode request sent." : "Could not change Phone-only Mode."), !result.ok);
    } catch (error) {
      toast(error.message, true);
    } finally {
      state.phoneOnlyBusy = false;
      await refreshStatus({ notify: true });
    }
  }
  async function sendClipboard() {
    try { const result = await api("send_clipboard"); toast(result.message, !result.ok); }
    catch (error) { toast(error.message, true); }
  }
  async function loadLogs() {
    try { $("#log-content").textContent = await api("get_logs"); }
    catch (error) { $("#log-content").textContent = error.message; }
  }
  async function checkEnvironment() {
    $("#environment-result").textContent = "Checking…";
    try {
      const result = await api("check_environment");
      $("#environment-result").textContent = result.ok ? "All required dependencies detected." : result.problems.join(" · ");
      toast(result.ok ? "Environment check passed." : result.problems.join("\n"), !result.ok);
    } catch (error) { $("#environment-result").textContent = error.message; }
  }

  document.querySelectorAll(".nav-item").forEach(button => button.addEventListener("click", () => setPage(button.dataset.page)));
  document.querySelectorAll("[data-receiver]").forEach(button => button.addEventListener("click", () => chooseReceiver(button.dataset.receiver)));
  $("#receiver").addEventListener("change", event => chooseReceiver(event.target.value));
  $("#start-button").addEventListener("click", () => serviceAction("start_service", "Starting service…"));
  $("#stop-button").addEventListener("click", () => serviceAction("stop_service", "Stopping service…"));
  $("#phone-only-toggle").addEventListener("click", togglePhoneOnlyMode);
  $("#refresh-button").addEventListener("click", () => refreshStatus({ notify: true }));
  $("#reload-logs").addEventListener("click", loadLogs);
  $("#check-environment").addEventListener("click", checkEnvironment);
  document.querySelectorAll("[data-close-modal]").forEach(button => button.addEventListener("click", closeModal));
  document.addEventListener("keydown", event => { if (event.key === "Escape") closeModal(); });

  let initialized = false;
  async function init() {
    if (initialized) return;
    initialized = true;
    try {
      await ensureUserName();
      state.profiles = await api("get_profiles");
      $("#receiver").disabled = false;
      if (state.platform && state.profiles[state.platform]) chooseReceiver(state.platform);
      else showPicker();
      await refreshStatus({ notify: true });
      state.pollTimer = setInterval(() => {
        if ((state.page === "overview" || state.page === "devices") && !state.busy && !state.phoneOnlyBusy) {
          refreshStatus({ notify: false });
        }
      }, 5000);
    } catch (error) { toast(error.message, true); }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})();