const $ = id => document.getElementById(id);
const idLabel = $('idLabel');
const clockEl = $('clock');
const chatLog = $('chatLog');
const textInput = $('textInput');
const micBtn = $('micBtn');
const sendBtn = $('sendBtn');
const personaJarvisBtn = $('personaJarvisBtn');
const personaUltronBtn = $('personaUltronBtn');
const coreLabel = $('coreLabel');

const LABELS = {
  idle: 'Hazır, komutunu bekliyorum.',
  listening: 'Dinliyorum… kapatmak için mikrofona bas.',
  thinking: 'Düşünüyor…',
  speaking: 'Konuşuyor…',
  error: 'Bir sorun oluştu.',
  standby: 'Beklemede. "Jarvis" diyerek seslen.',
  off: 'Mikrofon kapalı. Açmak için mikrofona bas.',
};
const MIC_FAILED = 'Mikrofon kullanılamıyor, yazarak devam edebilirsin.';
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

function tickClock(){
  clockEl.textContent = new Date().toLocaleTimeString('tr-TR', { hour12: false });
}
setInterval(tickClock, 1000);
tickClock();

// Her yeni durum bir öncekine ait bekleyen döngüleri geçersiz kılar.
let modeId = 0;
function setMode(mode, label = LABELS[mode]){
  document.body.dataset.mode = mode;
  coreLabel.textContent = label;
  Orb.setMode(mode);
  return ++modeId;
}

let busy = false;
let conversing = false; // sürekli diyalog açık
let stopping = false;   // diyalog kapatıldı, son adımı bitiyor
function refreshButtons(){
  const occupied = busy || stopping;
  for(const btn of [sendBtn, personaJarvisBtn, personaUltronBtn]) btn.disabled = occupied;
  micBtn.disabled = stopping;
  micBtn.setAttribute('aria-label', conversing || busy ? 'Durdur' : 'Mikrofon');
  micBtn.classList.toggle('active', conversing);
  micBtn.setAttribute('aria-pressed', conversing);
}
function setBusy(value){
  busy = value;
  refreshButtons();
}

/* ---- sohbet balonları ---- */
function scrollDown(){ chatLog.scrollTop = chatLog.scrollHeight; }

function addBubble(text, sender){
  const bubble = document.createElement('div');
  bubble.className = `bubble ${sender}`;
  bubble.textContent = text;
  chatLog.appendChild(bubble);
  scrollDown();
  return bubble;
}

function addPending(){
  const bubble = addBubble('', 'jarvis pending');
  bubble.innerHTML = '<i></i><i></i><i></i>';
  return bubble;
}

async function typeReply(text, failed){
  const bubble = addBubble('', failed ? 'jarvis error' : 'jarvis');
  if(!Orb.calm){
    bubble.classList.add('typing');
    // Uzun yanıtlar da en fazla ~2 saniyede yazılır.
    const step = Math.max(1, Math.ceil(text.length / 110));
    for(let i = step; i < text.length; i += step){
      bubble.textContent = text.slice(0, i);
      scrollDown();
      await sleep(18);
    }
    bubble.classList.remove('typing');
  }
  bubble.textContent = text;
  scrollDown();
}

/* ---- kimlik ---- */
let currentPersona = 'jarvis';
function applyPersona(persona, animate = true){
  if(persona !== currentPersona && animate){
    document.body.classList.add('glitch');
    setTimeout(() => document.body.classList.remove('glitch'), 520);
  }
  currentPersona = persona;
  idLabel.textContent = persona.toUpperCase();
  personaJarvisBtn.classList.toggle('active', persona === 'jarvis');
  personaUltronBtn.classList.toggle('active', persona === 'ultron');
  document.body.classList.toggle('ultron', persona === 'ultron');
  Orb.setPersona(persona);
}

/* ---- komut akışı ---- */
async function followVoice(){
  const id = setMode('idle', conversing ? 'Yanıt hazırlanıyor…' : LABELS.idle);
  while(id === modeId || document.body.dataset.mode === 'speaking'){
    const voice = await window.pywebview.api.get_voice_state();
    const mode = document.body.dataset.mode;
    if(mode !== 'idle' && mode !== 'speaking') return;
    if(!voice.active){
      if(mode === 'speaking') setMode('idle');
      return;
    }
    if(voice.playing && mode === 'idle') setMode('speaking');
    await sleep(120);
  }
}

