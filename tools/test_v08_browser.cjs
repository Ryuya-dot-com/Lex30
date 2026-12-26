// Run from the repository root with Playwright and its Chromium browser available.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const root = process.cwd();

(async () => {
  const browser = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required"] });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => {
      const url = new URL(route.request().url());
      const file = path.join(root, url.pathname);
      return url.host === "localhost" && file.startsWith(root + "/") && fs.existsSync(file)
        ? route.fulfill({ path: file }) : route.abort();
    });
    await page.goto("http://localhost/researcher.html");
    await page.waitForSelector("#copy-link:enabled", {timeout: 20000});
    assert.match(await page.inputValue("#participant-link"), /listening-recall-v0.8/);
    assert.equal(await page.inputValue("#stimulus-order-select"), "separated_random");
    page.setDefaultTimeout(15000);
    for (const arm of ["control","wait","norm-x","norm-y","recall"]) {
      const name = "listening-"+arm+"-v0.8";
      await page.selectOption("#experiment-select",name);
      await page.waitForFunction(id=>preflightState.experimentId===id && preflightState.passed,name);
      assert((await page.inputValue("#participant-link")).includes(name));
      assert((await page.getAttribute("#session-preview-pills a","href")).includes(name));
      assert(await page.isDisabled("#stimulus-subset-select"));
    }
    assert.deepEqual(errors,[]);
    console.log("Five researcher preflights OK");
    const cases = process.argv.length > 3 ? process.argv.slice(3) : ["recall","control","norm-x","norm-y","wait","checks","retry"];
    if (cases.includes("checks")) {
      for (const mode of ["form","audio_meaning","dictation","written_meaning"]) {
        await page.goto("http://localhost/checks.html?experiment=listening-recall-v0.8&mode="+mode);
        await page.fill("#pid","sim-recall");
        await page.click("#begin");
        for (let i=0; i<30; i++) {
          if (mode!=="written_meaning") await page.click("#listen");
          await page.waitForSelector("#value:enabled");
          assert(!await page.isVisible("#listen"));
          if (i===0) await page.check("#unknown");
          else if (mode==="form") await page.selectOption("#value",{index:1});
          else await page.fill("#value",mode==="dictation"?"student":"意味");
          await page.click("#next");
        }
        const download = page.waitForEvent("download");
        await page.click("#save");
        const file = await download;
        if (process.argv[2]) await file.saveAs(path.join(process.argv[2],"check-"+mode+".csv"));
        assert.deepEqual(errors,[]);
        console.log(mode,"30 checks OK");
      }
    }
    if (cases.includes("retry")) {
      const url = "http://localhost/index.html?lang=ja&experiment=listening-control-v0.8";
      await page.goto(url);
      await page.waitForFunction(()=>experimentConfig.arm==="A");
      await page.fill("#participant-id","retry");
      await page.click("#save-participant-id");
      await page.route(/\.mp3(?:\?.*)?$/,r=>r.abort(),{times:1});
      await page.click("#start-btn");
      await page.waitForFunction(()=>currentAudioLog.errorCount===1);
      await page.click(".audio-replay-btn");
      await page.waitForFunction(()=>currentAudioLog.audioPlayCount===1);
      await page.evaluate(()=>nextStimulus());
      assert.equal(await page.evaluate(()=>responses.length),0);
      await page.waitForFunction(()=>currentAudioLog.audioEndedCount===1);
      await page.click("#next-btn");
      assert.equal(await page.evaluate(()=>responses[0].audio.technicalRetries),1);
      assert.deepEqual(errors,[]);
      console.log("Retry and early advance OK");
    }
    for (const arm of cases.filter(x=>!["checks","retry"].includes(x))) {
      const name = "listening-" + arm + "-v0.8";
      const cfg = require("../configs/" + name + ".json");
      await page.goto("http://localhost/index.html?lang=ja&experiment=" + name);
      await page.waitForFunction(id => experimentConfig.experimentId === id, name);
      await page.fill("#participant-id", "sim-" + arm);
      await page.click("#save-participant-id");
      await page.click("#start-btn");
      const cues = await page.evaluate(() => stimuli);
      assert.deepEqual(cues.slice().sort(),cfg.stimuli.slice().sort());
      for (const [i,word] of cues.entries()) {
        assert(!cfg.separatedCueGroups.some(g => g.includes(word) && g.includes(cues[i-1])));
        await page.waitForFunction(() => currentResponseTimerStarted && activePhase === "association" && currentAudioLog.audioEndedCount === 1);
        assert.equal(await page.locator("#audio-area audio[controls]").count(),0);
        assert(!await page.isVisible(".audio-replay-btn"));
        assert((await page.getAttribute("#audio-area audio", "src")).includes(word+".mp3"));
        await page.fill("#association-answer-input", i%2 ? "uniform" : "student");
        await page.click("#next-btn");
        if (arm === "recall") {
          await page.fill("#heard-word",word);
          await page.click("#followup-next-btn");
        }
        if (arm === "wait") {
          assert(await page.isVisible("#wait-area"));
          assert(!await page.isVisible("#heard-word"));
        }
        if (i === 14) await page.click("#continue-break-btn");
      }
      if (cfg.followUp.enabled) {
        await page.click("#start-followup-btn");
        const seen = [];
        for (let i=0; i<30; i++) {
          const word = await page.textContent("#followup-cue");
          seen.push(word);
          if (word==="garden") await page.check("#meaning-unknown");
          else await page.fill("#japanese-meaning", ({system:"システム",begin:"スタート",mother:"母"})[word] || "テスト");
          await page.click("#followup-next-btn");
        }
        assert.deepEqual(seen.slice().sort(),cues.slice().sort());
        assert.notDeepEqual(seen,cues);
        const pending = await page.evaluate(()=>clarificationOrder.map(i=>stimuli[i]));
        assert(pending.includes("system") && !pending.includes("garden"));
        for (const [i,word] of pending.entries()) {
          assert.equal(await page.textContent("#followup-cue"),word);
          const radios = page.locator('input[name="probe-check"]');
          if (await radios.count()) await radios.first().check();
          else if (i%3) await page.fill("#japanese-meaning","仕組み");
          else await page.check("#meaning-unknown");
          if (!i) {
            await page.click("#lang-en");
            const draft = await page.evaluate(()=>buildResultsPayload({includeDraft:true}));
            assert.equal(draft.currentDraft.stimulus, word);
            if (process.argv[2]) fs.writeFileSync(path.join(process.argv[2],arm+"-draft.json"),JSON.stringify(draft));
            await page.click("#lang-ja");
          }
          await page.click("#followup-next-btn");
        }
      }
      await page.waitForSelector("#result-area");
      const result = await page.evaluate(() => buildResultsPayload());
      assert.equal(result.responses.length, 30);
      assert.equal(result.state.completedFollowUpCount, cfg.followUp.enabled ? 30 : 0);
      assert.deepEqual(result.state.completedAssociationBreakOrders, [15]);
      assert(result.responses.every(r=>r.audio.audioPlayCount===1 && !r.audio.technicalRetries));
      if (arm==="wait") assert(result.responses.every(r=>r.waitActualMs>=r.waitPlannedMs-2));
      assert.deepEqual(errors, []);
      if (process.argv[2]) {
        fs.writeFileSync(path.join(process.argv[2],arm+".json"), JSON.stringify(result));
        fs.writeFileSync(path.join(process.argv[2],arm+".csv"), await page.evaluate(() => buildResultsCsvString()));
      }
      console.log(name,"30 trials OK");
    }
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
