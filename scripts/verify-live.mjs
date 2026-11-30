import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {createClient} from 'genlayer-js'
import {studionet} from 'genlayer-js/chains'
import {installTransport,leader} from '../transport.js'

installTransport()
const client=createClient({chain:studionet})
const path=process.env.STUDIO_EVIDENCE_PATH ?? 'evidence/studionet.json'
const evidence=JSON.parse(readFileSync(path,'utf8'))
assert.equal(Number(await client.getChainId()),61999)
const source=readFileSync(evidence.sourceFile)
assert.equal(createHash('sha256').update(source).digest('hex'),evidence.sourceSha256)
assert.deepEqual(Buffer.from(await client.getContractCode(evidence.address)),source)
for(const [label,step] of Object.entries(evidence.steps)){
  const receipt=await client.getTransaction({hash:step.hash})
  assert.equal(receipt.statusName,'FINALIZED',label)
  assert.equal(receipt.result_name,'MAJORITY_AGREE',label)
  assert.equal(receipt.from_address.toLowerCase(),step.sender,label)
  assert.equal(leader(receipt)?.execution_result,step.execution,label)
  if(step.execution==='ERROR' || step.expectedError!==undefined){
    assert.equal(step.execution,'ERROR',label)
    assert.ok(typeof step.expectedError==='string' && step.expectedError.length>0,label+' requires expectedError')
    assert.ok(JSON.stringify(leader(receipt).result)?.includes(step.expectedError),label+' error reason mismatch')
  }
  if(label==='deployment') assert.equal(receipt.data.contract_address.toLowerCase(),evidence.address.toLowerCase())
  console.log(label,receipt.statusName,step.execution,step.hash)
}
for(const {method,key,snapshot} of evidence.finalReadbacks){
  const result=await client.readContract({
    address:evidence.address,functionName:method,args:[key],transactionHashVariant:'latest-final',
  })
  assert.deepEqual(JSON.parse(result),snapshot)
  console.log(key,snapshot.state)
}
