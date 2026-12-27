import assert from 'node:assert/strict'
import tracker from './src/services/vision/behaviorTracker.js'
import {extractFeatures} from './src/services/vision/featureExtractor.js'
import fs from 'node:fs'
const names=JSON.parse(fs.readFileSync(new URL('./test-shapes.json',import.meta.url)))
const sample=extractFeatures({landmarks:Array(478).fill({x:0,y:0,z:0}),blendshapes:{categories:names.map((categoryName,i)=>({categoryName,score:i/20}))}}).sample
assert.deepEqual(sample,names.map((_,i)=>i/20))
for(const enabled of [false,true]){
 tracker.reset()
 tracker.research=enabled
 for(let i=0;i<=40;i++)tracker.update({sample,headYaw:0,headPitch:0,headRoll:0},250*i)
 assert.deepEqual(tracker.getSummary().windows,enabled?[[...sample,...Array(15).fill(0)]]:[])
}
tracker.reset()
assert.equal(tracker.getSummary(),null)
console.log('Camera window tests passed')
