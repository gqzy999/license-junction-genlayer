import assert from 'node:assert/strict'
import {lab} from './studionet.mjs'
const {deploy,tx,read,delegate}=lab('contracts/license_junction.py',['["MIT","Apache-2.0"]'])
await deploy()
for(const [key,manifest,state] of [
  ['pass',{app:['MIT'],library:['GPL-2.0','Apache-2.0']},'CLEARED'],
  ['blocked',{library:['GPL-2.0','BSD-3-Clause']},'BLOCKED'],
]){
  const get=()=>read('get_release',key)
  await tx(key+'-open','open_release',[key,JSON.stringify(manifest)],async()=>{
    const row=await get()
    assert.equal(row.state,'OPEN')
    assert.deepEqual(row.manifest,manifest)
    return row
  })
  if(key==='pass') await tx('unauthorized-assessment','assess',[key],async()=>{
    const row=await get()
    assert.equal(row.state,'OPEN')
    return row
  },{actor:delegate,expectedError:'OWNER_REQUIRED'})
  const assessed=await tx(key+'-assess','assess',[key],async()=>{
    const row=await get()
    assert.equal(row.state,state)
    assert.equal(row.facts['GPL-2.0'],'DEPRECATED')
    if(state==='CLEARED') assert.deepEqual(row.selected,{app:'MIT',library:'Apache-2.0'})
    else assert.deepEqual(row.blockers,{library:{'GPL-2.0':'DEPRECATED','BSD-3-Clause':'POLICY_DENIED'}})
    return row
  })
  if(key==='pass') await tx('duplicate-assessment','assess',[key],async()=>{
    const row=await get()
    assert.deepEqual(row,assessed)
    return row
  },{expectedError:'RELEASE_NOT_OPEN'})
}
