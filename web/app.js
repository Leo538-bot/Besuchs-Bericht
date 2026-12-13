'use strict';
const $ = id => document.getElementById(id);
const input = $('answer');
const log = $('log');
const stack = [];
let cfg, state, busy = '', recorder = null, play = null, voice = false, saved = false;
function el(tag, text, cls) {
  const item = document.createElement(tag);
  if (text) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}
function icon(name) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const use = document.createElementNS(node.namespaceURI, 'use');
  use.setAttribute('href', '#' + name);
  node.append(use);
  return node;
}
function message(text = '') {
  $('error').textContent = text;
  $('error').hidden = !text;
}
async function request(path, data, binary = false) {
  const opts = data instanceof Blob ? {method:'POST', body:data} :
    data ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)} : {};
  let res;
  try { res = await fetch('/api/' + path, opts); }
  catch { throw new Error('Lokale App nicht erreichbar. Bitte das Startfenster prüfen.'); }
  if (!res.ok) throw new Error((await res.json()).error || 'Anfrage fehlgeschlagen.');
  return binary ? res.blob() : res.json();
}
function controls() {
  const locked = Boolean(busy || recorder);
  input.disabled = locked;
  $('submit').disabled = locked || !input.value.trim();
  $('record').disabled = !!busy || !cfg.stt || !!input.value.trim();
  $('record').classList.toggle('live', !!recorder);
  $('record').querySelector('span').textContent = recorder ? 'Stopp & senden' : 'Aufnehmen';
  $('record').title = !cfg.stt ? 'Whisper deaktiviert' : input.value.trim() ? 'Erst die Texteingabe abschließen' : 'Bis zu zwei Minuten aufnehmen';
  $('discard').hidden = !recorder;
  $('voice').disabled = !cfg.tts || locked;
  $('voice').setAttribute('aria-pressed', voice);
  $('skip').hidden = state.missing.length < 2;
  $('undo').hidden = !stack.length;
  $('review').disabled = locked || state.missing.length > 0;
  $('status').textContent = busy || (recorder ? 'Aufnahme läuft …' : '');
  document.querySelectorAll('.field,#undo,#reset,#skip,#save,#services,#formats button').forEach(b => b.disabled = locked);
}
function lock(text) {
  busy = text;
  controls();
}
function addPair(parent, name, value) {
  parent.append(el('dt', name), el('dd', value));
}
function draw() {
  const fields = cfg.spec.fields;
  const count = fields.filter(f => f.required).length;
  $('progress').max = count;
  $('progress').value = count - state.missing.length;
  $('completion').textContent = $('progress').value + ' von ' + count;
  $('required').replaceChildren();
  $('optional').replaceChildren();
  const extra = fields.filter(f => !f.required);
  $('extras').hidden = !extra.length;
  $('count').textContent = extra.filter(f => state.values[f.id]).length + ' von ' + extra.length;
  for (const f of fields) {
    const value = state.values[f.id];
    const row = el('button', '', 'field');
    row.dataset.id = f.id;
    row.classList.toggle('done', !!value);
    row.classList.toggle('active', state.focus === f.id);
    row.title = f.label + ' bearbeiten';
    const mark = el('i');
    const label = el('span', f.label);
    if (value) {
      mark.append(icon('check'));
      label.append(el('b', value));
      if (!f.required && state.changed.includes(f.id)) $('extras').open = true;
    }
    row.append(mark, label, icon('edit'));
    row.onclick = () => {
      stopVoice();
      $('fieldname').textContent = f.label;
      $('prompt').textContent = f.question;
      $('entry').value = value || '';
      $('editor').showModal();
      $('entry').focus();
      $('save').onclick = () => {
        $('editor').close();
        update({action:'edit', field:f.id, value:$('entry').value});
      };
    };
    $(f.required ? 'required' : 'optional').append(row);
  }
  $('intro').hidden = !!stack.length;
  log.querySelectorAll('.msg,.changes').forEach(e => e.remove());
  if (stack.length) log.append(el('div', cfg.state.question, 'msg'));
  for (const step of stack) {
    if (step.data.action === 'answer') log.append(el('div', step.data.text, 'msg mine'));
    const updated = fields.filter(f => step.after.changed.includes(f.id)).map(f => f.label);
    if (updated.length) log.append(el('div', 'Aktualisiert: ' + updated.join(' · '), 'changes'));
    log.append(el('div', [step.after.note,step.after.question].filter(Boolean).join(' '), 'msg'));
  }
  controls();
  log.scrollTop = log.scrollHeight;
}
async function update(data) {
  if (busy || recorder) return;
  stopVoice();
  message();
  lock(data.action === 'answer' ? 'Angaben werden zugeordnet …' : 'Aktualisiere …');
  try {
    const {values, later, focus} = state;
    const after = await request('turn', {values, later, focus, ...data});
    stack.push({data, after});
    state = after;
    saved = false;
    if (data.action === 'answer') input.value = '';
    draw();
    if (voice) speak();
  } catch (e) { message(e.message); }
  finally { lock(''); }
}
function send() {
  if (input.value.trim()) update({action:'answer', text:input.value.trim()});
}
function stopVoice() {
  if (play) {
    play.pause();
    if (play.src) URL.revokeObjectURL(play.src);
    play = null;
  }
}
async function speak() {
  stopVoice();
  const audio = play = new Audio();
  const failed = () => {
    if (play !== audio) return;
    stopVoice();
    voice = false;
    controls();
    message('Vorlesen nicht möglich. Kokoro und die Audiofreigabe prüfen.');
  };
  try {
    const clip = await request('tts', {text:[state.note,state.question].filter(Boolean).join(' ')}, true);
    if (play !== audio) return;
    audio.src = URL.createObjectURL(clip);
    audio.onended = () => { if (play === audio) stopVoice(); };
    audio.onerror = failed;
    await audio.play();
  } catch { failed(); }
}
async function record() {
  if (recorder) { recorder.finish(false); return; }
  message();
  stopVoice();
  lock('Mikrofon wird geöffnet …');
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio:true});
    const type = ['audio/webm','audio/ogg','audio/mp4'].find(t => MediaRecorder.isTypeSupported(t));
    if (!type) throw new Error();
    const device = new MediaRecorder(stream, {mimeType:type});
    const chunks = [];
    let discard = false;
    device.ondataavailable = ev => { if (ev.data.size) chunks.push(ev.data); };
    device.onerror = () => { discard = true; message('Aufnahme fehlgeschlagen.'); };
    device.onstop = async () => {
      clearTimeout(timer);
      stream.getTracks().forEach(t => t.stop());
      recorder = null;
      if (discard) { lock(''); return; }
      lock('Whisper schreibt mit …');
      try {
        const {text} = await request('stt', new Blob(chunks, {type}));
        input.value = text;
      } catch (e) { message(e.message); }
      finally { lock(''); }
      if (input.value.trim()) send();
    };
    device.start();
    recorder = {finish(cancel) {
      discard = cancel;
      if (device.state !== 'inactive') device.stop();
      stream.getTracks().forEach(t => t.stop());
      lock('Aufnahme beendet …');
    }};
    const timer = setTimeout(() => recorder?.finish(false), 120000);
  } catch {
    stream?.getTracks().forEach(t => t.stop());
    message('Kein Mikrofonzugriff. Bitte Mikrofon im Browser erlauben oder Text eingeben.');
  } finally { lock(''); }
}
async function download(format) {
  lock('Export …');
  try {
    const file = await request('export', {values:state.values, format}, true);
    const link = el('a');
    link.href = URL.createObjectURL(file);
    link.download = 'Besuchsbericht.' + format;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    saved = true;
    $('preview').close();
  } catch (e) { $('preview').close(); message(e.message); }
  finally { lock(''); }
}
async function start() {
  cfg = await request('start');
  state = cfg.state;
  const wave = document.querySelector('.signal');
  const heights = [3,5,8,4,10,7,17,26,12,17,34,48,30,16,35,52,66,33,20,36,55,42,18,26,38,16,8,17,7,11,5,7,3];
  heights.forEach((h,i) => {
    const bar = document.createElementNS(wave.namespaceURI, 'path');
    bar.setAttribute('d', 'M' + (i*8+2) + ' ' + (39-h/2) + 'v' + h);
    bar.setAttribute('opacity', String(1 - Math.abs(16-i)/21));
    wave.append(bar);
  });
  $('first').textContent = state.question;
  addPair($('addresses'),'llama.cpp · ' + cfg.llm.model, cfg.llm.base_url);
  addPair($('addresses'),'Whisper ASR', cfg.stt || 'Deaktiviert');
  addPair($('addresses'),'Thorsten Kokoro', cfg.tts || 'Deaktiviert');
  $('services').onclick = () => $('info').showModal();
  $('reset').onclick = () => { stopVoice(); $('new').showModal(); };
  $('clear').onclick = () => {
    stack.length = 0;
    state = cfg.state;
    input.value = $('entry').value = '';
    $('content').replaceChildren();
    $('extras').open = false;
    $('new').close();
    message();
    draw();
    if (voice) speak();
  };
  $('skip').onclick = () => update({action:'skip'});
  $('undo').onclick = () => {
    stopVoice();
    stack.pop();
    state = stack.at(-1)?.after || cfg.state;
    saved = false;
    message();
    draw();
  };
  input.oninput = controls;
  input.onkeydown = e => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
  };
  $('submit').onclick = send;
  $('voice').onclick = () => {
    voice = !voice;
    controls();
    if (voice) { message(); speak(); } else stopVoice();
  };
  $('record').onclick = record;
  $('discard').onclick = () => recorder?.finish(true);
  $('review').onclick = () => {
    stopVoice();
    $('content').replaceChildren();
    for (const f of cfg.spec.fields) addPair($('content'), f.label, state.values[f.id] || '–');
    $('preview').showModal();
  };
  for (const [fmt,label] of Object.entries(cfg.formats)) {
    const button = el('button', label, 'primary');
    button.onclick = () => download(fmt);
    $('formats').append(button);
  }
  document.querySelectorAll('[data-close]').forEach(b => b.onclick = () => b.closest('dialog').close());
  window.addEventListener('beforeunload', e => {
    if ((!saved && stack.length) || input.value.trim() || recorder) { e.preventDefault(); e.returnValue = true; }
  });
  draw();
}
start().catch(e => message(e.message));
