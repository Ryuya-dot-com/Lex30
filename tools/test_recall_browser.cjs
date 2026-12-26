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
    for (const [arm,version,plain] of [["recall","0.7"],["control","0.7"],["recall","0.7",true],
                                       ["recall","0.6"],["control","0.6"]]) {
      const name = "listening-" + arm + "-v" + version;
      const upgraded = version === "0.7";
      const prefix = upgraded ? (plain ? "plain" : arm) : "old-" + arm;
      const cfg = require("../configs/" + name + ".json");
      await page.goto("http://localhost/index.html?lang=ja&order=fixed&practice=2&subset=form_b&instruction=star_no_chaining&experiment=" + name);
      await page.waitForFunction(id => experimentConfig.experimentId === id, name);
      assert.equal(await page.evaluate(() => experimentConfig.associationInstructionStyle), "free");
      await page.fill("#participant-id", "sim-" + arm);
      await page.click("#save-participant-id");
      await page.click("#start-btn");
      const cues = await page.evaluate(() => stimuli);
      assert.equal(new Set(cues).size, 30);
      for (let i = 0; i < 30; i++) {
        const word = cues[i];
        assert(!cfg.separatedCueGroups.some(g => g.includes(word) && g.includes(cues[i-1])));
        await page.waitForFunction(() => currentResponseTimerStarted && activePhase === "association");
        assert((await page.getAttribute("#audio-area audio", "src")).includes("-" + word + ".mp3"));
        const answer = upgraded && arm === "control" ? "uniform"
          : upgraded && word === "health" ? "mitochondria" : i % 2 ? "uniform" : "student";
        await page.fill("#association-answer-input", answer);
        if (i === 1) await page.evaluate(() => nextStimulus("timer"));
        else await page.click("#next-btn");
        if (arm === "recall") {
          assert(!await page.isVisible("#test-area"));
          assert(!await page.isVisible("#followup-cue"));
          assert.equal(await page.locator("#audio-area audio").count(), 0);
          await page.fill("#heard-word", word);
          if (i !== 1) await page.locator("#heard-confidence").press("ArrowRight");
          if (i === 0) {
            await page.click("#lang-en");
            assert.equal(await page.inputValue("#heard-word"), word);
            assert.equal(await page.evaluate(() => buildResultsPayload().state.completedFollowUpCount), 0);
          }
          await page.click("#followup-next-btn");
        }
        if (i === 14) await page.click("#continue-break-btn");
      }
      if (arm === "recall") {
        await page.click("#start-followup-btn");
        const seen = [];
        for (let i = 0; i < 30; i++) {
          const word = await page.textContent("#followup-cue");
          seen.push(word);
          assert.equal(await page.locator("#followup-form input[type=radio]").count(), 0);
          if (upgraded ? word === "garden" : !i) {
            await page.click("#followup-next-btn");
            assert.equal(await page.textContent("#followup-cue"), word);
            await page.check("#meaning-unknown");
            await page.click("#lang-ja");
            assert(await page.isChecked("#meaning-unknown"));
            const draft = await page.evaluate(() => buildResultsPayload({includeDraft:true}).currentDraft);
            assert.equal(draft.stimulus, word);
            assert.equal(draft.meaningRecallOrder, i+1);
            assert.equal(draft.stimulusOrder, cues.indexOf(word)+1);
          } else {
            const options = require("./data/cue_japanese_glosses.json").glosses[word];
            const example = {system:"ｼｽﾃﾑ", member:"メンバー", course:"コース", begin:"スタート"};
            await page.fill("#japanese-meaning", upgraded
              ? (!plain && example[word]) || options.find(x=>!(/^[ァ-ヿー]+$/u.test(x))) : options[0]);
          }
          await page.click("#followup-next-btn");
        }
        if (upgraded && !plain) {
          const pending = seen.filter(w=>["system","member","course"].includes(w));
          for (const [i,word] of pending.entries()) {
            assert.equal(await page.textContent("#followup-cue"),word);
            assert.equal(await page.evaluate(()=>followUpStage), "clarification");
            await page.click("#followup-next-btn");
            assert.equal(await page.textContent("#followup-cue"),word);
            if (word === "member") await page.check("#meaning-unknown");
            else await page.fill("#japanese-meaning",word === "system" ? "仕組み" : "コース");
            await page.click("#lang-en");
            const backup = await page.evaluate(()=>buildResultsPayload({includeDraft:true}));
            assert.equal(backup.currentDraft.clarificationOrder,i+1);
            assert.equal(backup.currentDraft.stimulusOrder,cues.indexOf(word)+1);
            assert.equal(backup.state.completedFollowUpCount,27+i);
            if (!i && process.argv[2]) fs.writeFileSync(path.join(process.argv[2],"draft.json"),JSON.stringify(backup));
            await page.click("#lang-ja");
            await page.click("#followup-next-btn");
          }
        }
        assert.notDeepEqual(seen, cues);
        assert.equal(new Set(seen).size, 30);
      }
      await page.waitForSelector("#result-area");
      const result = await page.evaluate(() => buildResultsPayload());
      assert.equal(result.responses.length, 30);
      assert.equal(result.state.completedFollowUpCount, arm === "recall" ? 30 : 0);
      assert.deepEqual(result.state.completedAssociationBreakOrders, [15]);
      for (const item of result.followUpResponses) {
        assert.equal(item.recognition.heardWord, cues[item.stimulusOrder - 1]);
        assert.equal(item.recognition.heardConfidence, item.stimulusOrder === 2 ? "" : "51");
        assert.equal(result.state.meaningTrialOrders[item.semantic.recallOrder-1], item.stimulusOrder);
        assert.equal(item.semantic.unknown, upgraded ? item.stimulus === "garden" : item.semantic.recallOrder === 1);
        if (upgraded && !plain && item.stimulus === "system") {
          assert.equal(item.semantic.japaneseMeaning,"ｼｽﾃﾑ");
          assert.equal(item.clarification.answer,"仕組み");
        }
        if (upgraded && item.stimulus === "begin") assert.equal(item.semantic.clarificationRequired,false);
      }
      assert.deepEqual(errors, []);
      if (process.argv[2]) {
        fs.writeFileSync(path.join(process.argv[2], prefix+".json"), JSON.stringify(result));
        fs.writeFileSync(path.join(process.argv[2], prefix+".csv"), await page.evaluate(() => buildResultsCsvString()));
      }
      console.log(name, "30 trials OK");
    }
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