// request: {persona, reply, transcript?, ok?} döndüren bir API çağrısı
// quiet: beklemede duyulanlar için ekranda "düşünüyor" gösterilmez
async function runCommand(request, quiet = false){
  setBusy(true);
  if(!quiet) setMode('thinking');
  const pending = quiet ? null : addPending();
  let result;
  try{
    result = await request();
  } catch (err) {
    result = { persona: currentPersona, reply: `Bir hata oluştu: ${err.message || err}`, ok: false };
  }
  if(pending) pending.remove();
  if(result.skipped){
    setBusy(false);
    return result;
  }
  if(result.transcript) addBubble(result.transcript, 'user');
  applyPersona(result.persona);

  if(result.need_key) showKeyForm();
  const failed = result.ok === false;
  typeReply(result.reply, failed);
  setBusy(false);
  showVoice(failed);
  return result;
}

async function showVoice(failed){
  if(failed){
    const id = setMode('error');
    await sleep(1400);
    if(id !== modeId) return;
  }
  followVoice();
}

function submitText(text){
  if(!conversing){
    runCommand(() => window.pywebview.api.send_text(text));
    return;
  }
  // Dinlemeyi böl; döngü yazılanı cevaplayıp dinlemeye döner.
  typedText = text;
  window.pywebview.api.cancel_recording();
}

function sendText(){
  const text = textInput.value.trim();
  if(!text || busy || stopping || typedText !== null) return;
  addBubble(text, 'user');
  textInput.value = '';
  submitText(text);
}

sendBtn.addEventListener('click', sendText);
textInput.addEventListener('keydown', (event) => {
  if(event.key === 'Enter') sendText();
});

function switchPersona(phrase){
  if(busy || stopping || typedText !== null) return;
  submitText(phrase);
}
personaJarvisBtn.addEventListener('click', () => switchPersona("jarvis'e geç"));
personaUltronBtn.addEventListener('click', () => switchPersona("ultron'a geç"));

/* ---- mikrofon: sürekli diyalog ---- */
async function followMic(id){
  while(id === modeId){
    Orb.setLevel(await window.pywebview.api.get_mic_level());
    await sleep(70);
  }
}

// Bekleme işleri Python tarafında yapılır: pencere arkadayken tarayıcı
// zamanlayıcıları yavaşladığı için burada sleep() ile beklenmez.
let typedText = null; // mikrofon açıkken yazılan mesaj
let standby = false;  // yalnızca "Jarvis" denince cevap verir

async function nextTurn(api){
  const id = setMode(standby ? 'idle' : 'listening', standby ? LABELS.standby : LABELS.listening);
  const started = await window.pywebview.api.start_recording();
  if(!started || !started.ok) throw new Error(MIC_FAILED);
  if(!standby) followMic(id);
  const heard = conversing && typedText === null ? await api.wait_for_utterance() : 'cancelled';
  if(conversing && typedText === null && heard === 'speech'){
    return runCommand(() => window.pywebview.api.stop_recording(true), standby);
  }
  await api.cancel_recording();
  if(heard === 'timeout'){
    await api.enter_standby();
    standby = true;
  }
  return { skipped: true };
}

function answerTyped(){
  const text = typedText;
  typedText = null;
  return runCommand(() => window.pywebview.api.send_text(text));
}

async function converse(){
  const api = window.pywebview.api;
  let ending = LABELS.off;
  let failed = false;
  conversing = true;
  standby = false;
  refreshButtons();
  try{
    await api.start_conversation();
    while(conversing){
      let result = typedText === null ? await nextTurn(api) : await answerTyped();
      if(!result.skipped) standby = false;
      // Jarvis konuşurken sözü kesildikçe yeni söz hemen cevaplanır.
      while(conversing && !result.skipped){
        if(result.end) standby = true;
        if(await api.listen_while_speaking() !== 'interrupted') break;
        standby = false;
        result = await runCommand(() => api.answer_interruption());
      }
    }
  } catch (err) {
    console.error(err);
    failed = true;
    ending = err.message === MIC_FAILED ? MIC_FAILED : LABELS.error;
  } finally {
    await api.cancel_recording(); // mikrofonlar gerçekten kapansın
    conversing = false;
    stopping = false;
    typedText = null;
    refreshButtons();
    if(failed || ['listening', 'idle'].includes(document.body.dataset.mode)) setMode('idle', ending);
  }
}

function stopConversation(){
  conversing = false;
  stopping = true;
  refreshButtons();
  window.pywebview.api.cancel_recording();
  window.pywebview.api.stop_speaking();
}

micBtn.addEventListener('click', () => {
  if(conversing) stopConversation();
  else if(busy) window.pywebview.api.stop_speaking(); // yazılı komutla süren işi durdur
  else if(!stopping) converse();
});

/* ---- canlı izleme ---- */
const statsEl = $('stats');
const watchBar = $('watchBar');
const liveBtn = $('liveBtn');
const livePanel = $('livePanel');
const liveSteps = $('liveSteps');
const WATCH_NAMES = { screen: 'Ekran', camera: 'Kamera' };
const MAX_STEPS = 40;
let lastEvent = 0;
let lastImage = 0;

