window.lumiHost=(()=>{
const viewSession={compact:'yes'},viewStore={},pending=new Map()
let nextId=0
function send(message){parent.postMessage({jsonrpc:'2.0',...message},'*')}
function request(method,params){
 const id=++nextId
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>{pending.delete(id);reject(Error('timeout'))},15000)
  pending.set(id,{resolve,reject,timer});send({id,method,params})
 })
}
addEventListener('message',e=>{
 if(e.source!==parent||e.data?.jsonrpc!=='2.0')return
 const {id,result,error,method}=e.data
 if(method==='ui/notifications/host-context-changed'){theme(e.data.params);return}
 if(method==='ui/resource-teardown'){send({id,result:{}});return}
 const item=pending.get(id)
 if(!item)return
 clearTimeout(item.timer);pending.delete(id)
 if(error)item.reject(Error('MCP'));else item.resolve(result)
})
async function startBridge(){
 const init=await request('ui/initialize',{appInfo:{name:'Lumi Command Center',version:'4.1.0-rc.1'},appCapabilities:{},protocolVersion:'2026-01-26'})
 theme(init?.hostContext)
 send({method:'ui/notifications/initialized',params:{}})
}
async function api(route,body){
 const r=await request('tools/call',{name:body?'lcc_action':'lcc_view',arguments:body?{route,body}:{route}})
 if(r?.isError||!r?._meta?.lumiData)throw Error('LCC')
 return r._meta.lumiData
}


function theme(ctx){if(['dark','light'].includes(ctx?.theme)){
 document.documentElement.dataset.host=ctx.theme
 window.dispatchEvent(new Event('hosttheme'))
}}
return {api,startBridge,viewSession,viewStore}
})();
