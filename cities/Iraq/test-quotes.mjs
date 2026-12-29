// Exercise the generated stand-alone bid check, including disconnected use.
import {chromium} from "playwright";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL, fileURLToPath} from "node:url";

const folder = process.argv[2] || fileURLToPath(new URL("Baghdad-stages/",import.meta.url));
const audit = JSON.parse(await readFile(resolve(folder, "delivery.json")));
const browser = await chromium.launch({executablePath:process.env.OSR_BROWSER_EXECUTABLE});
try {
  for (const width of [1240, 768, 390, 320]) {
    const page = await browser.newPage({viewport:{width,height:930},offline:true});
    const errors = [];
    page.on("pageerror", err=>errors.push(err.message));
    page.on("request", req=>{ if (!req.url().startsWith("file:")) errors.push(req.url()); });
    await page.goto(pathToFileURL(resolve(folder,"Quote-check.html")).href);
    const field = id => page.locator("#"+id);
    const confirm = async m => {
      assert.equal(await field("total").innerText(), "$"+m.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})+"m");
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,"horizontal overflow at "+width);
    };
    if (process.env.OSR_CHECK_SHOTS)
      await page.screenshot({path:resolve(process.env.OSR_CHECK_SHOTS,"bid"+width+".png")});
    for (const [i,p] of audit.packages.entries()) {
      await field("order").selectOption({index:i});
      await field("timing").selectOption({index:0});
      await confirm(p.financed_m);
      await field("permits").click();
      await field("permits").click();
      await confirm(p.financed_m+p.market.building_allowance_change_m);
      await field("reset").click();
      await field("basis").selectOption({index:1});
      await confirm(p.financed_m);
      const verify=p.verification;
      const loads=verify.sensitivity;
      assert.equal(await page.locator("#entries h3").count(),8);
      for(const [key,budget] of Object.entries({ac:4200,battery:128,doors:1750,interior:29000,lifts:60000,lights:110,solar:430,storage:100})){
        assert.equal(Number(await field(key).inputValue()),budget,key);
      }
      await field("soil").click();
      await field("soil").click();
      await confirm(loads.weaker_ground.funded_m);
      await field("reset").click();
      await field("drill").click();
      assert.equal(Number(await field("routePile").inputValue()),300);
      assert.equal(Number(await field("platformPile").inputValue()),300);
      await confirm(loads.drilling.funded_m);
      await field("reset").click();
      assert.ok(Math.abs(Number(await field("girder").inputValue())-verify.beam.mean_usd)<.01);
      assert.ok(Math.abs(Number(await field("pier").inputValue())-verify.pier.usd_each)<.01);
      await field("ac").fill("5200");
      const ac=p.financed_m+1.093*1.12*1.04*p.components["Roof HVAC module"]*1000/1e6;
      await confirm(ac);
      await field("steps").fill("12");
      assert.equal(await field("download").isDisabled(),true);
      await field("stepRate").fill("0");
      assert.equal(await field("download").isDisabled(),true);
      await field("stepRate").fill("77500");
      await confirm(ac+.93);
      await field("basis").selectOption({index:0});
      await confirm(ac+.93);
      assert.ok(Math.abs(Number(await field("ac").inputValue())-5200*1.04*p.components["Roof HVAC module"]/1e6)<1e-6);
      const grab=page.waitForEvent("download");
      await field("download").click();
      const terms=await grab;
      const example=await readFile(await terms.path(),"utf8");
      assert.ok(example.includes('"4200.000000","5200.000000"'));
      assert.ok(example.includes('"Escalators","unit","12","0","77500.00"'));
      await terms.delete();
      await field("reset").click();
      await field("basis").selectOption({index:1});
      await confirm(p.financed_m);
      const clipped=await page.locator("input").evaluateAll(nodes=>nodes.filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.id));
      assert.deepEqual(clipped,[]);
      const qty=p.quantities.loaded_beam_trips, budget=p.resources.decks_usd.erection;
      const factor=1.073*1.12;
      assert.ok(Math.abs(Number(await field("crane").inputValue())-budget/qty)<1e-6);
      assert.equal(Number(await field("hire").inputValue()),2950);
      const rate=6000;
      await field("crane").fill(String(rate));
      const craneBid=p.financed_m+(qty*rate-budget)*factor/1e6;
      await confirm(craneBid);
      await field("basis").selectOption({index:0});
      await confirm(craneBid);
      assert.ok(Math.abs(Number(await field("crane").inputValue())-qty*rate/1e6)<1e-6);
      await field("basis").selectOption({index:1});
      await confirm(craneBid);
      const crewPay=p.resources.decks_usd.launcher_payroll;
      await field("crew").fill("10.5");
      const next=craneBid+(10.5*p.resources.hours.launch-crewPay)*factor/1e6;
      await confirm(next);
      await field("extra").fill("2.45");
      await field("fleet").fill("4");
      await field("unit").fill("31000");
      await field("lag").fill("1");
      const combined=next+2.45+.124+p.full_draw_quarter_m;
      await confirm(combined);
      const waiting=page.waitForEvent("download");
      await field("download").click();
      const download=await waiting;
      assert.match(download.suggestedFilename(),/^Baghdad-order-[12]-[78][24]-months\.csv$/);
      const csv=await readFile(await download.path(),"utf8");
      const rows=csv.trim().split("\r\n").slice(1).map(t=>t.slice(1,-1).split('","'));
      assert.ok(rows.every(t=>Number(t[0])===i+1&&t.length===12));
      const total=rows.find(t=>t[2]==="total");
      const change=rows.filter(t=>["direct","extra"].includes(t[2])).reduce((v,t)=>v+Number(t[10]),0);
      assert.ok(Math.abs(Number(total[9])-combined*1e6)<.01);
      assert.ok(Math.abs(Number(total[8])+change-Number(total[9]))<.10);
      assert.ok(csv.includes(audit.review_id));
      await download.delete();
      await field("pay").fill("");
      assert.equal(await field("download").isDisabled(),true);
      await field("reset").click();
      await confirm(p.financed_m);
      await field("basis").selectOption({index:0});
      await field("lag").fill("1");
      await confirm(p.financed_m+p.full_draw_quarter_m);
      assert.match(await field("status").innerText(),/over limit/);
      for (const wrong of ["-1","1.5",""]) {
        await field("lag").fill(wrong);
        assert.equal(await field("total").innerText(),"Review inputs");
      }
      await field("reset").click();
      if(i===1){
        await field("sites").fill(String(Number(await field("sites").inputValue())-10));
        assert.match(await field("status").innerText(),/Resize loans by at least .9.61m/);
        for(const inp of await page.locator("#entries input").all())await inp.fill("0");
        assert.match(await field("status").innerText(),/zero quotes/);
        assert.doesNotMatch(await field("details").innerText(),/−.*m\s*$/);
        await field("reset").click();
      }
      await field("stock").fill(String(Number(await field("stock").inputValue())+10));
      await confirm(p.financed_m+10*1.093*1.12);
      await field("reset").click();
      await field("timing").selectOption({index:1});
      const sooner = audit.cash["earlier resized loans"].orders[i];
      await confirm(sooner.total);
      await field("pickups").click();
      await confirm(sooner.total+audit.calendars["earlier resized loans"][i].field_vehicle_test_m);
      await field("timing").selectOption({index:0});
      await confirm(p.financed_m+audit.calendars["two closes"][i].field_vehicle_test_m);
      await field("timing").selectOption({index:1});
      await confirm(sooner.total+audit.calendars["earlier resized loans"][i].field_vehicle_test_m);
      await field("fleet").fill("3");
      await field("timing").selectOption({index:0});
      assert.equal(await field("fleet").inputValue(),"3");
      await field("reset").click();
    }
    await field("order").selectOption({index:0});
    await field("extra").fill("5");
    await field("order").selectOption({index:1});
    assert.equal(await field("extra").inputValue(),"0");
    await field("order").selectOption({index:0});
    assert.equal(await field("extra").inputValue(),"5");
    assert.deepEqual(errors,[]);
    console.log(width,"px passed");
    await page.close();
  }
} finally {
  await browser.close();
}
