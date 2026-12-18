const demos = {
 stock: ['库存竞争',['A 提交','A 回滚'],[
  [['初始库存','1'],['B 影响行数','0'],['最终库存','0'],'A 扣掉最后一件并提交。B 等到锁释放，库存已经是 0，条件不成立。'],
  [['初始库存','1'],['B 影响行数','1'],['最终库存','0'],'A 回滚后库存恢复到 1。B 的扣减条件成立，提交后库存变为 0。']]],
 snapshot: ['切换事务 A 的读取方式',['RC 快照读','RR 快照读','加锁读'],[
  [['A 第一次读','10'],['B 提交后','8'],['A 第二次读','8'],'RC 的每次一致性读都建立新的快照，第二次能看到 B 提交的结果。'],
  [['A 第一次读','10'],['B 提交后','8'],['A 第二次读','10'],'RR 在同一事务中沿用第一次普通查询的快照，所以仍看到 10。'],
  [['A 第一次读','10'],['B 提交后','8'],['A 第二次读','8'],'第一次仍是普通读。第二次换成 SELECT … FOR UPDATE，读到当前记录 8 并加排他锁。']]],
 replay: ['依次查看三次回调',['① 微信 T1','② 微信重试 T1','③ 支付宝 T2'],[
  [['通知','1'],['真实付款','1'],['多付','0'],'微信 T1 首次到达，登记交易并结清订单。'],
  [['通知','2'],['真实付款','1'],['多付','0'],'微信再次通知 T1。订单已由同一笔交易结清，核对完成后无需重复处理。'],
  [['通知','3'],['真实付款','2'],['多付','1'],'支付宝 T2 也是一次真实扣款。保留两笔流水，核实多付并登记处理任务。']]],
 close: ['支付先提交，关单后执行',['只按订单号','再检查待支付状态'],[
  [['扫描时','待付'],['支付后','已付'],['关单后','过期'],'更新 1 行。任务没有检查当前状态，覆盖了已经提交的付款结果。'],
  [['扫描时','待付'],['支付后','已付'],['关单后','已付'],'更新 0 行。当前状态不满足关单条件，保留付款结果并停止取消流程。']]]
};
function initDemo(box){
 const [title,choices,states]=demos[box.dataset.lab];
 box.innerHTML='<div class="kicker">情境推演　/　'+title+'</div><div class="choices">'+choices.map(c=>'<button type="button">'+c+'</button>').join('')+'</div><output aria-live="polite"></output>';
 const buttons=box.querySelectorAll('button');
 function show(i){
   buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
   const row=states[i];
   box.querySelector('output').innerHTML='<div class="meter">'+row.slice(0,3).map(pair=>'<div>'+pair[0]+'<b>'+pair[1]+'</b></div>').join('')+'</div>'+row[3];
 }
 buttons.forEach((b,i)=>b.onclick=()=>show(i));show(0);
}
window.$docsify={
 name:'后端手记',loadSidebar:true,auto2top:true,subMaxLevel:0,
 alias:{'/.*/_sidebar.md':'/_sidebar.md'},
 plugins:[function(hook,vm){
   hook.ready(function(){
    const search=document.createElement('div');
    search.className='search';
    search.innerHTML='<input type="search" aria-label="搜索语录与案例" placeholder="搜索语录与案例"><div aria-live="polite"></div>';
    document.querySelector('.sidebar h1').after(search);
    const input=search.firstChild,results=search.lastChild;
    input.oninput=()=>{
      const term=input.value.trim().toLowerCase();
      results.replaceChildren();
      if(!term)return;
      for(const [label,path,body] of window.notebookIndex){
        const pos=body.toLowerCase().indexOf(term);
        if(pos<0)continue;
        const a=document.createElement('a');
        a.href='#/'+path;
        a.textContent=label;
        const summary=document.createElement('small');
        summary.textContent=(pos>14?'…':'')+body.slice(Math.max(pos-14,0),pos+32)+'…';
        a.append(summary);results.append(a);
      }
      if(!results.childElementCount)results.textContent='没有结果，试试「库存」';
    };
    results.onclick=()=>{input.value='';results.replaceChildren()};
   });
   hook.doneEach(function(){
    const main=document.querySelector('.markdown-section');
    main.querySelectorAll('[data-lab]').forEach(initDemo);
    const title=main.querySelector('h1');
    document.title=(title?title.innerText+' · ':'')+'后端手记';
    main.insertAdjacentHTML('beforeend','<div class="foot"><a href="#/">手记首页</a><a href="#/quotes">语录索引</a><a href="#/archive">时间归档</a><a href="https://github.com/tedming9527/learning-progress" target="_blank" rel="noopener">GitHub ↗</a></div>');
   });
 }]
};
