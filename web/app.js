const idLabel = document.getElementById('idLabel');
const clockEl = document.getElementById('clock');
const chatLog = document.getElementById('chatLog');
const textInput = document.getElementById('textInput');
const micBtn = document.getElementById('micBtn');
const sendBtn = document.getElementById('sendBtn');
const personaJarvisBtn = document.getElementById('personaJarvisBtn');
const personaUltronBtn = document.getElementById('personaUltronBtn');
const coreLabel = document.getElementById('coreLabel');

function tickClock(){
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  clockEl.textContent = `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}
setInterval(tickClock, 1000);
tickClock();

function addBubble(text, sender){
  const bubble = document.createElement('div');
  bubble.className = `bubble ${sender}`;
  bubble.textContent = text;
  chatLog.appendChild(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function applyPersona(persona){
  idLabel.textContent = persona.toUpperCase();
  personaJarvisBtn.classList.toggle('active', persona === 'jarvis');
  personaUltronBtn.classList.toggle('active', persona === 'ultron');
  document.body.classList.toggle('ultron', persona === 'ultron');
}

async function sendText(){
  const text = textInput.value.trim();
  if(!text) return;
  addBubble(text, 'user');
  textInput.value = '';
  coreLabel.textContent = 'Düşünüyor…';
  const result = await window.pywebview.api.send_text(text);
  addBubble(result.reply, 'jarvis');
  applyPersona(result.persona);
  coreLabel.textContent = 'Hazır, komutunu bekliyorum.';
}

sendBtn.addEventListener('click', sendText);
textInput.addEventListener('keydown', (event) => {
  if(event.key === 'Enter') sendText();
});

window.addEventListener('pywebviewready', async () => {
  const persona = await window.pywebview.api.get_persona();
  applyPersona(persona);
});

let recording = false;
micBtn.addEventListener('click', async () => {
  if(!recording){
    recording = true;
    micBtn.classList.add('active');
    coreLabel.textContent = 'Dinliyorum…';
    try{
      const result = await window.pywebview.api.start_recording();
      if(!result || !result.ok){
        recording = false;
        micBtn.classList.remove('active');
        coreLabel.textContent = 'Mikrofon kullanılamıyor, yazarak devam edebilirsin.';
        setTimeout(() => { coreLabel.textContent = 'Hazır, komutunu bekliyorum.'; }, 2000);
      }
    } catch (err) {
      recording = false;
      micBtn.classList.remove('active');
      coreLabel.textContent = 'Mikrofon kullanılamıyor, yazarak devam edebilirsin.';
      setTimeout(() => { coreLabel.textContent = 'Hazır, komutunu bekliyorum.'; }, 2000);
    }
  } else {
    recording = false;
    micBtn.classList.remove('active');
    coreLabel.textContent = 'Düşünüyor…';
    const result = await window.pywebview.api.stop_recording();
    if(result.transcript) addBubble(result.transcript, 'user');
    addBubble(result.reply, 'jarvis');
    applyPersona(result.persona);
    coreLabel.textContent = 'Hazır, komutunu bekliyorum.';
  }
});

personaJarvisBtn.addEventListener('click', async () => {
  const result = await window.pywebview.api.send_text("jarvis'e geç");
  addBubble(result.reply, 'jarvis');
  applyPersona(result.persona);
});
personaUltronBtn.addEventListener('click', async () => {
  const result = await window.pywebview.api.send_text("ultron'a geç");
  addBubble(result.reply, 'jarvis');
  applyPersona(result.persona);
});
