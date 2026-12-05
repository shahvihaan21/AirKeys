(() => {
  const $ = selector => document.querySelector(selector);
  const state = { platform: localStorage.getItem("airkeys.receiver") || "", profiles: {}, busy: false, page: "overview", toastTimer: null };
  const pages = ["overview", "features", "activity"];
  const symbols = { onscreen: "⌨", clipboard: "▤", voice: "◉", emoji: "☺" };

  function toast(message, error = false) {
    const el = $("#toast"); el.textContent = message; el.className = "toast show" + (error ? " error" : "");
    clearTimeout(state.toastTimer); state.toastTimer = setTimeout(() => el.className = "toast", 3600);
  }
  const postMethods = new Set(["start_service", "stop_service", "send_clipboard"]);
  async function api(name) {
    if (window.pywebview && window.pywebview.api) {
      return await window.pywebview.api[name]();
    }
    const response = await fetch("/api/" + name, {
      method: postMethods.has(name) ? "POST" : "GET",
      headers: { "Accept": "application/json" }
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || "Server request failed (" + response.status + ")");
    return data;
  }
  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
  }
  function setPage(page) {
    state.page = page;
    pages.forEach(name => $("#" + name + "-page").classList.toggle("hidden", name !== page));
    document.querySelectorAll(".nav-item").forEach(button => button.classList.toggle("active", button.dataset.page === page));
    const labels = { overview: ["Overview", "Your laptop keyboard, connected to another device."], features: ["Features", "Platform-specific tools and practical guidance."], activity: ["Activity & diagnostics", "Live service logs and environment checks."] };
    $("#page-title").textContent = labels[page][0]; $("#page-subtitle").textContent = labels[page][1];
    if (page === "activity") loadLogs();
    if (page === "overview") refreshStatus();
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
    document.querySelectorAll(".nav-item").forEach(button => button.classList.remove("active"));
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
    $("#operation-state").textContent = label;
  }
  async function refreshStatus() {
    try {
      const status = await api("get_status");
      const visualState = status.connected ? "connected" : status.running ? "running" : "offline";
      const heroCard = $("#hero-card");
      if (heroCard) heroCard.dataset.state = visualState;
      const oledStatus = $("#oled-status");
      if (oledStatus) oledStatus.textContent = status.connected ? "PAIRED" : status.running ? "ADV" : "OFF";
      const badge = $("#service-badge");
      badge.className = "status-badge " + visualState;
      badge.innerHTML = "<i></i> " + (status.connected ? "CONNECTED" : status.running ? "ADVERTISING" : "OFFLINE");
      $("#service-heading").textContent = status.connected ? "Phone connected" : status.running ? "Waiting for receiver" : "AirKeys is stopped";
      $("#service-description").textContent = status.connected
        ? "Bluetooth HID is subscribed. Your laptop keyboard can send input to the receiver."
        : status.running ? "AirKeys is advertising. Pair or reconnect your phone in Bluetooth settings."
        : "Start the service to advertise this laptop as a Bluetooth keyboard.";
      $("#start-button").disabled = state.busy || status.running;
      $("#stop-button").disabled = state.busy || !status.running;
      $("#metric-receiver").textContent = state.platform || "Not selected";
      $("#metric-connection").textContent = status.connected ? "Connected" : status.running ? "Advertising" : "Not running";
      $("#metric-connection-detail").textContent = status.connected ? (status.subscriber || "BLE HID subscribed") : "BLE HID subscription";
      $("#metric-pid").textContent = status.pid ? "PID " + status.pid : "No active process";
      $("#metric-delivery").textContent = (status.reports_sent || 0) + " / " + (status.reports_failed || 0);
      $("#last-updated").textContent = "Updated " + new Date().toLocaleTimeString();
    } catch (error) { toast(error.message, true); }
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
  $("#refresh-button").addEventListener("click", refreshStatus);
  $("#reload-logs").addEventListener("click", loadLogs);
  $("#check-environment").addEventListener("click", checkEnvironment);
  document.querySelectorAll("[data-close-modal]").forEach(button => button.addEventListener("click", closeModal));
  document.addEventListener("keydown", event => { if (event.key === "Escape") closeModal(); });

  let initialized = false;
  async function init() {
    if (initialized) return;
    initialized = true;
    try {
      state.profiles = await api("get_profiles");
      $("#receiver").disabled = false;
      if (state.platform && state.profiles[state.platform]) chooseReceiver(state.platform);
      else showPicker();
      await refreshStatus();
      setInterval(() => { if (state.page === "overview" && !state.busy) refreshStatus(); }, 1800);
    } catch (error) { toast(error.message, true); }
  }

  window.addEventListener("pywebviewready", init);
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { if (!window.pywebview) init(); });
  } else if (!window.pywebview) {
    init();
  }
})();