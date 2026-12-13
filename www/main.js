(() => {
  const input = document.getElementById("chatbox");
  const mic = document.getElementById("MicBtn");
  const send = document.getElementById("ChatBtn");
  const status = document.getElementById("chat-status");
  const rings = document.querySelector(".rings-wrapper");
  const history = [];
  let busy = false, listening = false, speaking = false, speechId = 0;
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const recognition = Recognition ? new Recognition() : null;
  function bubble(text, role = "assistant", url) {
    const node = document.createElement("div");
    node.className = "status-bubble " + role;
    node.textContent = text;
    if (url) {
      const link = document.createElement("a");
      link.href = url; link.target = "_blank"; link.rel = "noopener noreferrer";
      link.textContent = " Open link"; link.style.color = "#00eaff";
      node.appendChild(link);
    }
    status.appendChild(node);
    while (status.children.length > 5) status.firstChild.remove();
  }
  function state() {
    mic.innerHTML = speaking || listening ? '<i class="bi bi-stop-fill"></i>' : '<i class="bi bi-mic"></i>';
    mic.style.color = speaking || listening ? "#ff3366" : "#00eaff";
    rings.classList.toggle("faded", speaking);
    send.disabled = busy;
  }
  function stop() {
    speechId++;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    speaking = false; state();
  }
  function speak(text) {
    if (!("speechSynthesis" in window)) return;
    stop();
    const id = speechId;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN"; utterance.rate = 0.95;
    utterance.onend = utterance.onerror = () => { if (id === speechId) { speaking = false; state(); } };
    speaking = true; state(); window.speechSynthesis.speak(utterance);
  }
  async function submit(value) {
    const query = value.trim();
    if (!query || busy) return;
    if (query.length > 2000) { bubble("Please use fewer than 2001 characters."); return; }
    stop(); busy = true; state(); input.value = ""; bubble(query, "user");
    try {
      const response = await fetch("/api/chat", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({query, history:history.slice(-6)})});
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Request failed.");
      bubble(data.reply, "assistant", data.url);
      history.push({role:"user",text:query},{role:"model",text:data.reply.slice(0,4000)});
      if (history.length > 6) history.splice(0,history.length-6);
      speak(data.reply);
    } catch (error) { bubble(error.message || "Connection failed."); }
    finally { busy = false; state(); }
  }
  send.onclick = () => submit(input.value);
  input.addEventListener("keydown", e => { if (e.key === "Enter") submit(input.value); });
  if (recognition) {
    recognition.lang = "en-IN"; recognition.interimResults = false;
    recognition.onstart = () => { listening = true; state(); bubble("Listening..."); };
    recognition.onend = () => { listening = false; state(); };
    recognition.onerror = e => bubble("Microphone: " + e.error + ". You can type instead.");
    recognition.onresult = e => submit(e.results[0][0].transcript);
  }
  mic.onclick = () => {
    if (speaking) { stop(); return; }
    if (listening) { recognition.abort(); return; }
    if (busy) return;
    if (!recognition) { bubble("Voice recognition is unavailable in this browser. Try Chrome or type a message."); return; }
    try { recognition.start(); } catch { bubble("Could not start microphone."); }
  };
  state();
})();