function showHealth(health){
  if(health.cpu === undefined) return;
  const items = [['CPU', `%${health.cpu}`, health.cpu >= 97], ['RAM', `%${health.ram}`, health.ram >= 92]];
  if(health.gpu !== undefined) items.push(['GPU', `%${health.gpu} ${health.gpu_temp}°`, health.gpu_temp >= 85]);
  for(const disk of health.disks || []) items.push([disk.name, `${disk.free_gb} GB`, disk.free_percent < 5]);
  statsEl.replaceChildren(...items.map(([name, value, high]) => {
    const item = document.createElement('span');
    item.className = high ? 'stat high' : 'stat';
    const strong = document.createElement('b');
    strong.textContent = value;
    item.append(`${name} `, strong);
    return item;
  }));
}

function showWatches(watches){
  watchBar.hidden = !watches.length;
  $('watchText').textContent = watches.map(w => `${WATCH_NAMES[w.source]} izleniyor: ${w.what}`).join(' · ');
}

function showImage(image){
  lastImage = image.id;
  $('liveView').hidden = false;
  $('liveImage').src = image.src;
  $('liveCaption').textContent = `${image.label} · ${image.time}`;
  const mark = $('liveMark');
  mark.hidden = !image.mark;
  if(image.mark){
    mark.style.left = `${image.mark[0] * 100}%`;
    mark.style.top = `${image.mark[1] * 100}%`;
  }
}

function showEvent(event){
  lastEvent = event.id;
  const step = document.createElement('li');
  step.className = event.kind;
  step.textContent = `${event.time}  ${event.text}`;
  liveSteps.prepend(step);
  while(liveSteps.children.length > MAX_STEPS) liveSteps.lastChild.remove();
  if(event.kind === 'alert') addBubble(event.text, 'jarvis alert');
}

async function followLive(){
  for(;;){
    try{
      // Panel kapalıyken görüntü taşınmaz; açılınca sonuncusu gelir.
      const imageId = livePanel.hidden ? Number.MAX_SAFE_INTEGER : lastImage;
      const live = await window.pywebview.api.get_live(lastEvent, imageId);
      showHealth(live.health);
      showWatches(live.watches);
      live.events.forEach(showEvent);
      if(live.image) showImage(live.image);
      $('liveMic').textContent = live.microphone ? `Mikrofon: ${live.microphone}` : '';
    } catch (err) {
      console.error(err);
    }
    await sleep(1000);
  }
}

liveBtn.addEventListener('click', () => {
  livePanel.hidden = !livePanel.hidden;
  document.body.classList.toggle('live', !livePanel.hidden);
  liveBtn.setAttribute('aria-pressed', !livePanel.hidden);
});
$('watchStopBtn').addEventListener('click', () => window.pywebview.api.stop_watch());

/* ---- API anahtarı ---- */
const keyForm = $('keyForm');
const keyInput = $('keyInput');
const keySaveBtn = $('keySaveBtn');

function showKeyForm(){
  keyForm.hidden = false;
  keyInput.focus();
}

keyForm.addEventListener('submit', async event => {
  event.preventDefault();
  if(!keyInput.value.trim()) return;
  keySaveBtn.disabled = true;
  $('keyMessage').textContent = 'Anahtar deneniyor…';
  let problem;
  try{
    problem = await window.pywebview.api.save_api_key(keyInput.value);
  } catch (err) {
    problem = `Kaydedilemedi: ${err.message || err}`;
  }
  keySaveBtn.disabled = false;
  $('keyMessage').textContent = problem;
  if(problem) return;
  keyInput.value = '';
  keyForm.hidden = true;
  typeReply('Anahtar kaydedildi, hazırım.', false);
  textInput.focus();
  if(!conversing && !busy && await window.pywebview.api.get_auto_listen()) converse();
});

/* ---- açılış ve görünürlük ---- */
window.setHudVisible = visible => {
  document.body.classList.toggle('paused', !visible);
  Orb.setVisible(visible);
};

setTimeout(() => document.body.classList.remove('booting'), Orb.bootMs + 200);

window.addEventListener('pywebviewready', async () => {
  applyPersona(await window.pywebview.api.get_persona(), false);
  followLive();
  const notice = await window.pywebview.api.get_startup_notice();
  await sleep(Orb.bootMs);
  textInput.focus();
  if(notice){
    typeReply(notice, true);
    showKeyForm();
  }
  if(!conversing && !busy && await window.pywebview.api.get_auto_listen()) converse();
});
