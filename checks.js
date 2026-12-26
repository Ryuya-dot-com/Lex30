"use strict";
const el = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const experiment = params.get("experiment") || "listening-recall-v0.8";
const results = [];
let config, mode, cues, stimulus, field, options, retries, start, participant;

function shuffle(values) {
  for (let i=values.length-1; i>0; i--) {
    const j = Math.floor(Math.random()*(i+1));
    [values[i],values[j]] = [values[j],values[i]];
  }
  return values;
}

async function setup() {
  if (!/^listening-(recall|control|wait|norm-x|norm-y)-v0\.8$/.test(experiment)) throw Error();
  config = await (await fetch("configs/"+experiment+".json",{cache:"no-store"})).json();
  if (config.experimentId!==experiment || config.stimuli.length!==30) throw Error();
  if (params.has("mode")) {
    el("mode").value = params.get("mode");
    if (!el("mode").value) throw Error();
    el("mode").disabled = true;
  }
  el("arm").textContent = "v0.8　"+config.arm;
  el("begin").disabled = false;
}

el("start").onsubmit = event => {
  event.preventDefault();
  participant = el("pid").value;
  mode = el("mode").value;
  cues = shuffle(config.stimuli.slice());
  el("task").textContent = el("mode").selectedOptions[0].textContent;
  el("setup").hidden = true;
  el("test").hidden = false;
  next();
};

function ready() {
  el("entry").disabled = false;
  el("listen").hidden = true;
  el("response").replaceChildren(mode.endsWith("meaning") ? "日本語の意味" : "英単語",field);
  field.focus();
  start = performance.now();
}

function next() {
  const i = results.length;
  stimulus = cues[i];
  el("unknown").checked = false;
  el("counter").textContent = (i+1)+" / 30";
  el("progress").value = i;
  el("next").textContent = i===29 ? "回答を終了する" : "次へ";
  el("status").textContent = "";
  el("entry").disabled = true;
  el("response").replaceChildren();
  retries = 0;
  options = [];
  field = document.createElement(mode==="form" ? "select" : "input");
  field.id = "value";
  field.required = true;
  if (mode==="form") {
    options = shuffle([stimulus,...shuffle(cues.filter(w=>w!==stimulus)).slice(0,3)]);
    field.add(new Option("選択してください",""));
    options.forEach(w=>field.add(new Option(w,w)));
  } else {
    field.autocomplete = "off";
    field.spellcheck = false;
    field.autocapitalize = "off";
    field.maxLength = 160;
    field.pattern = ".*\\S.*";
  }
  if (mode==="written_meaning") {
    el("word").textContent = stimulus;
    ready();
    return;
  }
  const button = el("listen");
  button.hidden = false;
  button.disabled = false;
  button.focus();
  button.onclick = () => {
    button.disabled = true;
    el("status").textContent = "";
    const index = config.stimuli.indexOf(stimulus)+1;
    const file = config.audioFiles?.[stimulus] ||
      config.audioBasePath+"/"+String(index).padStart(2,"0")+"-"+stimulus+"."+config.audioExtension;
    const audio = new Audio(file+"?v="+encodeURIComponent(config.audioVersion));
    const retry = () => {
      if (!button.disabled) return;
      retries++;
      button.disabled = false;
      el("status").textContent = "再生できませんでした。接続を確認してもう一度お試しください。";
    };
    audio.onended = ready;
    audio.onerror = retry;
    audio.play().catch(retry);
  };
}

el("unknown").onchange = () => { field.disabled = el("unknown").checked; };
el("answer").onsubmit = event => {
  event.preventDefault();
  if (el("entry").disabled) return;
  const unknown = el("unknown").checked;
  const value = unknown ? "" : field.value.trim();
  results.push({participant_id:participant,experiment_id:experiment,mode,position:results.length+1,
    stimulus,options:options.join("|"),answer:value,unknown,technical_retries:retries,
    rt_ms:Math.round(performance.now()-start),
    score:unknown ? 0 : mode.endsWith("meaning") ? "" : Number(value.toLowerCase()===stimulus), reviewer:""});
  if (results.length<30) return next();
  el("test").hidden = true;
  el("end").hidden = false;
  el("save").focus();
};

el("save").onclick = () => {
  const rows = [Object.keys(results[0]),...results.map(r=>Object.values(r))];
  const csv = rows.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(",")).join("\r\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob(["\uFEFF",csv],{type:"text/csv;charset=utf-8"}));
  link.download = [experiment,participant,mode].join("_")+".csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};

setup().catch(()=>{ el("status").textContent = "課題を読み込めません。指定のリンクを確認してください。"; });
