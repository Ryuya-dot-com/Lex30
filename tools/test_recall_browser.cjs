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
    assert.match(await page.inputValue("#participant-link"), /listening-recall-v0.6/);
    assert.equal(await page.inputValue("#stimulus-order-select"), "separated_random");
    for (const arm of ["recall", "control"]) {
      const name = "listening-" + arm + "-v0.6";
      const cfg = require("../configs/" + name + ".json");
      await page.goto("http://localhost/index.html?lang=ja&order=fixed&practice=2&subset=form_b&instruction=star_no_chaining&experiment=" + name);
      await page.waitForFunction(() => experimentConfig.experimentVersion === "0.6.0");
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
        await page.fill("#association-answer-input", i % 2 ? "uniform" : "student");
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
          if (!i) {
            await page.click("#followup-next-btn");
            assert.equal(await page.textContent("#followup-cue"), word);
            await page.check("#meaning-unknown");
            await page.click("#lang-ja");
            assert(await page.isChecked("#meaning-unknown"));
            const draft = await page.evaluate(() => buildResultsPayload({includeDraft:true}).currentDraft);
            assert.equal(draft.stimulus, word);
            assert.equal(draft.meaningRecallOrder, 1);
            assert.equal(draft.stimulusOrder, cues.indexOf(word)+1);
          } else {
            await page.fill("#japanese-meaning", require("./data/cue_japanese_glosses.json").glosses[word][0]);
          }
          await page.click("#followup-next-btn");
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
        assert.equal(item.semantic.unknown, item.semantic.recallOrder === 1);
      }
      assert.deepEqual(errors, []);
      if (process.argv[2]) {
        fs.writeFileSync(path.join(process.argv[2], arm+".json"), JSON.stringify(result));
        fs.writeFileSync(path.join(process.argv[2], arm+".csv"), await page.evaluate(() => buildResultsCsvString()));
      }
      console.log(name, "30 trials OK");
    }
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
