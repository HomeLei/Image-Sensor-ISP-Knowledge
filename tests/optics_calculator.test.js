"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const optics=require("../overrides/javascripts/optics-calculator.js");

const vectors=["optics_vectors.json","optics_additional_vectors.json","optics_p2_vectors.json"]
    .map(name=>path.join(__dirname,name))
    .flatMap(name=>JSON.parse(fs.readFileSync(name,"utf8")).vectors);

function adapt(x) {
    if (Array.isArray(x)) return x.map(adapt);
    if (x && typeof x==="object") {
        if (x.$adapter==="linspace") {
            return Array.from({length:x.count},(_,i)=>i===x.count-1?x.stop:
                              x.start+i*(x.stop-x.start)/(x.count-1));
        }
        if (x.$adapter) return Number(x.$adapter);
        return Object.fromEntries(Object.entries(x).map(([k,v])=>[k,adapt(v)]));
    }
    return x;
}
function field(result,key) {
    let parts=key.match(/[^.\[\]]+/g);
    if (parts[0]==="checklist") {
        const row=result.checklist.find(r=>r.item===parts[1]);
        parts=parts.slice(2);
        result=["status","reason"].includes(parts[0])?row:row.value;
    }
    return parts.reduce((r,k)=>r[k],result);
}
function verifyFinite(value) {
    if (typeof value==="number") {
        assert(Number.isFinite(value)&&!Object.is(value,-0));
    } else if (value && typeof value==="object") {
        Object.values(value).forEach(verifyFinite);
    } else {
        assert(value===null||typeof value==="string"||typeof value==="boolean");
    }
}
function close(got,want,tol) {
    if (Array.isArray(want)) {
        assert(Array.isArray(got));
        assert.equal(got.length,want.length);
        want.forEach((x,i)=>close(got[i],x,tol));
    } else if (typeof want==="number"||typeof got==="number"&&typeof want==="string") {
        assert.equal(typeof got,"number");
        const n=Number(want), a=Number(tol.abs), r=Number(tol.rel);
        if (a===0&&r===0) assert(Object.is(got,n),[got,n].join(" != "));
        else assert(Math.abs(got-n)<=Math.max(a,r*Math.abs(n)),[got,n].join(" != "));
    } else assert.deepEqual(got,want);
}
function verify(v,result) {
    verifyFinite(result);
    assert.deepEqual(JSON.parse(JSON.stringify(result)),result);
    assert.equal(result.label,"theory");
    const notes=result.notes, codes=notes.map(n=>n[1]), expected=v.expect;
    assert(notes.some(n=>JSON.stringify(n)==='["info","W_MODEL_IDEAL"]'));
    if (expected.error) {
        const {code,field}=expected.error;
        assert.deepEqual(result.invalid,[field]);
        assert(notes.some(n=>JSON.stringify(n)===JSON.stringify(["err",code,field])));
        assert(notes.some(n=>JSON.stringify(n)==='["err","invalid"]'));
        assert(Object.values(result.v).every(x=>x===null));
    } else assert.deepEqual(result.invalid,[]);
    Object.entries(expected.fields).forEach(([k,vv])=>close(field(result.v,k),vv,v.tolerance));
    Object.entries(expected.diag).forEach(([k,vv])=>close(result.diag[k],vv,v.tolerance));
    expected.notes_include.forEach(n=>assert(typeof n==="string"?codes.includes(n):
        notes.some(x=>JSON.stringify(x)===JSON.stringify(n))));
    (expected.notes_exclude??[]).forEach(n=>assert(!codes.includes(n)));
}
const results={};
for (const v of vectors) {
    const args=adapt(v.inputs);
    results[v.id]=optics.calculate(v.entry,args);
    try {
        verify(v,results[v.id]);
    } catch (error) {
        process.stderr.write(v.id+" "+error.message+"\n");
        process.exitCode=1;
    }
}
if (process.argv.includes("--results")) console.log(JSON.stringify(results));
else if (!process.exitCode) console.log("Optics vectors passed: "+vectors.length);
