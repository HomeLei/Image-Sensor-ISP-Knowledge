/* Deterministic sensor noise vectors and a JSON bridge for parity tests. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const api=require("../overrides/javascripts/sensor-noise-calculator.js");
const tools={noise_model:api.noiseModel,noise_metrics:api.noiseMetrics,
  normalize_exposure:api.normalizeExposure,compare_conversion_gain:api.compareConversionGain,
  fit_ptc:api.fitPtc,stack_correct:api.stackCorrect,dark_from_variance:api.darkFromVariance};
function expect(actual, expected){
  if(typeof expected==="number") assert.ok(Math.abs(actual-expected)<=2e-9*Math.max(1,Math.abs(expected)),
    String(actual)+" differs from "+String(expected));
  else if(expected!==null&&typeof expected==="object")
    for(const key of Object.keys(expected)) expect(actual[key],expected[key]);
  else assert.equal(actual,expected);
}
if(process.argv.includes("--bridge")){
  const vectors=JSON.parse(fs.readFileSync(0,"utf8"));
  process.stdout.write(JSON.stringify(vectors.map(v=>tools[v.tool](v.input))));
}else{
  const vectors=require("./sensor_noise_vectors.json");
  for(const v of vectors){
    const ret=tools[v.tool](v.input);
    if(v.invalid){assert.deepEqual(ret.invalid,[v.invalid[1]]);assert.deepEqual(ret.notes.at(-1),["err",...v.invalid]);}
    else{assert.deepEqual(ret.invalid,[]);expect(ret.v,v.expected);}
    if(v.note)assert.ok(ret.notes.some(n=>n[1]===v.note),v.id);
    for(const field of v.absent??[])assert.ok(!Object.hasOwn(ret.v,field),v.id);
  }
  const fixture=require("./sensor_noise_ptc_fixture.json");
  const ret=api.fitPtc({ptc_points:fixture.expected_c_output,...fixture.f_options});
  expect(ret.v,fixture.expected_f);
  process.stdout.write(String(vectors.length+1)+" calculator cases passed\n");
}
